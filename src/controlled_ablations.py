"""Run controlled curation and largest-fragment ablation experiments on fixed 1,442-molecule folds."""

from pathlib import Path
import numpy as np
import pandas as pd
from rdkit import Chem
from rdkit.Chem import rdFingerprintGenerator
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedGroupKFold
from xgboost import XGBClassifier

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
RESULTS = ROOT / "results"


def morgan_fps(smiles_list, chiral=False):
    gen = rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048, includeChirality=chiral)
    fps = []
    for s in smiles_list:
        mol = Chem.MolFromSmiles(s)
        fps.append(gen.GetFingerprintAsNumPy(mol))
    return np.asarray(fps, dtype=np.float32)


def largest_fragment_smiles(smiles: str) -> str:
    mol = Chem.MolFromSmiles(smiles)
    frags = Chem.GetMolFrags(mol, asMols=True, sanitizeFrags=True)
    if len(frags) <= 1:
        return Chem.MolToSmiles(mol, isomericSmiles=True)
    best = max(frags, key=lambda m: (m.GetNumHeavyAtoms(), Chem.MolToSmiles(m, isomericSmiles=True)))
    return Chem.MolToSmiles(best, isomericSmiles=True)


def run_xgb(X_tr, y_tr, X_te):
    pos = int((y_tr == 1).sum())
    neg = int((y_tr == 0).sum())
    clf = XGBClassifier(
        n_estimators=300,
        max_depth=4,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        eval_metric="logloss",
        scale_pos_weight=neg / max(pos, 1),
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_tr, y_tr)
    return clf.predict_proba(X_te)[:, 1]


def main():
    bf = pd.read_csv(DATA / "clintox_benchmark_faithful.csv")
    sc = pd.read_csv(DATA / "clintox_structure_consistent.csv")
    splits = pd.read_csv(RESULTS / "structure_consistent_split_assignments.csv")

    assert len(sc) == len(splits)
    assert (sc["canonical_smiles"].values == splits["canonical_smiles"].values).all()

    conflicts = bf[bf["canonical_label_conflict"] == True].copy()
    assert len(conflicts) == 38

    y_sc = sc["CT_TOX"].to_numpy(dtype=int)
    groups_sc = splits["scaffold_group"].to_numpy()
    X_sc_achiral = morgan_fps(sc["canonical_smiles"].tolist(), chiral=False)
    X_conf_achiral = morgan_fps(conflicts["canonical_smiles"].tolist(), chiral=False)
    y_conf = conflicts["CT_TOX"].to_numpy(dtype=int)

    sc_largest = [largest_fragment_smiles(s) for s in sc["canonical_smiles"].tolist()]
    n_changed = sum(a != b for a, b in zip(sc["canonical_smiles"], sc_largest))
    X_sc_largest = morgan_fps(sc_largest, chiral=False)

    fold_defs = []
    rskf = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=42)
    for fi, (tr, te) in enumerate(rskf.split(X_sc_achiral, y_sc)):
        fold_defs.append(("Random", fi, tr, te))

    for seed in range(42, 52):
        sgkf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        for fi, (tr, te) in enumerate(sgkf.split(X_sc_achiral, y_sc, groups_sc)):
            fold_defs.append(("Scaffold", (seed - 42) * 5 + fi, tr, te))

    cur_rows = []
    frag_rows = []
    for strategy, fold_idx, tr, te in fold_defs:
        # 1. Controlled curation: same unambiguous test fold, with vs without 38 conflicting training records
        p_cur = run_xgb(X_sc_achiral[tr], y_sc[tr], X_sc_achiral[te])
        X_tr_with_conf = np.vstack([X_sc_achiral[tr], X_conf_achiral])
        y_tr_with_conf = np.concatenate([y_sc[tr], y_conf])
        p_unc = run_xgb(X_tr_with_conf, y_tr_with_conf, X_sc_achiral[te])

        cur_rows.append({
            "strategy": strategy,
            "fold": fold_idx,
            "curated_auroc": roc_auc_score(y_sc[te], p_cur),
            "uncurated_train_auroc": roc_auc_score(y_sc[te], p_unc),
            "curated_ap": average_precision_score(y_sc[te], p_cur),
            "uncurated_train_ap": average_precision_score(y_sc[te], p_unc),
        })

        # 2. Multi-fragment ablation: intact vs largest-fragment on identical folds
        p_frag = run_xgb(X_sc_largest[tr], y_sc[tr], X_sc_largest[te])
        frag_rows.append({
            "strategy": strategy,
            "fold": fold_idx,
            "intact_auroc": roc_auc_score(y_sc[te], p_cur),
            "largest_frag_auroc": roc_auc_score(y_sc[te], p_frag),
            "intact_ap": average_precision_score(y_sc[te], p_cur),
            "largest_frag_ap": average_precision_score(y_sc[te], p_frag),
        })

    cur_df = pd.DataFrame(cur_rows)
    frag_df = pd.DataFrame(frag_rows)

    cur_summary = []
    for st, g in cur_df.groupby("strategy"):
        diff = g["curated_ap"] - g["uncurated_train_ap"]
        cur_summary.append({
            "strategy": st,
            "curated_ap_mean": g["curated_ap"].mean(),
            "curated_ap_sd": g["curated_ap"].std(ddof=1),
            "uncurated_train_ap_mean": g["uncurated_train_ap"].mean(),
            "uncurated_train_ap_sd": g["uncurated_train_ap"].std(ddof=1),
            "paired_ap_diff_mean": diff.mean(),
            "paired_ap_diff_sd": diff.std(ddof=1),
            "curated_auroc_mean": g["curated_auroc"].mean(),
            "uncurated_train_auroc_mean": g["uncurated_train_auroc"].mean(),
        })
    cur_sum_df = pd.DataFrame(cur_summary)
    cur_sum_df.to_csv(RESULTS / "controlled_curation_ablation.csv", index=False)

    frag_summary = []
    for st, g in frag_df.groupby("strategy"):
        diff = g["largest_frag_ap"] - g["intact_ap"]
        frag_summary.append({
            "strategy": st,
            "n_records_changed": n_changed,
            "intact_ap_mean": g["intact_ap"].mean(),
            "intact_ap_sd": g["intact_ap"].std(ddof=1),
            "largest_frag_ap_mean": g["largest_frag_ap"].mean(),
            "largest_frag_ap_sd": g["largest_frag_ap"].std(ddof=1),
            "paired_ap_diff_mean": diff.mean(),
            "paired_ap_diff_sd": diff.std(ddof=1),
            "intact_auroc_mean": g["intact_auroc"].mean(),
            "largest_frag_auroc_mean": g["largest_frag_auroc"].mean(),
        })
    frag_sum_df = pd.DataFrame(frag_summary)
    frag_sum_df.to_csv(RESULTS / "multifragment_ablation.csv", index=False)

    print("Controlled curation ablation:")
    print(cur_sum_df.to_string(index=False))
    print("\nMulti-fragment ablation (changed records =", n_changed, "):")
    print(frag_sum_df.to_string(index=False))


if __name__ == "__main__":
    main()
