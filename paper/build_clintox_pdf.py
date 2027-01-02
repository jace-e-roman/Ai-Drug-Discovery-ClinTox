"""Build paper/ClinTox_Reliability_Manuscript.pdf via Tectonic XeTeX in Times New Roman."""

from pathlib import Path
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import refs as refmod

PAPER = Path(__file__).resolve().parent
ROOT = PAPER.parent
FIGROOT = ROOT / "figures"
OUT_PDF = PAPER / "ClinTox_Reliability_Manuscript.pdf"
WORK = ROOT / "work" / "clintox_tex"
TECTONIC = shutil.which("tectonic") or str(Path.home() / ".local/bin/tectonic")

FIGURES = {
    "Sensitivity to dataset construction": (
        1,
        "revision_curation_ap.png",
        "Full-dataset curation sensitivity for XGBoost. Bars show mean average precision and error bars show standard deviations across fifty dependent fold scores. Evaluation membership changes between datasets.",
        "0.98\\columnwidth",
    ),
    "Stereochemical encoding": (
        2,
        "revision_chirality_ap.png",
        "Mean average precision with achiral and chirality-aware fingerprints on matching full-dataset folds. The difference between the two strategy-specific improvements was not formally tested.",
        "0.95\\columnwidth",
    ),
    "Saved partition internal evaluations": (
        3,
        "revision_saved_partition_ap.png",
        "Saved-partition internal evaluations after development reuse. Left: XGBoost point estimates and conditional 95\\% stratified-bootstrap intervals. Right: GINE CPU means and observed ranges over twenty-one seeds; these ranges are not confidence intervals. Dashed lines indicate prevalence.",
        "0.98\\columnwidth",
    ),
    "Probability accuracy and error analysis": (
        4,
        "toxicity_positive_similarity_false_negatives.png",
        "Development-validation analysis of achiral XGBoost, showing maximum training-set similarity for detected and missed positives at threshold 0.50. Each point is a positive validation molecule. These are not the final chirality-aware model predictions.",
        "0.95\\columnwidth",
    ),
    "Reproducibility of the graph network": (
        5,
        "revision_gine_variability.png",
        "Exploratory GINE repetitions on saved evaluation partitions. Each dot is one run, horizontal bars show means, and crosses mark the original single-run MPS estimates. CPU seeds varied; MPS repeats held seed 42 fixed.",
        "0.98\\columnwidth",
    ),
    "Proposed target specific extension": (
        6,
        "revision_herg_ribbon_context.png",
        "Experimental hERG biological assembly from PDB 5VA2, shown as ribbons in side and channel-axis views. Colors distinguish subunits and do not encode prediction confidence. This is context for proposed future work: no protein features or docking were used in the CT\\_TOX models.",
        "0.95\\columnwidth",
    ),
}

TABLE_CAPTIONS = [
    "Analysis datasets after molecular auditing",
    "Full-dataset classical model comparison",
    "Training-set similarity in the original development-validation partitions",
    "Dataset-curation sensitivity",
    "Chirality sensitivity on matching folds",
    "Nested GINE development results",
    "Saved-partition internal evaluations",
    "Final XGBoost confusion counts at threshold 0.50",
    "Final XGBoost probability accuracy",
    "Original GINE estimate and CPU seed distribution",
    "Conditional paired-bootstrap model differences",
]


def part(text: str, heading: str) -> str:
    m = re.search(rf"(?m)^## {re.escape(heading)}\s*$\n(.*?)(?=^## |\Z)", text, re.S)
    return m.group(1).strip() if m else ""


def clean_section(path: Path, title: str) -> str:
    text = path.read_text()
    out, in_note, skipped = [], False, False
    for line in text.splitlines():
        if not skipped and line.startswith("# "):
            skipped = True
            continue
        if line.lstrip().startswith("> **Author note."):
            in_note = True
            continue
        if in_note:
            if line.lstrip().startswith(">"):
                continue
            in_note = False
        out.append(line)
    body = "\n".join(out).strip()
    body = re.sub(r"(?m)^---\s*$", "", body)
    return f"# {title}\n\n{body}"


def tex_escape(s: str) -> str:
    # Preserve inline code `...` briefly
    code_spans = []
    def _save_code(m):
        code_spans.append(m.group(1))
        return f"@@CODE{len(code_spans)-1}@@"
    s = re.sub(r"`([^`]+)`", _save_code, s)

    # Convert [cite:...] already replaced to [1,2] or handle plain text
    s = s.replace("\\", "\\textbackslash{}")
    for ch, rep in [("&", "\\&"), ("%", "\\%"), ("$", "\\$"), ("#", "\\#"), ("_", "\\_"), ("{", "\\{"), ("}", "\\}")]:
        s = s.replace(ch, rep)
    s = s.replace("~", "\\textasciitilde{}").replace("^", "\\textasciicircum{}")
    # Italicize *...*
    s = re.sub(r"\*([^*]+)\*", r"\\textit{\1}", s)
    # Restore code spans as normal Times New Roman or \texttt (user asked all font Times New Roman)
    for i, c in enumerate(code_spans):
        c_esc = c.replace("\\", "\\textbackslash{}")
        for ch, rep in [("&", "\\&"), ("%", "\\%"), ("$", "\\$"), ("#", "\\#"), ("_", "\\_"), ("{", "\\{"), ("}", "\\}")]:
            c_esc = c_esc.replace(ch, rep)
        s = s.replace(f"@@CODE{i}@@", c_esc)
    # Turn URLs into \url{...}
    s = re.sub(r"(https?://[^\s\)]+)", lambda m: "\\url{" + m.group(1).replace("\\_", "_") + "}", s)
    return s


def md_to_tex(md: str) -> str:
    lines = md.splitlines()
    out = []
    i = 0
    table_idx = 0
    current_sub = ""

    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue

        # H1
        if line.startswith("# "):
            h1 = line[2:].strip()
            out.append(f"\\section*{{{tex_escape(h1)}}}")
            i += 1
            continue

        # H2
        if line.startswith("## "):
            h2 = line[3:].strip()
            current_sub = h2
            out.append(f"\\subsection*{{{tex_escape(h2)}}}")
            i += 1
            continue

        # Markdown table
        if line.startswith("|") and i + 1 < len(lines) and lines[i + 1].lstrip().startswith("|---"):
            header = [c.strip() for c in line.strip("|").split("|")]
            i += 2
            rows = []
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            ncols = len(header)
            wide = ncols >= 6 or sum(len(h) for h in header) > 48
            env = "table*" if wide else "table"
            colspec = "l" + "r" * (ncols - 1)
            cap = TABLE_CAPTIONS[table_idx] if table_idx < len(TABLE_CAPTIONS) else f"Summary {table_idx + 1}"
            table_idx += 1
            out.append(f"\\begin{{{env}}}[htbp]")
            out.append("\\centering")
            out.append(f"\\begin{{minipage}}{{\\linewidth}}\\centering")
            out.append(f"\\textbf{{Table {table_idx}.}} {tex_escape(cap)}\\par\\vspace{{3pt}}")
            out.append("\\scriptsize")
            out.append("\\setlength{\\tabcolsep}{4pt}")
            out.append(f"\\begin{{tabular}}{{{colspec}}}")
            out.append("\\toprule")
            out.append(" & ".join(f"\\textbf{{{tex_escape(h)}}}" for h in header) + " \\\\")
            out.append("\\midrule")
            for r in rows:
                out.append(" & ".join(tex_escape(c) for c in r) + " \\\\")
            out.append("\\bottomrule")
            out.append("\\end{tabular}")
            out.append("\\end{minipage}")
            out.append(f"\\end{{{env}}}")
            continue

        # Paragraph
        para_lines = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not lines[i].startswith("#") and not lines[i].startswith("|"):
            para_lines.append(lines[i].rstrip())
            i += 1
        para = " ".join(para_lines)
        out.append(tex_escape(para) + "\n")

        # Insert figure at end of matching subsection if next is heading/EOF
        if current_sub in FIGURES:
            nxt = lines[i].strip() if i < len(lines) else ""
            if not nxt or nxt.startswith("#"):
                fnum, fname, fcap, fwidth = FIGURES[current_sub]
                fpath = (FIGROOT / fname).as_posix()
                out.append("\\begin{figure}[htbp]")
                out.append("\\centering")
                out.append(f"\\includegraphics[width={fwidth}]{{{fpath}}}")
                out.append(f"\\par\\vspace{{3pt}}{{\\footnotesize\\textbf{{Figure {fnum}.}} {fcap}\\par}}")
                out.append("\\end{figure}\n")
                FIGURES.pop(current_sub)

    return "\n".join(out)


def build_references(ref_keys: list[str], db: dict) -> str:
    items = []
    for idx, key in enumerate(ref_keys, start=1):
        rec = db.get(key)
        if not rec:
            continue
        authors = rec.get("author", "")
        # Clean Pedregosa et al. and format BibTeX 'and'-separated authors consistently
        if key == "pedregosa2012":
            authors = "Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al."
        elif " and " in authors:
            authors = refmod._authors(authors)
        year = rec.get("year")
        title = rec.get("title", "")
        if key == "Wang_2017":
            title = "Cryo-EM Structure of the Open Human Ether-à-go-go-Related K$^+$ Channel hERG"
        journal = rec.get("journal")
        vol = rec.get("volume")
        pages = rec.get("pages")
        doi = rec.get("doi")
        note = rec.get("note")

        parts = []
        if authors:
            parts.append(tex_escape(authors))
        if year:
            parts.append(f"({year})")
        if title:
            parts.append(title if key == "Wang_2017" else tex_escape(title))
        if journal:
            j_abbr = refmod.ABBREV.get(journal, journal)
            j_str = f"\\textit{{{tex_escape(j_abbr)}}}"
            if vol:
                j_str += f" \\textbf{{{tex_escape(vol)}}}"
            if pages:
                j_str += f", {tex_escape(pages)}"
            parts.append(j_str + ".")
        if doi:
            parts.append(f"\\url{{https://doi.org/{doi}}}")
        elif note:
            parts.append(tex_escape(note))
        items.append(f"\\par\\noindent\\hangindent=1.4em\\hangafter=1 {idx}.~ " + " ".join(parts))
    return "\n".join(items)


def main():
    WORK.mkdir(parents=True, exist_ok=True)
    aj = (PAPER / "ajur_sections.md").read_text()

    body_md = "\n\n".join([
        clean_section(PAPER / "01_introduction.md", "Introduction"),
        clean_section(PAPER / "03_results.md", "Results"),
        clean_section(PAPER / "04_discussion.md", "Discussion"),
        clean_section(PAPER / "05_limitations.md", "Limitations"),
        clean_section(PAPER / "02_methods.md", "Methods"),
        "# Conclusions\n\n" + part(aj, "CONCLUSIONS"),
        "# Acknowledgments\n\n" + part(aj, "ACKNOWLEDGMENTS"),
        "# Code and Data Availability\n\n" + part(aj, "CODE AND DATA AVAILABILITY"),
    ])

    # Replace [cite:keys] with numbered brackets [1,2] and track order
    db = refmod.load()
    order = []
    def _cite(m):
        nums = []
        for k in [x.strip() for x in m.group(1).split(",") if x.strip()]:
            if k not in order:
                order.append(k)
            nums.append(str(order.index(k) + 1))
        return "[" + ",".join(nums) + "]"

    abstract_raw = re.sub(r"\[cite:([^\]]+)\]", _cite, part(aj, "ABSTRACT"))
    body_cited = re.sub(r"\[cite:([^\]]+)\]", _cite, body_md)

    body_tex = md_to_tex(body_cited)
    refs_tex = build_references(order, db)

    logo_path = (PAPER / "assets" / "qevora-drugdev-logo.png").as_posix()
    orcid_path = (PAPER / "assets" / "orcid_icon.pdf").as_posix()
    title = " ".join(part(aj, "TITLE").split())
    contribution = (
        "This study combines a structure-label audit, representation and split comparisons, "
        "controlled curation and fragment ablations, and repeated graph-network training to "
        "characterize the reliability of the ClinTox CT\\_TOX benchmark. It distinguishes "
        "development reuse from independent validation."
    )
    keywords = tex_escape(part(aj, "KEYWORDS"))

    tex = f"""\\documentclass[10pt,twocolumn]{{article}}
\\usepackage[margin=0.7in,top=0.72in,bottom=0.75in,columnsep=0.24in]{{geometry}}
\\usepackage{{fontspec}}
\\setmainfont{{Times New Roman}}
\\usepackage{{graphicx}}
\\usepackage{{booktabs}}
\\usepackage{{url}}
\\usepackage[hidelinks]{{hyperref}}
\\urlstyle{{same}}
\\setlength{{\\parskip}}{{4pt}}
\\setlength{{\\parindent}}{{0pt}}

\\begin{{document}}
\\twocolumn[{{
\\begin{{center}}
{{\\LARGE\\bfseries {tex_escape(title)}\\par}}
\\vspace{{6pt}}
{{\\normalsize Jace E. Roman\\hspace{{2.5pt}}\\href{{https://orcid.org/0009-0005-9268-2049}}{{\\raisebox{{0.25ex}}{{\\includegraphics[height=1.65ex]{{{orcid_path}}}}}}}\\par}}
\\vspace{{2pt}}
{{\\small Department of Public Health, Temple University, Philadelphia, PA\\\\
Correspondence: jace.roman@temple.edu, jace@qevora.dev\\par}}
\\end{{center}}
\\vspace{{-4pt}}
\\noindent\\includegraphics[width=1.65in]{{{logo_path}}}
\\vspace{{2pt}}
\\hrule height 0.6pt
\\vspace{{6pt}}
{{\\small\\textbf{{Abstract}}\\par\\vspace{{2pt}}
{tex_escape(abstract_raw)}\\par}}
\\vspace{{5pt}}
{{\\small\\textbf{{Contribution}}\\par\\vspace{{2pt}}
{contribution}\\par}}
\\vspace{{5pt}}
{{\\small\\textbf{{Keywords:}} {keywords}\\par}}
\\vspace{{6pt}}
\\hrule height 0.6pt
\\vspace{{10pt}}
}}]

{body_tex}

\\clearpage
\\section*{{References}}
{{\\footnotesize
{refs_tex}
}}

\\end{{document}}
"""

    tex_path = WORK / "manuscript.tex"
    tex_path.write_text(tex)
    r = subprocess.run([TECTONIC, str(tex_path), "-o", str(WORK)], capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        sys.exit(1)
    shutil.copy2(WORK / "manuscript.pdf", OUT_PDF)
    print("Built:", OUT_PDF)


if __name__ == "__main__":
    main()
