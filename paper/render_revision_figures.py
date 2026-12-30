"""Replot saved results for the revised manuscript in RStudio/ggplot2 academic style (Times New Roman)."""
from pathlib import Path
import argparse
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / 'results'
F = ROOT / 'figures'

plt.rcParams.update({
    'font.family': 'serif',
    'font.serif': ['Times New Roman', 'Times', 'DejaVu Serif'],
    'mathtext.fontset': 'stix',
    'font.size': 9.5,
    'axes.facecolor': '#FFFFFF',
    'axes.edgecolor': '#888888',
    'axes.linewidth': 0.8,
    'axes.grid': True,
    'axes.axisbelow': True,
    'grid.color': '#E6E6E6',
    'grid.linewidth': 0.6,
    'axes.spines.top': True,
    'axes.spines.right': True,
    'axes.titleweight': 'bold',
    'xtick.direction': 'out',
    'ytick.direction': 'out',
    'xtick.color': '#222222',
    'ytick.color': '#222222',
    'savefig.facecolor': 'white',
})

C = ['#2B5C8F', '#B23A48']


def save(fig, name):
    fig.savefig(F / name, dpi=300, bbox_inches='tight', pad_inches=0.10)
    plt.close(fig)


def style_facet_header(ax, title):
    ax.set_title(title, fontsize=9.5, pad=6, bbox=dict(facecolor='#EFEFEF', edgecolor='#888888', linewidth=0.7, pad=3.0))


def crop_white(path):
    im = Image.open(path).convert('RGB')
    box = ImageChops.difference(im, Image.new('RGB', im.size, 'white')).getbbox()
    return im.crop(box) if box else im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ribbon-side', type=Path, required=True)
    ap.add_argument('--ribbon-top', type=Path, required=True)
    args = ap.parse_args()

    # Figure 1: Full-dataset curation sensitivity
    d = pd.read_csv(R / 'dataset_cleaning_sensitivity_summary.csv')
    fig, axs = plt.subplots(1, 2, figsize=(6.8, 2.85), sharey=True)
    for ax, st in zip(axs, ['Random', 'Scaffold']):
        t = d[d.Validation == st]
        vals = t.AUPRC_mean.to_numpy()
        errs = t.AUPRC_sd.to_numpy()
        ax.bar([0, 1], vals, yerr=errs, color=['#A9C0D6', '#2B5C8F'], edgecolor='#333333', linewidth=0.6, width=0.52, capsize=3.5, error_kw={'lw': 0.9, 'ecolor': '#222222'})
        ax.set_xticks([0, 1], ['Benchmark-faithful', 'Structure-consistent'], fontsize=8.5)
        ax.set_ylim(0, 0.66)
        ax.xaxis.grid(False)
        style_facet_header(ax, st)
        for x, y, e in zip([0, 1], vals, errs):
            ax.text(x, y + e + 0.02, f'{y:.3f}', ha='center', va='bottom', fontsize=8.5)
    axs[0].set_ylabel('Average precision', fontsize=9.5)
    fig.tight_layout(w_pad=1.4)
    save(fig, 'revision_curation_ap.png')

    # Figure 2: Stereochemical encoding sensitivity
    d = pd.read_csv(R / 'chirality_sensitivity_summary.csv')
    fig, ax = plt.subplots(figsize=(5.8, 2.75))
    for i, st in enumerate(['Random', 'Scaffold']):
        t = d[d.Validation == st]
        vals = t.AUPRC_mean.to_numpy()
        ax.plot([0, 1], vals, 'o-', color=C[i], label=st, lw=1.6, ms=5.5)
        for x, y in enumerate(vals):
            ax.annotate(f'{y:.3f}', (x, y), xytext=(0, 8 if i == 0 else -15), textcoords='offset points', ha='center', fontsize=8.5)
    ax.set_xticks([0, 1], ['Achiral fingerprints', 'Chirality-aware fingerprints'], fontsize=9)
    ax.set_xlim(-0.28, 1.28)
    ax.set_ylim(0.40, 0.51)
    ax.set_ylabel('Mean average precision', fontsize=9.5)
    ax.legend(frameon=True, facecolor='white', edgecolor='#CCCCCC', loc='upper left', fontsize=8.5)
    fig.tight_layout()
    save(fig, 'revision_chirality_ap.png')

    # Figure 3: Saved-partition internal evaluations
    d = pd.read_csv(R / 'publication_master_locked_test_table.csv')
    fig, axs = plt.subplots(1, 2, figsize=(6.8, 2.85), sharey=True)
    for ax, model, title in zip(axs, ['XGBoost', 'GINE'], ['XGBoost (95% bootstrap CI)', 'GINE (21 CPU seeds, range)']):
        t = d[d.Model == model]
        vals = t.AUPRC.to_numpy()
        lo = t.AUPRC_CI_low.to_numpy()
        hi = t.AUPRC_CI_high.to_numpy()
        col = C[0] if model == 'XGBoost' else C[1]
        ax.errorbar([0, 1], vals, yerr=np.vstack([vals - lo, hi - vals]), fmt='o', color=col, capsize=4, ms=5.5, lw=1.3)
        for x, y in enumerate(vals):
            ax.annotate(f'{y:.3f}', (x, y), xytext=(8, 0), textcoords='offset points', va='center', fontsize=8.5)
        ax.axhline(10 / 145, color='#666666', ls='--', lw=0.9)
        ax.set_xticks([0, 1], ['Random', 'Scaffold'], fontsize=9)
        ax.set_xlim(-0.45, 1.55)
        ax.set_ylim(0, 0.88)
        ax.xaxis.grid(False)
        style_facet_header(ax, title)
    axs[0].set_ylabel('Average precision', fontsize=9.5)
    fig.tight_layout(w_pad=1.4)
    save(fig, 'revision_saved_partition_ap.png')

    # Figure 5: Exploratory GINE repetitions
    cpu = pd.read_csv(R / 'gine_locked_multiseed_runs.csv')
    mps = pd.read_csv(R / 'gine_locked_multiseed_runs_mps_fixedseed.csv')
    fig, axs = plt.subplots(1, 2, figsize=(6.8, 2.95), sharey=True)
    for ax, df, title in zip(axs, [cpu, mps], ['CPU: 21 varying seeds', 'MPS: 10 repeats at seed 42']):
        for i, st in enumerate(['Random', 'Scaffold']):
            vals = df[df.Test_Strategy == st].AUPRC.to_numpy()
            xs = i + np.linspace(-0.12, 0.12, len(vals))
            ax.scatter(xs, vals, s=22, color=C[i], alpha=0.82, edgecolors='#222222', linewidths=0.3)
            ax.plot([i - 0.22, i + 0.22], [vals.mean()] * 2, color='#111111', lw=1.4)
            ax.scatter([i], [0.0644 if i == 0 else 0.1501], marker='x', s=48, color='#111111', linewidths=1.3, zorder=4)
        ax.set_xticks([0, 1], ['Random', 'Scaffold'], fontsize=9)
        ax.set_xlim(-0.5, 1.5)
        ax.set_ylim(0, 0.72)
        ax.xaxis.grid(False)
        style_facet_header(ax, title)
    axs[0].set_ylabel('Average precision', fontsize=9.5)
    fig.tight_layout(w_pad=1.4)
    save(fig, 'revision_gine_variability.png')

    # Figure 4: Training-set similarity of detected vs missed toxic compounds
    err = pd.read_csv(R / 'toxicity_positive_similarity_error_analysis.csv')
    groups = [
        ('Random', 'Correctly Detected', 'Random\nDetected', C[0]),
        ('Random', 'False Negative', 'Random\nMissed', '#A9C0D6'),
        ('Scaffold', 'Correctly Detected', 'Scaffold\nDetected', C[1]),
        ('Scaffold', 'False Negative', 'Scaffold\nMissed', '#E0B0B5'),
    ]
    fig, ax = plt.subplots(figsize=(6.2, 2.9))
    data_list = [err[(err.Validation == v) & (err.Detection == det)].max_train_similarity.to_numpy() for v, det, _, _ in groups]
    bp = ax.boxplot(data_list, positions=[0, 1, 2, 3], widths=0.5, patch_artist=True, showfliers=False,
                    medianprops={'color': '#111111', 'lw': 1.4}, boxprops={'lw': 0.9, 'color': '#333333'},
                    whiskerprops={'lw': 0.9, 'color': '#333333'}, capprops={'lw': 0.9, 'color': '#333333'})
    for patch, (_, _, _, col) in zip(bp['boxes'], groups):
        patch.set_facecolor(col)
        patch.set_alpha(0.35)
    rng = np.random.default_rng(42)
    for idx, (vals, (_, _, _, col)) in enumerate(zip(data_list, groups)):
        xs = idx + rng.uniform(-0.10, 0.10, size=len(vals))
        ax.scatter(xs, vals, s=26, color=col, edgecolors='#222222', linewidths=0.5, zorder=4)
    ax.set_xticks([0, 1, 2, 3], [lbl for _, _, lbl, _ in groups], fontsize=8.5)
    ax.set_ylim(0.10, 1.05)
    ax.xaxis.grid(False)
    ax.set_ylabel('Maximum training-set Tanimoto similarity', fontsize=9)
    ax.set_title('Training-set similarity of detected vs. missed positives', fontsize=9.5, pad=6)
    fig.tight_layout()
    save(fig, 'toxicity_positive_similarity_false_negatives.png')

    # Figure 6: Compact hERG PDB 5VA2 context schematic
    fig, axs = plt.subplots(1, 2, figsize=(6.6, 3.1), gridspec_kw={'width_ratios': [1, 1.08]})
    for ax, p, title in zip(axs, [args.ribbon_side, args.ribbon_top], ['A. Side view', 'B. Channel-axis view']):
        ax.imshow(crop_white(p))
        ax.set_axis_off()
        ax.set_anchor('N')
        ax.set_title(title, loc='left', fontsize=9.5, pad=6)
    fig.suptitle('hERG potassium channel (PDB 5VA2) — proposed future context', fontsize=10.5, fontweight='bold', y=0.98)
    fig.subplots_adjust(top=0.84, bottom=0.04, wspace=0.06)
    save(fig, 'revision_herg_ribbon_context.png')
    print('Saved five RStudio-style Times New Roman figures.')


if __name__ == '__main__':
    main()
