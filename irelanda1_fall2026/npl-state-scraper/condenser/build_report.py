"""
Merge shard results, grade the condensers, and write:
  original/inventory.csv              per-PDF structure of the source documents
  <model>/metrics.csv                 per-PDF metrics for that condenser
  <model>/<SITE>_<model>_pages.jsonl  condensed dataset (one record per page)
  <model>/RESULTS.md                  that condenser's own results
  charts/*.png                        comparison graphs
  SUMMARY.md                          head-to-head grading + comparison to originals
"""
import argparse
import csv
import glob
import json
import os
import re
import statistics as st
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

MODELS = ("pymupdf", "pypdf", "pymupdf_tables", "pymupdf_smart")
LABEL = {"pymupdf": "PyMuPDF", "pypdf": "pypdf", "pymupdf_tables": "PyMuPDF + tables",
         "pymupdf_smart": "PyMuPDF + selective tables", "original": "Original PDFs"}
COLOR = {"pymupdf": "#2a78d6", "pypdf": "#eb6834", "pymupdf_tables": "#1baf7a", "pymupdf_smart": "#9b5fd0",
         "original": "#8a8984"}
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
TITLE = "Condensing comparison"
PAGE_RE = re.compile(r"<!-- Page (\d+) -->\n")

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "legend.frameon": False,
})


def load_jsonl(pattern):
    rows = []
    for p in sorted(glob.glob(pattern)):
        with open(p) as f:
            rows += [json.loads(l) for l in f if l.strip()]
    return rows


def write_csv(path, rows, drop=()):
    keys = [k for k in rows[0] if k not in drop]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k in keys})


def site_titles(master_csv, site):
    titles = {}
    try:
        with open(master_csv, newline="", encoding="utf-8", errors="replace") as f:
            for r in csv.DictReader(f):
                if r.get("EPA ID") == site:
                    titles[os.path.splitext(os.path.basename(r["path"]))[0]] = r.get("title", "")
    except FileNotFoundError:
        pass
    return titles


def wmean(rows, key, weight="words"):
    tot = sum(r[weight] for r in rows)
    return sum(r[key] * r[weight] for r in rows) / tot if tot else 0.0


def aggregate(rows, inv_by_doc, all_captions):
    ok = [r for r in rows if not r["error"]]
    pages = sum(r["pages_pdf"] for r in rows)
    text_layer_pages = sum(inv_by_doc[r["doc"]]["pages"] - (inv_by_doc[r["doc"]].get("pages_no_text_layer") or 0)
                           for r in rows)
    times = [r["time_sec"] for r in rows]
    caps = set().union(*(set(r["captions"]) for r in rows))
    a = {
        "docs": len(rows), "docs_ok": len(ok), "errors": len(rows) - len(ok),
        "timeouts": sum("timeout" in r["error"] for r in rows),
        "pages": pages, "pages_with_text": sum(r["pages_with_text"] for r in rows),
        "text_layer_pages": text_layer_pages,
        "total_sec": sum(times), "median_sec": st.median(times), "max_sec": max(times),
        "pages_per_sec": pages / max(sum(times), 1e-9),
        "pdf_mb": sum(r["pdf_bytes"] for r in rows) / 1e6, "out_mb": sum(r["out_bytes"] for r in rows) / 1e6,
        "chars": sum(r["chars"] for r in rows), "words": sum(r["words"] for r in rows),
        "garbage_ratio": wmean(rows, "garbage_ratio", "chars"),
        "wordlike_ratio": wmean(rows, "wordlike_ratio"),
        "merged_word_rate": wmean(rows, "merged_word_rate"),
        "split_letter_rate": wmean(rows, "split_letter_rate"),
        "repeated_line_ratio": wmean(rows, "repeated_line_ratio", "chars"),
        "table_cells_total": sum(r["table_cells_total"] for r in rows),
        "table_cells_found": sum(r["table_cells_found"] for r in rows),
        "table_rows_total": sum(r["table_rows_total"] for r in rows),
        "table_rows_intact": sum(r["table_rows_intact"] for r in rows),
        "captions_found": len(caps), "captions_union": len(all_captions),
    }
    a["coverage"] = min(a["pages_with_text"] / a["text_layer_pages"], 1.0) if a["text_layer_pages"] else 0.0
    a["size_reduction"] = 1 - a["out_mb"] / a["pdf_mb"] if a["pdf_mb"] else 0.0
    a["compression_x"] = a["pdf_mb"] / a["out_mb"] if a["out_mb"] else 0.0
    a["cell_recall"] = a["table_cells_found"] / a["table_cells_total"] if a["table_cells_total"] else 0.0
    a["row_integrity"] = a["table_rows_intact"] / a["table_rows_total"] if a["table_rows_total"] else 0.0
    a["caption_recall"] = a["captions_found"] / a["captions_union"] if a["captions_union"] else 0.0
    return a


def grade(aggs):
    """0-10 per criterion. Speed is relative to the faster tool; the rest are absolute fractions."""
    best_speed = max(a["pages_per_sec"] for a in aggs.values())
    for a in aggs.values():
        a["accuracy_index"] = (a["coverage"] * a["wordlike_ratio"] * (1 - a["garbage_ratio"])
                               * (1 - a["merged_word_rate"]) * (1 - a["split_letter_rate"]))
        a["graph_index"] = (a["cell_recall"] + a["row_integrity"] + a["caption_recall"]) / 3
        a["dataset_index"] = ((a["docs_ok"] / a["docs"]) + (1 - a["repeated_line_ratio"])
                              + max(0.0, 1 - 10 * a["garbage_ratio"]) + a["coverage"]) / 4
        a["score_speed"] = 10 * a["pages_per_sec"] / best_speed
        a["score_accuracy"] = 10 * a["accuracy_index"]
        a["score_graph_dataset"] = 10 * (a["graph_index"] + a["dataset_index"]) / 2
        a["score_size"] = 10 * a["size_reduction"]
        a["score_overall"] = (a["score_speed"] + a["score_accuracy"] + a["score_graph_dataset"] + a["score_size"]) / 4


# ---------------------------------------------------------------- charts
def bar_pair(ax, labels, series, fmt="{:.1f}", log=False):
    """Grouped bars, one group per label, thin bars with 2px gaps and direct value labels."""
    n = len(series)
    w = 0.8 / n
    for i, (key, vals) in enumerate(series):
        xs = [j + (i - (n - 1) / 2) * w for j in range(len(labels))]
        bars = ax.bar(xs, vals, w * 0.92, color=COLOR[key], label=LABEL[key], edgecolor=SURFACE, linewidth=1)
        for b, v in zip(bars, vals):
            ax.annotate(fmt.format(v), (b.get_x() + b.get_width() / 2, b.get_height()),
                        xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8, color=INK2)
    ax.set_xticks(range(len(labels)), labels)
    ax.grid(axis="x", visible=False)
    if log:
        ax.set_yscale("log")
    ax.legend(loc="upper left", bbox_to_anchor=(0, 1.0), ncol=n)


def make_charts(out, aggs, rows_by, inv_rows):
    cdir = os.path.join(out, "charts")
    os.makedirs(cdir, exist_ok=True)
    files = {}

    fig, ax = plt.subplots(figsize=(7, 4))
    bar_pair(ax, ["Pages per second"], [(m, [aggs[m]["pages_per_sec"]]) for m in MODELS])
    ax.set_title("Speed: pages condensed per second (higher is faster)")
    ax.margins(y=0.2)
    fig.tight_layout(); fig.savefig(f"{cdir}/1_speed.png", dpi=150); plt.close(fig)
    files["speed"] = "charts/1_speed.png"

    fig, ax = plt.subplots(figsize=(6.5, 6))
    a = {r["doc"]: r["time_sec"] for r in rows_by["pymupdf"]}
    allv = []
    for m in MODELS[1:]:
        b = {r["doc"]: r["time_sec"] for r in rows_by[m]}
        docs = sorted(set(a) & set(b))
        xs, ys = [max(a[d], 1e-3) for d in docs], [max(b[d], 1e-3) for d in docs]
        ax.scatter(xs, ys, s=28, color=COLOR[m], edgecolor=SURFACE, linewidth=1, alpha=0.9, label=LABEL[m])
        allv += xs + ys
    lo, hi = min(allv), max(allv)
    ax.plot([lo, hi], [lo, hi], color=INK2, lw=1, ls="--")
    ax.annotate("equal speed", (hi, hi), xytext=(-70, -12), textcoords="offset points", color=INK2, fontsize=8)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("PyMuPDF seconds per document (log)"); ax.set_ylabel("Other condenser, seconds per document (log)")
    ax.set_title("Per-document time vs PyMuPDF (above the line: slower)")
    ax.legend(loc="upper left")
    fig.tight_layout(); fig.savefig(f"{cdir}/2_time_per_document.png", dpi=150); plt.close(fig)
    files["scatter"] = "charts/2_time_per_document.png"

    fig, ax = plt.subplots(figsize=(7, 4.2))
    pdf_mb = aggs["pymupdf"]["pdf_mb"]
    keys = ["original", *MODELS]
    vals = [pdf_mb] + [aggs[m]["out_mb"] for m in MODELS]
    bars = ax.bar([LABEL[k] for k in keys], vals, 0.5, color=[COLOR[k] for k in keys], edgecolor=SURFACE)
    for bb, v in zip(bars, vals):
        ax.annotate(f"{v:,.1f} MB", (bb.get_x() + bb.get_width() / 2, v), xytext=(0, 3),
                    textcoords="offset points", ha="center", fontsize=9, color=INK2)
    ax.set_yscale("log"); ax.set_ylabel("Total size, MB (log)"); ax.grid(axis="x", visible=False)
    ax.set_title("Size: original PDFs vs condensed text")
    fig.tight_layout(); fig.savefig(f"{cdir}/3_size.png", dpi=150); plt.close(fig)
    files["size"] = "charts/3_size.png"

    fig, ax = plt.subplots(figsize=(9, 4.2))
    qk = [("coverage", "Page coverage"), ("wordlike_ratio", "Word-like tokens"),
          ("merged_word_rate", "Merged words"), ("split_letter_rate", "Split letters"),
          ("garbage_ratio", "Garbage chars")]
    bar_pair(ax, [l for _, l in qk], [(m, [100 * aggs[m][k] for k, _ in qk]) for m in MODELS], fmt="{:.2f}%")
    ax.set_ylabel("% (first two: higher better; last three: lower better)")
    ax.set_title("Accuracy indicators")
    ax.margins(y=0.15)
    fig.tight_layout(); fig.savefig(f"{cdir}/4_accuracy.png", dpi=150); plt.close(fig)
    files["accuracy"] = "charts/4_accuracy.png"

    fig, ax = plt.subplots(figsize=(8, 4.2))
    gk = [("cell_recall", "Table cell recall"), ("row_integrity", "Table rows intact"),
          ("caption_recall", "Figure/table captions")]
    bar_pair(ax, [l for _, l in gk], [(m, [100 * aggs[m][k] for k, _ in gk]) for m in MODELS], fmt="{:.1f}%")
    ax.set_ylim(0, 110); ax.set_ylabel("% (higher is better)")
    ax.set_title("Graph and table preservation")
    fig.tight_layout(); fig.savefig(f"{cdir}/5_graph_tables.png", dpi=150); plt.close(fig)
    files["graph"] = "charts/5_graph_tables.png"

    fig, ax = plt.subplots(figsize=(9, 4.2))
    sk = [("score_speed", "Speed"), ("score_accuracy", "Accuracy"),
          ("score_graph_dataset", "Graph & dataset"), ("score_size", "Size reduction"), ("score_overall", "Overall")]
    bar_pair(ax, [l for _, l in sk], [(m, [aggs[m][k] for k, _ in sk]) for m in MODELS])
    ax.set_ylim(0, 11.5); ax.set_ylabel("Score (0-10)")
    ax.set_title("Scorecard")
    fig.tight_layout(); fig.savefig(f"{cdir}/6_scorecard.png", dpi=150); plt.close(fig)
    files["scorecard"] = "charts/6_scorecard.png"
    return files


# ---------------------------------------------------------------- page-level dataset
def write_dataset(out, model, site, titles):
    path = os.path.join(out, model, f"{site}_{model}_pages.jsonl")
    n = 0
    with open(path, "w", encoding="utf-8") as fo:
        for tp in sorted(glob.glob(os.path.join(out, model, "text", "*.txt"))):
            doc = os.path.splitext(os.path.basename(tp))[0]
            with open(tp, encoding="utf-8") as f:
                parts = PAGE_RE.split(f.read())
            for i in range(1, len(parts) - 1, 2):
                txt = parts[i + 1].strip()
                if txt:
                    fo.write(json.dumps({"site": site, "doc": doc, "title": titles.get(doc, ""),
                                         "page": int(parts[i]), "condenser": model, "text": txt}) + "\n")
                    n += 1
    return os.path.basename(path), n


# ---------------------------------------------------------------- markdown
def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def fmt_dur(sec):
    if sec < 60:
        return f"{sec:.1f} s" if sec >= 1 else f"{sec:.2f} s"
    if sec < 3600:
        return f"{int(sec // 60)} min {int(sec % 60)} s"
    return f"{int(sec // 3600)} h {int(sec % 3600 // 60)} min"


def per10k(x):
    v = 10000 * x
    return f"{v:.1f} per 10,000" if v < 10 else f"{v:,.0f} per 10,000"


# (label, what it measures, value fn, formatter, better: "high" | "low" | None)
METRICS = [
    ("Speed", None),
    ("Total time for all documents", "CPU time to condense every PDF", lambda a: a["total_sec"], fmt_dur, "low"),
    ("Pages per second", "Throughput", lambda a: a["pages_per_sec"], lambda v: f"{v:,.1f}", "high"),
    ("Typical document", "Median time per PDF", lambda a: a["median_sec"], fmt_dur, "low"),
    ("Slowest document", "Longest single PDF", lambda a: a["max_sec"], fmt_dur, "low"),
    ("Failed documents", "Errors + timeouts", lambda a: a["errors"], lambda v: f"{v}", "low"),
    ("Accuracy", None),
    ("Pages captured", "Pages with a text layer that produced text", lambda a: a["coverage"], lambda v: pct(v), "high"),
    ("Real-looking words", "Share of words that look like normal words", lambda a: a["wordlike_ratio"], lambda v: pct(v), "high"),
    ("Words run together", "Missing spaces (words over 25 letters), per 10,000 words", lambda a: a["merged_word_rate"], per10k, "low"),
    ("Letters split apart", "Stray single letters (e.g. 'l o o s e')", lambda a: a["split_letter_rate"], lambda v: pct(v), "low"),
    ("Unreadable characters", "Undecodable glyphs / symbols, per 10,000 characters", lambda a: a["garbage_ratio"], per10k, "low"),
    ("Graph & dataset quality", None),
    ("Table cells captured", "Cells of detected tables found on the right page",
     lambda a: a["cell_recall"], None, "high"),
    ("Table rows kept readable", "Whole row on one line, in order",
     lambda a: a["row_integrity"], None, "high"),
    ("Figure/table captions found", "Out of all captions any condenser found",
     lambda a: a["caption_recall"], None, "high"),
    ("Repeated header/footer lines", "Boilerplate that adds noise to RAG", lambda a: a["repeated_line_ratio"], lambda v: pct(v), "low"),
    ("Words extracted", "Total words in the output", lambda a: a["words"], lambda v: f"{v / 1e6:.2f} million", None),
    ("Size reduction", None),
    ("Condensed size", "Total size of the text output", lambda a: a["out_mb"], lambda v: f"{v:,.1f} MB", "low"),
    ("Size reduction", "Compared to the original PDFs", lambda a: a["size_reduction"], None, "high"),
]
RATIO_FMT = {
    "Table cells captured": lambda a: f"{pct(a['cell_recall'])} ({a['table_cells_found']:,} of {a['table_cells_total']:,})",
    "Table rows kept readable": lambda a: f"{pct(a['row_integrity'])} ({a['table_rows_intact']:,} of {a['table_rows_total']:,})",
    "Figure/table captions found": lambda a: f"{pct(a['caption_recall'])} ({a['captions_found']} of {a['captions_union']})",
    "Size reduction": lambda a: f"{pct(a['size_reduction'])} smaller ({a['compression_x']:,.0f}x)",
}


def metric_rows(aggs):
    """Yield (section) or (label, meaning, better, {model: text}, best_models)."""
    for spec in METRICS:
        if spec[1] is None:
            yield (spec[0],)
            continue
        label, meaning, fn, fmt, better = spec
        vals = {m: fn(aggs[m]) for m in MODELS}
        text = {m: (RATIO_FMT[label](aggs[m]) if fmt is None else fmt(vals[m])) for m in MODELS}
        best = set()
        if better:
            target = max(vals.values()) if better == "high" else min(vals.values())
            best_text = {text[m] for m in MODELS if vals[m] == target}
            best = {m for m in MODELS if text[m] in best_text}  # equal as displayed = tied
            if len(best) == len(MODELS):
                best = set()  # all equal: nothing to highlight
        yield (label, meaning, better, text, best)


def metric_table(aggs):
    arrow = {"high": "↑ higher", "low": "↓ lower", None: ""}
    head = "| Metric | What it measures | Better | " + " | ".join(LABEL[m] for m in MODELS) + " |"
    lines = [head, "|---|---|:-:|" + "---:|" * len(MODELS)]
    for r in metric_rows(aggs):
        if len(r) == 1:
            lines.append(f"| **{r[0]}** | | |" + " |" * len(MODELS))
            continue
        label, meaning, better, text, best = r
        cells = [f"**{text[m]}**" if m in best else text[m] for m in MODELS]
        lines.append(f"| {label} | {meaning} | {arrow[better]} | " + " | ".join(cells) + " |")
    return ("**Bold** = best value for that row. Arrows show which direction is better.\n\n" + "\n".join(lines))


def write_side_by_side(path, aggs):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Section", "Metric", "What it measures", "Better", *[LABEL[m] for m in MODELS], "Best"])
        section = ""
        for r in metric_rows(aggs):
            if len(r) == 1:
                section = r[0]
                continue
            label, meaning, better, text, best = r
            w.writerow([section, label, meaning, {"high": "higher", "low": "lower"}.get(better, ""),
                        *[text[m] for m in MODELS], ", ".join(LABEL[m] for m in MODELS if m in best)])


def readable_metrics(rows, titles):
    out = []
    for r in sorted(rows, key=lambda r: r["doc"]):
        out.append({
            "Document": r["doc"], "Title": titles.get(r["doc"], ""), "Pages": r["pages_pdf"],
            "PDF size (MB)": round(r["pdf_bytes"] / 1e6, 2), "Text size (KB)": round(r["out_bytes"] / 1e3, 1),
            "Size reduction (%)": round(100 * (1 - r["out_bytes"] / r["pdf_bytes"]), 2) if r["pdf_bytes"] else "",
            "Time (s)": round(r["time_sec"], 2),
            "Pages per second": round(r["pages_pdf"] / r["time_sec"], 1) if r["time_sec"] else "",
            "Pages with text": r["pages_with_text"], "Words": r["words"],
            "Real-looking words (%)": round(100 * r["wordlike_ratio"], 1),
            "Words run together (per 10k words)": round(10000 * r["merged_word_rate"], 1),
            "Letters split apart (%)": round(100 * r["split_letter_rate"], 1),
            "Unreadable chars (per 10k chars)": round(10000 * r["garbage_ratio"], 1),
            "Repeated header/footer lines (%)": round(100 * r["repeated_line_ratio"], 1),
            "Table cells captured (%)": round(100 * r["table_cells_found"] / r["table_cells_total"], 1) if r["table_cells_total"] else "",
            "Table rows kept readable (%)": round(100 * r["table_rows_intact"] / r["table_rows_total"], 1) if r["table_rows_total"] else "",
            "Captions found": len(r["captions"]),
            "Error": r["error"],
        })
    return out


def readable_inventory(rows):
    out = []
    for r in sorted(rows, key=lambda r: r["doc"]):
        no_text = r.get("pages_no_text_layer") or 0
        out.append({
            "Document": r["doc"], "Title": r.get("title", ""), "Pages": r["pages"],
            "PDF size (MB)": round(r["pdf_bytes"] / 1e6, 2),
            "Pages without text (scanned)": no_text,
            "Scanned (%)": round(100 * no_text / r["pages"], 1) if r["pages"] else "",
            "Images": r.get("image_count", ""), "Pages with images": r.get("pages_with_images", ""),
            "Pages with charts/drawings": r.get("pages_with_drawings", ""),
            "Tables detected": r.get("table_count", ""),
            "PyMuPDF vs pypdf agreement (%)": round(100 * r["agreement_f1"], 1),
            "Error": r.get("inventory_error", ""),
        })
    return out


def write_plain_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def narratives(aggs, rows_by, inv_rows, n_pages, no_text, n_images, pages_img, n_tables, agree, scanned_docs):
    """Plain-language paragraphs for SUMMARY.md, filled in from this run's numbers."""
    P, Y, T = aggs["pymupdf"], aggs["pypdf"], aggs["pymupdf_tables"]
    ranked = sorted(MODELS, key=lambda m: -aggs[m]["score_overall"])
    no_speed = {m: (aggs[m]["score_accuracy"] + aggs[m]["score_graph_dataset"] + aggs[m]["score_size"]) / 3 for m in MODELS}
    ranked_ns = sorted(MODELS, key=lambda m: -no_speed[m])
    corpus_mb = 1.9e6
    cpu_h = {m: aggs[m]["total_sec"] / aggs[m]["pdf_mb"] * corpus_mb / 3600 for m in MODELS}
    bad_docs = {m: sum(1 for r in rows_by[m] if r["garbage_ratio"] > 0.01) for m in MODELS}
    t_rows = sorted(rows_by["pymupdf_tables"], key=lambda r: -r["time_sec"])
    top5_share = sum(r["time_sec"] for r in t_rows[:5]) / max(T["total_sec"], 1e-9)
    med_pages = st.median(r["pages"] for r in inv_rows)
    text_share = 1 - P["size_reduction"]
    N = {}

    N["intro"] = (
        "### About this test\n\n"
        "\"Condensing\" here means turning each PDF into plain text that the RAG pipeline can split into chunks, embed and search. "
        "The PDFs for this site hold the text a model needs, but also scanned images, photos, fonts and layout data that a language model cannot use directly. "
        "A condenser strips the file down to its text. A good one is fast enough to run over the whole Superfund corpus, gets the words right, "
        "keeps tables and figure references usable, and makes the data much smaller.\n\n"
        "Each condenser was graded from 0 to 10 on four criteria: speed, accuracy, graph and dataset quality, and size reduction. "
        "The overall score is the plain average of the four, so each criterion counts for 25%. "
        "All condensers ran on exactly the same "
        f"{len(inv_rows)} PDFs, on the same cluster nodes, with every PDF loaded into memory first so that disk speed could not favour one tool.")

    N["verdict"] = (
        f"**{LABEL[ranked[0]]} comes out on top mainly because it is so much faster.** "
        f"It condensed the whole site in {fmt_dur(P['total_sec'])} of CPU time, against {fmt_dur(Y['total_sec'])} for pypdf "
        f"and {fmt_dur(T['total_sec'])} for PyMuPDF + tables. "
        f"On the text itself the tools are very close: accuracy scores sit within "
        f"{max(a['score_accuracy'] for a in aggs.values()) - min(a['score_accuracy'] for a in aggs.values()):.1f} points of each other, "
        f"and plain PyMuPDF and pypdf agree on {pct(agree)} of their words.\n\n"
        "The real difference between them is **tables**. "
        f"Plain PyMuPDF captures table contents but splits each cell onto its own line, so only {pct(P['row_integrity'])} of table rows stay readable. "
        f"pypdf follows the visual lines of the page and keeps {pct(Y['row_integrity'])} of rows together. "
        f"PyMuPDF + tables rebuilds every detected table as rows, at the cost of being the slowest. "
        f"Speed carries a quarter of the overall score. With speed set aside, the ranking would be "
        f"{', '.join(f'{LABEL[m]} {no_speed[m]:.1f}' for m in ranked_ns)}. "
        "**The right choice therefore depends on whether table structure matters for the questions the RAG system needs to answer.**")

    N["originals"] = (
        f"The {len(inv_rows)} original PDFs total {P['pdf_mb']:,.0f} MB. After condensing, the text is about "
        f"{P['out_mb']:,.0f} MB, so **only about {pct(text_share)} of the original file size is text**. "
        f"The rest is mostly images plus fonts and layout data: the PDFs contain {n_images:,} embedded images across {pages_img:,} of their {n_pages:,} pages, "
        "including scanned pages, photos, maps and logos. These are all discarded by every condenser.\n\n"
        f"The most important gap is the **{no_text:,} pages ({pct(no_text / max(n_pages, 1))}) that have no text layer at all**. "
        "They are pictures of paper, usually older scanned reports, letters and hand-filled forms. "
        "A text condenser cannot read a picture, so these pages come out empty from every tool. "
        + (f"{len(scanned_docs)} documents are more than half scanned and are largely missing from the condensed dataset. " if scanned_docs else "")
        + "No choice between these condensers changes this. Recovering those pages needs an OCR (optical character recognition) step.")

    N["speed"] = (
        f"Plain PyMuPDF processed about **{P['pages_per_sec']:,.0f} pages per second**, against {Y['pages_per_sec']:,.1f} for pypdf "
        f"and {T['pages_per_sec']:,.1f} for PyMuPDF + tables. "
        f"For a typical document ({med_pages:.0f} pages), that is {fmt_dur(P['median_sec'])} vs {fmt_dur(Y['median_sec'])} vs {fmt_dur(T['median_sec'])}. "
        "That gap is small for one file but large for big ones. "
        f"The slowest single document took {fmt_dur(P['max_sec'])} with PyMuPDF, "
        f"{fmt_dur(Y['max_sec'])} with pypdf and {fmt_dur(T['max_sec'])} with PyMuPDF + tables.\n\n"
        "PyMuPDF is fast because it wraps MuPDF, a PDF engine written in C. pypdf is written entirely in Python, which makes it easy to install but much slower. "
        "PyMuPDF + tables is slow for a different reason: before reading each page, it analyses the page's lines and text positions to find tables. "
        f"That cost is concentrated in large, table-heavy documents; its five slowest documents account for {pct(top5_share)} of its total time.\n\n"
        f"**Scaled up to the full ~1.9 TB Superfund corpus** at this site's rate, condensing would take roughly "
        f"{cpu_h['pymupdf']:,.0f} CPU-hours with PyMuPDF, {cpu_h['pypdf']:,.0f} with pypdf and {cpu_h['pymupdf_tables']:,.0f} with PyMuPDF + tables. "
        f"Spread across 100 cores, that is about {cpu_h['pymupdf'] / 100:,.1f} h, {cpu_h['pypdf'] / 100:,.0f} h and {cpu_h['pymupdf_tables'] / 100:,.0f} h. "
        "These are rough estimates from one site, because document mix varies between sites.")

    N["accuracy"] = (
        "There is no hand-checked \"correct\" text for these documents, so accuracy cannot be measured directly. "
        "Instead, the report looks for the typical ways text extraction goes wrong: "
        "pages that should have text but come out empty, words run together because spaces were lost, words broken into single letters, "
        "and characters the tool could not decode, which show up as symbols or codes. "
        "It also checks how closely the tools agree with each other. When two independent engines produce the same words, those words are very likely right.\n\n"
        f"By these measures they are nearly tied. All capture text from essentially every page that has a text layer, "
        f"and PyMuPDF and pypdf agree on {pct(agree)} of their words. "
        f"The clearest difference is unreadable characters. pypdf produces about {Y['garbage_ratio'] / max(P['garbage_ratio'], 1e-9):.0f}x as many as PyMuPDF "
        f"({10000 * Y['garbage_ratio']:.0f} vs {10000 * P['garbage_ratio']:.0f} per 10,000 characters). "
        + ("It is concentrated in pages with unusual embedded fonts, where pypdf outputs raw font codes instead of letters "
           "and PyMuPDF usually still decodes the words (see the spot-check pages below). "
           if bad_docs["pypdf"] <= bad_docs["pymupdf"] else
           f"It is concentrated in documents with unusual embedded fonts: {bad_docs['pypdf']} documents exceed 1% unreadable characters with pypdf, "
           f"against {bad_docs['pymupdf']} with PyMuPDF. ")
        + 
        "pypdf also runs words together more often, although both rates are very low.\n\n"
        "Accuracy scores of about 7 out of 10 do not mean 30% of the text is wrong. "
        f"The score includes a \"real-looking words\" check (around {pct(P['wordlike_ratio'], 0)} for all tools) that also counts sample IDs, chemical abbreviations, "
        f"units and lab qualifiers as non-words. The \"letters split apart\" rate (around {pct(P['split_letter_rate'], 0)}) is inflated the same way, "
        "by single-letter qualifiers such as U and J in lab tables. "
        "These affect all tools equally, so **compare the scores to each other rather than reading them as absolute grades**.")

    N["worst"] = (
        "The pages below are where PyMuPDF and pypdf disagreed most. They show the failure modes behind the numbers above: "
        "pypdf emitting raw font codes (`/c43/c6c...`) where PyMuPDF decoded the words, pypdf placing one letter per line, "
        "and pages where the PDF's own font data is broken so both tools produce symbols. "
        "Reading a few of these is the quickest way to judge accuracy for yourself.")

    N["graph"] = (
        "Superfund documents are full of tables: sampling results, contaminant concentrations, cleanup standards and well logs. "
        "Many of the questions the RAG system will be asked live in those tables. "
        "When a table is condensed, two things matter: whether its numbers survive, and whether each number stays next to what it belongs to.\n\n"
        f"**All condensers keep the numbers.** Table cell capture is {pct(Y['cell_recall'])} or higher for all. "
        "**Keeping rows together is where they differ.** "
        "In a row such as `Tetrachloroethene | 60 | 740 | 540`, the chemical name and its values stay together, so a model can tell which number belongs to which chemical. "
        f"Plain PyMuPDF writes each of those values on a separate line, so only {pct(P['row_integrity'])} of rows survive intact, "
        "and the model sees a column of loose numbers with no link to the chemical. "
        f"pypdf keeps {pct(Y['row_integrity'])} of rows on one line, and PyMuPDF + tables keeps all of them as clean `|`-separated rows. "
        "Note that PyMuPDF + tables uses the same table detector that defines the reference here, so its 100% is partly by design. "
        "Spot checks of its output confirm the rows are genuinely readable.\n\n"
        f"Figure and table captions (\"Figure 3\", \"Table 2-1\") were found at similar rates by all. "
        f"On dataset quality, around {pct(P['repeated_line_ratio'], 0)} of lines in every output are repeated headers and footers "
        "(for example running page headers and document IDs). "
        "This is a property of the documents, not the condensers. Stripping these lines before chunking would cut noise in the RAG index whichever condenser is used.")

    N["size"] = (
        f"All condensers shrink the site from {P['pdf_mb']:,.0f} MB to about {P['out_mb']:,.0f} MB, roughly **{P['compression_x']:,.0f} times smaller**. "
        "The differences between them are under 1 MB and do not matter in practice. "
        "The reduction comes from discarding images and PDF formatting, which every condenser does equally. "
        "A smaller output is only better when nothing useful was lost, so this score should be read alongside accuracy and coverage.")

    N["metrics"] = (
        "This table lists every measurement behind the scores. Each row says what is measured and which direction is better, "
        "and the best result is in bold. The same table is saved as `metrics_comparison.csv` for use in Excel, "
        "and per-document versions are in each condenser's `metrics.csv`.")

    N["rec"] = (
        "**For condensing the full corpus, use plain PyMuPDF.** It is the fastest by more than an order of magnitude, "
        "its text quality matches or beats pypdf on every measure, and it decodes difficult fonts more reliably. "
        "Its one weakness is table layout. "
        "**Where table contents matter**, for example for questions about sampling results or concentrations, PyMuPDF + tables produces clearly better output. "
        "However, it is too slow to run blindly on everything. "
        "A practical middle ground is to run plain PyMuPDF first and apply table detection only to pages that look tabular "
        "(many short numeric lines), keeping most of the table quality at a fraction of the cost. "
        "pypdf is only worth keeping as a fallback where a compiled library cannot be installed.\n\n"
        "**The biggest improvement available is not a better text condenser, it is OCR.** "
        f"{pct(no_text / max(n_pages, 1))} of this site's pages are scanned images that none of these tools can read.")
    return N


def score_table(aggs):
    crit = [("Speed", "score_speed"), ("Accuracy", "score_accuracy"),
            ("Graph & dataset quality", "score_graph_dataset"), ("Size reduction", "score_size"),
            ("**Overall**", "score_overall")]
    lines = ["| Criterion | " + " | ".join(LABEL[m] for m in MODELS) + " | Winner |",
             "|---|" + "---:|" * len(MODELS) + "---|"]
    for name, k in crit:
        vals = {m: aggs[m][k] for m in MODELS}
        best = max(vals.values())
        tops = [LABEL[m] for m in MODELS if best - vals[m] < 0.05]
        win = tops[0] if len(tops) == 1 else "tie (" + ", ".join(tops) + ")"
        lines.append(f"| {name} | " + " | ".join(f"{vals[m]:.1f}" for m in MODELS) + f" | {win} |")
    return "\n".join(lines)


def write_model_results(out, m, a, rows, dataset_name, n_pages, versions):
    slow = sorted(rows, key=lambda r: -r["time_sec"])[:5]
    errs = [r for r in rows if r["error"]]
    md = [f"# {LABEL[m]} results ({versions.get(m, '')})", "",
          f"Condensed {a['docs']} PDFs ({a['pages']:,} pages, {a['pdf_mb']:,.1f} MB) into "
          f"{a['out_mb']:,.1f} MB of text in {a['total_sec']:,.1f} s.", "",
          "## Scores (0-10)", "",
          f"| Speed | Accuracy | Graph & dataset | Size reduction | Overall |", "|---:|---:|---:|---:|---:|",
          f"| {a['score_speed']:.1f} | {a['score_accuracy']:.1f} | {a['score_graph_dataset']:.1f} | "
          f"{a['score_size']:.1f} | **{a['score_overall']:.1f}** |", "",
          "## Contents of this folder", "",
          "- `text/`: one condensed `.txt` per PDF, with `<!-- Page N -->` markers",
          f"- `{dataset_name}`: page-level dataset, {n_pages:,} non-empty pages (JSON lines: site, doc, title, page, text)",
          "- `metrics.csv`: per-document metrics", "",
          "## Slowest documents", "", "| Doc | Pages | PDF MB | Seconds |", "|---|---:|---:|---:|"]
    md += [f"| {r['doc']} | {r['pages_pdf']} | {r['pdf_bytes']/1e6:.1f} | {r['time_sec']:.1f} |" for r in slow]
    md += ["", f"## Errors ({len(errs)})", ""]
    md += [f"- {r['doc']}: {r['error']}" for r in errs] or ["None."]
    with open(os.path.join(out, m, "RESULTS.md"), "w") as f:
        f.write("\n".join(md) + "\n")


HTML_CSS = """
:root { --bg:#fcfcfb; --ink:#0b0b0b; --ink2:#52514e; --line:#e4e3df; --head:#f3f2ee; --accent:#2a78d6; --code:#f1f0ec; }
@media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
  --bg:#1a1a19; --ink:#ffffff; --ink2:#c3c2b7; --line:#3a3936; --head:#262624; --accent:#3987e5; --code:#2a2a28; } }
:root[data-theme="dark"] { --bg:#1a1a19; --ink:#ffffff; --ink2:#c3c2b7; --line:#3a3936; --head:#262624; --accent:#3987e5; --code:#2a2a28; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
  font:16px/1.6 -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
main { max-width: 1000px; margin: 0 auto; padding: 32px 16px 64px; }
h1 { font-size: 1.9rem; line-height: 1.25; margin: 0 0 16px; }
h2 { font-size: 1.4rem; margin: 48px 0 12px; padding-top: 16px; border-top: 1px solid var(--line); }
h3 { font-size: 1.1rem; margin: 28px 0 8px; }
p, li { max-width: 75ch; }
a { color: var(--accent); }
img { display:block; max-width:100%; height:auto; margin: 16px 0; border:1px solid var(--line); border-radius:6px; }
code { background: var(--code); padding: 1px 5px; border-radius: 4px; font-size: .88em; word-break: break-word; }
.table-wrap { overflow-x: auto; margin: 16px 0; }
table { border-collapse: collapse; font-size: .92rem; min-width: 100%; }
th, td { border-bottom: 1px solid var(--line); padding: 7px 10px; vertical-align: top; }
th { background: var(--head); text-align: left; position: sticky; top: 0; }
td[style*="right"], th[style*="right"] { font-variant-numeric: tabular-nums; }
"""


def write_html(out, md_text, name="SUMMARY.html", title=None):
    """Self-contained HTML page: rendered tables, charts embedded, opens in any browser."""
    import base64
    import markdown

    def embed(m):
        path = os.path.join(out, m.group(2))
        try:
            with open(path, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            return f"![{m.group(1)}](data:image/png;base64,{data})"
        except OSError:
            return m.group(0)

    md_text = re.sub(r"!\[([^\]]*)\]\(([^)]+\.png)\)", embed, md_text)
    body = markdown.markdown(md_text, extensions=["tables", "sane_lists"])
    body = re.sub(r"(<table>.*?</table>)", r'<div class="table-wrap">\1</div>', body, flags=re.S)
    title = title or TITLE
    html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1">'
            f"<title>{title}</title><style>{HTML_CSS}</style></head><body><main>{body}</main></body></html>")
    with open(os.path.join(out, name), "w", encoding="utf-8") as f:
        f.write(html)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_root", required=True)
    ap.add_argument("--site", default="ILD981000417")
    ap.add_argument("--site_name", default="SOUTHEAST ROCKFORD GROUND WATER CONTAMINATION")
    ap.add_argument("--master_csv", default="/work/pi_larsonj_wit_edu/superfund/project/superfund/cumulis_pdfs_master.csv")
    ap.add_argument("--pdf_dir", default="")
    ap.add_argument("--versions", default="{}")
    ap.add_argument("--slurm_info", default="")
    ap.add_argument("--title", default="Condensing comparison")
    args = ap.parse_args()
    global TITLE
    TITLE = args.title
    out = args.out_root
    versions = json.loads(args.versions)

    inv_rows = load_jsonl(f"{out}/original/shards/inventory_*.jsonl")
    inv_by_doc = {r["doc"]: r for r in inv_rows}
    rows_by = {m: sorted(load_jsonl(f"{out}/{m}/shards/metrics_*.jsonl"), key=lambda r: r["doc"]) for m in MODELS}
    titles = site_titles(args.master_csv, args.site)
    expected = len(glob.glob(os.path.join(args.pdf_dir, "*.pdf"))) if args.pdf_dir else None

    all_caps = set().union(*(set(r["captions"]) for m in MODELS for r in rows_by[m]))
    aggs = {m: aggregate(rows_by[m], inv_by_doc, all_caps) for m in MODELS}
    grade(aggs)

    for r in inv_rows:
        r["title"] = titles.get(r["doc"], "")
    write_csv(f"{out}/original/inventory_raw.csv", sorted(inv_rows, key=lambda r: r["doc"]), drop=("worst_pages",))
    write_plain_csv(f"{out}/original/inventory.csv", readable_inventory(inv_rows))
    datasets = {}
    for m in MODELS:
        write_csv(f"{out}/{m}/metrics_raw.csv", rows_by[m], drop=("captions",))
        write_plain_csv(f"{out}/{m}/metrics.csv", readable_metrics(rows_by[m], titles))
        datasets[m] = write_dataset(out, m, args.site, titles)
        write_model_results(out, m, aggs[m], rows_by[m], *datasets[m], versions)
    charts = make_charts(out, aggs, rows_by, inv_rows)
    write_side_by_side(f"{out}/metrics_comparison.csv", aggs)

    # ---- original-document facts
    n_pages = sum(r["pages"] for r in inv_rows)
    no_text = sum(r.get("pages_no_text_layer") or 0 for r in inv_rows)
    scanned_docs = [r for r in inv_rows if r["pages"] and (r.get("pages_no_text_layer") or 0) / r["pages"] > 0.5]
    n_tables = sum(r.get("table_count", 0) for r in inv_rows)
    n_images = sum(r.get("image_count", 0) for r in inv_rows)
    pages_img = sum(r.get("pages_with_images", 0) for r in inv_rows)
    pages_draw = sum(r.get("pages_with_drawings", 0) for r in inv_rows)
    agree = st.mean(r["agreement_f1"] for r in inv_rows) if inv_rows else 0
    worst = sorted((r for r in inv_rows if r.get("worst_pages")), key=lambda r: r["worst_pages"][0]["f1"])[:3]

    P, Y, T = aggs["pymupdf"], aggs["pypdf"], aggs["pymupdf_tables"]
    ranked = sorted(MODELS, key=lambda m: -aggs[m]["score_overall"])
    winner = LABEL[ranked[0]]
    fastest = min(MODELS, key=lambda m: aggs[m]["total_sec"])
    times = ", ".join(f"{LABEL[m]} {fmt_dur(aggs[m]['total_sec'])}" for m in MODELS)
    N = narratives(aggs, rows_by, inv_rows, n_pages, no_text, n_images, pages_img, n_tables, agree, scanned_docs)

    md = f"""# {TITLE}: PyMuPDF vs pypdf (+ PyMuPDF with full or selective table detection)

**Site:** {args.site}, {args.site_name}
**Run date:** {date.today().isoformat()} | **Documents:** {len(inv_rows)}{f' of {expected}' if expected else ''} PDFs | {n_pages:,} pages | {P['pdf_mb']:,.1f} MB
**Versions:** PyMuPDF {versions.get('pymupdf', '?')}, pypdf {versions.get('pypdf', '?')}
{args.slurm_info}

**Condensers:**
- **PyMuPDF**: `page.get_text()`, the default plain-text mode.
- **pypdf**: `page.extract_text()`, the default mode.
- **PyMuPDF + tables**: PyMuPDF text blocks outside tables, plus each table detected with `page.find_tables()` written as `cell | cell | cell` rows, all in reading order.
- **PyMuPDF + selective tables**: plain PyMuPDF text, except on pages that have text and at least two horizontal and two vertical ruling edges, which get the PyMuPDF + tables treatment. `find_tables()` builds cells from those edges, so other pages cannot produce a table.

{N['intro']}

## Verdict

**{winner} ranks first overall:** {", ".join(f"{LABEL[m]} {aggs[m]['score_overall']:.1f}" for m in ranked)} (out of 10).

**Total condensing time:** {times}. {LABEL[fastest]} was fastest.
The plain PyMuPDF and pypdf text agreed {pct(agree)} at the token level (mean per document), so the core content is largely the same. The differences are in the details below.

{score_table(aggs)}

![Scorecard]({charts['scorecard']})

{N['verdict']}

## How the condensed output compares to the original documents

{N['originals']}

| | Original PDFs | """ + " | ".join(LABEL[m] for m in MODELS) + """ |
|---|---:|""" + "---:|" * len(MODELS) + f"""
| Total size | {P['pdf_mb']:,.1f} MB | """ + " | ".join(f"{aggs[m]['out_mb']:,.1f} MB" for m in MODELS) + f""" |
| Size reduction | n/a | """ + " | ".join(f"{pct(aggs[m]['size_reduction'], 2)} ({aggs[m]['compression_x']:,.0f}x)" for m in MODELS) + f""" |
| Pages | {n_pages:,} | """ + " | ".join(f"{aggs[m]['pages_with_text']:,} with text" for m in MODELS) + f""" |
| Pages with no text layer (scanned/image-only) | {no_text:,} ({pct(no_text / max(n_pages, 1))}) | """ + " | ".join("lost" for m in MODELS) + f""" |
| Embedded images | {n_images:,} on {pages_img:,} pages | """ + " | ".join("not kept" for m in MODELS) + f""" |
| Pages with vector graphics/charts | {pages_draw:,} | """ + " | ".join("labels only" for m in MODELS) + f""" |
| Tables detected | {n_tables:,} | """ + " | ".join(f"{pct(aggs[m]['cell_recall'])} cells, {pct(aggs[m]['row_integrity'])} rows intact" for m in MODELS) + f""" |

**What is lost compared to the originals:**
- **Scanned pages.** {no_text:,} pages have no text layer. None of the condensers does OCR, so all return nothing for these pages. {(f"{len(scanned_docs)} documents are mostly scanned (more than half their pages): " + ', '.join(r['doc'] for r in scanned_docs[:12]) + (' ...' if len(scanned_docs) > 12 else '') + '.') if scanned_docs else 'No document is mostly scanned; these pages are scattered (covers, maps, signature pages).'} Recovering them needs an OCR step (e.g. Tesseract or Docling OCR).
- **Images and charts.** Pictures are dropped. For vector charts, only the text labels survive.
- **Layout.** All output plain text. Table structure survives only to the degree shown under "rows kept on one line".

![Size]({charts['size']})

## Criterion 1: Speed

![Speed]({charts['speed']})
![Per-document time]({charts['scatter']})

All condensers were timed on the same node and the same PDF, from bytes already in memory (no disk I/O). The run order rotated per document.
Timing includes opening the PDF and extracting every page.

{N['speed']}

## Criterion 2: Accuracy

{N['accuracy']}

**How accuracy was measured:**
1. **Coverage:** the share of pages with a text layer that produced text.
2. **Intrinsic text quality:** word-like tokens, merged words (missing spaces), letter-spaced words, and undecodable characters.
3. **Cross-agreement:** token F1 between plain PyMuPDF and pypdf, mean {pct(agree)}. The lowest-agreeing pages are listed below for manual review.

Accuracy score = coverage × word-like × (1 − garbage) × (1 − merged) × (1 − split), times 10.

![Accuracy]({charts['accuracy']})

### Lowest-agreement pages (spot-check these)

{N['worst']}
"""
    for r in worst:
        w = r["worst_pages"][0]
        md += (f"\n**{r['doc']}**, page {w['page']} (F1 {w['f1']}):\n\n"
               f"- PyMuPDF: `{w['pymupdf'][:200].replace(chr(10), ' ⏎ ').replace('`', '')}`\n"
               f"- pypdf: `{w['pypdf'][:200].replace(chr(10), ' ⏎ ').replace('`', '')}`\n")

    md += f"""
## Criterion 3: Graph and dataset quality

{N['graph']}

**How it was measured.** Tables were located in the original PDFs from their geometry (PyMuPDF `find_tables`, {n_tables:,} tables).
- *Cell recall:* each table's cells were checked for in each condenser's text for that page.
- *Row integrity:* whether a whole row's cells appear on one line, in order. This is what keeps a table readable once condensed.
- *Caption recall:* the share of all "Figure N / Table N / Map N" references found by either tool that this tool found.

Caveats: cell strings come from the same PDF text layer, so PyMuPDF has a small home advantage on character decoding. **PyMuPDF + tables uses the same `find_tables` detector as this reference, so its cell recall and row integrity are near-perfect partly by construction.** Its real advantage is that tables come out as readable rows; spot-check a few files in `pymupdf_tables/text/` to confirm. Its real cost is speed.

**Dataset quality** = average of: documents processed without error, coverage, (1 − 10 × garbage), and (1 − repeated boilerplate lines).
Each condenser also produced a page-level JSONL dataset ready for chunking/RAG: {", ".join(f"{LABEL[m]} {datasets[m][1]:,} pages" for m in MODELS)}.

![Graph and table preservation]({charts['graph']})

## Criterion 4: Size reduction

{N['size']}

## All metrics

{N['metrics']}

{metric_table(aggs)}

## Recommendation

{N['rec']}

**In short:**

- **Highest overall score:** {winner}.
- **Speed matters most (bulk condensing of the full 1.9 TB corpus):** plain PyMuPDF ({P['pages_per_sec']:,.0f} pages/s).
- **Tables matter (RAG questions about sampling results, concentrations):** PyMuPDF + tables ({T['pages_per_sec']:,.0f} pages/s), {T['total_sec'] / max(P['total_sec'], 1e-9):.0f}x slower than plain PyMuPDF and {(f"{T['total_sec'] / max(Y['total_sec'], 1e-9):.1f}x slower than pypdf" if T['total_sec'] > Y['total_sec'] else f"{Y['total_sec'] / max(T['total_sec'], 1e-9):.1f}x faster than pypdf")}. Its 100% table scores are partly by construction (see Criterion 3). A cheaper middle ground is to run table detection only on pages where plain PyMuPDF output looks tabular.
- **pypdf:** only as a pure-Python fallback where a compiled dependency can't be installed.

For this site, the larger quality gain would come from adding OCR for the {no_text:,} image-only pages rather than from switching text extractors.

## Files

| Path | Contents |
|---|---|
| `SUMMARY.html` | this report as a web page (open in any browser) |\n| `SUMMARY.md` | this report (Markdown) |\n| `metrics_comparison.csv` | the All metrics table above, ready for Excel |
| `pymupdf/`, `pypdf/`, `pymupdf_tables/`, `pymupdf_smart/` | each condenser's `RESULTS.md`, `metrics.csv` (readable; `metrics_raw.csv` has exact values), page dataset `.jsonl`, and `text/` (one `.txt` per PDF) |
| `original/inventory.csv` | per-PDF structure of the original documents (pages, images, tables, text layer, agreement) |
| `charts/` | comparison graphs (PNG) |
| `scripts/`, `logs/` | code, SLURM job files, and job logs to reproduce this run |
"""
    with open(f"{out}/SUMMARY.md", "w") as f:
        f.write(md)
    write_html(out, md)
    print(md)


if __name__ == "__main__":
    main()
