"""
Cross-site report: do the one-site results hold across states and eras?

Reads every site under --multi_root (as written by parallel_condense.py merge + build_report.py +
clean_dataset.py) and writes:
  MULTISITE.md / MULTISITE.html     the report
  multisite_metrics.csv             one row per site x condenser
  charts/*.png
"""
import argparse
import csv
import glob
import json
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from build_report import COLOR, LABEL, MODELS, SURFACE, load_jsonl, write_html  # also applies the chart style

CORPUS_MB = 1.9e6  # ~1.9 TB, as in the one-site report


def pct(x, d=1):
    return f"{100 * x:.{d}f}%"


def site_stats(root, s):
    d = os.path.join(root, s["site"])
    inv = load_jsonl(f"{d}/original/shards/inventory_*.jsonl")
    if not inv:
        return None
    out = {"inv": inv, "models": {}}
    for m in MODELS:
        rows = load_jsonl(f"{d}/{m}/shards/metrics_*.jsonl")
        sec = sum(r["time_sec"] for r in rows)
        mb = sum(r["pdf_bytes"] for r in rows) / 1e6
        pages = sum(r["pages_pdf"] for r in rows)
        cells = sum(r["table_cells_total"] for r in rows)
        trows = sum(r["table_rows_total"] for r in rows)
        out["models"][m] = {
            "docs": len(rows), "errors": sum(bool(r["error"]) for r in rows), "sec": sec, "mb": mb, "pages": pages,
            "sec_per_page": sec / max(pages, 1), "sec_per_mb": sec / max(mb, 1e-9),
            "corpus_cpu_h": sec / max(mb, 1e-9) * CORPUS_MB / 3600,
            "cell_recall": sum(r["table_cells_found"] for r in rows) / cells if cells else None,
            "row_integrity": sum(r["table_rows_intact"] for r in rows) / trows if trows else None,
            "pages_gated": sum(r.get("pages_gated", 0) for r in rows),
            "table_pages_total": sum(r.get("table_pages_total", 0) for r in rows),
            "table_pages_gated": sum(r.get("table_pages_gated", 0) for r in rows),
        }
    out["pages"] = sum(r["pages"] for r in inv)
    out["mb"] = sum(r["pdf_bytes"] for r in inv) / 1e6
    out["no_text"] = sum(r.get("pages_no_text_layer") or 0 for r in inv)
    out["scanned_docs"] = sum(1 for r in inv if r["pages"] and (r.get("pages_no_text_layer") or 0) / r["pages"] > 0.5)
    out["tables"] = sum(r.get("table_count", 0) for r in inv)
    cs = os.path.join(d, "pymupdf", "clean", "clean_summary.json")
    out["clean"] = json.load(open(cs)) if os.path.exists(cs) else None
    return out


def chart_estimates(path, sites, stats, pooled):
    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = [s["site"] + ("*" if s["role"] == "baseline" else "") for s in sites]
    n = len(MODELS)
    w = 0.8 / n
    for i, m in enumerate(MODELS):
        xs = [j + (i - (n - 1) / 2) * w for j in range(len(sites))]
        ax.bar(xs, [stats[s["site"]]["models"][m]["corpus_cpu_h"] for s in sites], w * 0.92,
               color=COLOR[m], label=LABEL[m], edgecolor=SURFACE)
        ax.axhline(pooled[m], color=COLOR[m], linewidth=1, linestyle="--")
    ax.set_yscale("log")
    ax.set_xticks(range(len(sites)), labels, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("CPU-hours for the 1.9 TB corpus (log)")
    ax.set_title("Corpus time estimate from each site (dashed: all sites pooled)")
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper left", ncol=2, fontsize=8)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def chart_scanned(path, sites, stats):
    fig, ax = plt.subplots(figsize=(8, 3.5))
    labels = [s["site"] for s in sites]
    vals = [100 * stats[s["site"]]["no_text"] / max(stats[s["site"]]["pages"], 1) for s in sites]
    bars = ax.bar(labels, vals, 0.6, color="#8a8984", edgecolor=SURFACE)
    for b, v in zip(bars, vals):
        ax.annotate(f"{v:.1f}%", (b.get_x() + b.get_width() / 2, v), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=8)
    ax.set_xticks(range(len(labels)), labels, rotation=30, ha="right", fontsize=8)
    ax.set_title("Pages with no text layer (need OCR)")
    ax.grid(axis="x", visible=False)
    ax.margins(y=0.2)
    fig.tight_layout(); fig.savefig(path, dpi=150); plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--multi_root", required=True)
    ap.add_argument("--ocr_summary", default="", help="ocr/ocr_summary.json, for the OCR cost projection")
    ap.add_argument("--slurm_info", default="")
    args = ap.parse_args()
    root = args.multi_root

    with open(os.path.join(root, "sites.csv"), newline="") as f:
        sites = list(csv.DictReader(f))
    stats = {s["site"]: site_stats(root, s) for s in sites}
    missing = [s["site"] for s in sites if stats[s["site"]] is None]
    sites = [s for s in sites if stats[s["site"]] is not None]
    base = next((s for s in sites if s["role"] == "baseline"), sites[0])
    B = stats[base["site"]]

    pooled = {m: sum(stats[s["site"]]["models"][m]["sec"] for s in sites)
              / sum(stats[s["site"]]["models"][m]["mb"] for s in sites) * CORPUS_MB / 3600 for m in MODELS}
    tot_pages = sum(stats[s["site"]]["pages"] for s in sites)
    tot_mb = sum(stats[s["site"]]["mb"] for s in sites)
    tot_no_text = sum(stats[s["site"]]["no_text"] for s in sites)

    os.makedirs(os.path.join(root, "charts"), exist_ok=True)
    chart_estimates(os.path.join(root, "charts", "m1_corpus_estimate.png"), sites, stats, pooled)
    chart_scanned(os.path.join(root, "charts", "m2_scanned.png"), sites, stats)

    with open(os.path.join(root, "multisite_metrics.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["site", "state", "region", "era", "role", "condenser", "docs", "errors", "pages", "pdf_mb",
                    "cpu_sec", "sec_per_page", "sec_per_mb", "corpus_cpu_hours", "cell_recall", "row_integrity",
                    "pages_gated", "table_pages_total", "table_pages_gated"])
        for s in sites:
            for m in MODELS:
                a = stats[s["site"]]["models"][m]
                w.writerow([s["site"], s["state"], s["region"], s["era"], s["role"], LABEL[m], a["docs"], a["errors"],
                            a["pages"], round(a["mb"], 1), round(a["sec"], 1), round(a["sec_per_page"], 5),
                            round(a["sec_per_mb"], 4), round(a["corpus_cpu_h"], 1),
                            "" if a["cell_recall"] is None else round(a["cell_recall"], 4),
                            "" if a["row_integrity"] is None else round(a["row_integrity"], 4),
                            a["pages_gated"], a["table_pages_total"], a["table_pages_gated"]])

    # ---------------- sites
    md = [f"# Multi-site condensing check", "",
          f"**Sites:** {len(sites)} ({len(sites) - 1} new + baseline {base['site']}) | {tot_pages:,} pages | "
          f"{tot_mb:,.0f} MB", args.slurm_info, ""]
    if missing:
        md += [f"**Not finished / no output:** {', '.join(missing)}", ""]
    md += ["| Site | State | EPA region | Listed | Era | PDFs | Pages | MB | No text layer | Mostly-scanned docs | Name |",
           "|---|---|---:|---|---|---:|---:|---:|---:|---:|---|"]
    for s in sites:
        S = stats[s["site"]]
        md.append(f"| {s['site']}{' (baseline)' if s['role'] == 'baseline' else ''} | {s['state']} | {s['region']} | "
                  f"{s['listing_date']} | {s['era']} | {len(S['inv'])} | {S['pages']:,} | {S['mb']:,.0f} | "
                  f"{pct(S['no_text'] / max(S['pages'], 1))} | {S['scanned_docs']} | {s['name'][:45]} |")

    # ---------------- time estimates
    md += ["", "## 1. Do the corpus-wide time estimates hold?", "",
           "Each site's CPU seconds per MB of PDF, scaled to the ~1.9 TB corpus (the same method as the one-site report). "
           "Single-process CPU time, so divide by the number of cores for wall-clock time.", "",
           "| Condenser | Baseline site only | All sites pooled | Lowest site | Highest site | Spread (high / low) |",
           "|---|---:|---:|---:|---:|---:|"]
    for m in MODELS:
        v = [stats[s["site"]]["models"][m]["corpus_cpu_h"] for s in sites]
        md.append(f"| {LABEL[m]} | {B['models'][m]['corpus_cpu_h']:,.0f} h | **{pooled[m]:,.0f} h** | {min(v):,.0f} h | "
                  f"{max(v):,.0f} h | {max(v) / max(min(v), 1e-9):.1f}x |")
    md += ["", "Per-site seconds per page:", "",
           "| Site | " + " | ".join(LABEL[m] for m in MODELS) + " |", "|---|" + "---:|" * len(MODELS)]
    for s in sites:
        md.append(f"| {s['site']} | " + " | ".join(f"{1000 * stats[s['site']]['models'][m]['sec_per_page']:.1f} ms"
                                                   for m in MODELS) + " |")
    ratio = {m: pooled[m] / max(B["models"][m]["corpus_cpu_h"], 1e-9) for m in MODELS}
    md += ["", "![Corpus estimate per site](charts/m1_corpus_estimate.png)", "",
           "**Reading it:** the pooled estimate is " + ", ".join(f"{ratio[m]:.2f}x the baseline-only figure for {LABEL[m]}"
                                                                  for m in MODELS)
           + ". A spread of several times between sites means a corpus estimate from any single site is rough; "
             "the pooled figure is the better planning number."]

    # ---------------- selective tables
    md += ["", "## 2. Selective table detection", "",
           "PyMuPDF + selective tables runs `find_tables()` only on pages with text and at least two horizontal and two "
           "vertical ruling edges. *Gate recall* is the share of pages where the reference scan found a table that "
           "the gate sent to table detection; *pages gated* is how many pages paid the full table cost.", "",
           "| Site | Time vs plain PyMuPDF | Time vs PyMuPDF + tables | Pages gated | Gate recall | "
           "Row integrity: plain / selective / full |", "|---|---:|---:|---:|---:|---|"]
    agg = {k: 0 for k in ("p_sec", "t_sec", "s_sec", "gated", "pages", "tp", "tpg")}
    for s in sites:
        M = stats[s["site"]]["models"]
        P, T, X = M["pymupdf"], M["pymupdf_tables"], M["pymupdf_smart"]
        agg["p_sec"] += P["sec"]; agg["t_sec"] += T["sec"]; agg["s_sec"] += X["sec"]
        agg["gated"] += X["pages_gated"]; agg["pages"] += X["pages"]
        agg["tp"] += X["table_pages_total"]; agg["tpg"] += X["table_pages_gated"]
        ri = " / ".join("n/a" if a["row_integrity"] is None else pct(a["row_integrity"]) for a in (P, X, T))
        md.append(f"| {s['site']} | {X['sec'] / max(P['sec'], 1e-9):.1f}x | {X['sec'] / max(T['sec'], 1e-9):.2f}x | "
                  f"{pct(X['pages_gated'] / max(X['pages'], 1))} | "
                  f"{pct(X['table_pages_gated'] / X['table_pages_total']) if X['table_pages_total'] else 'n/a'} | {ri} |")
    md += [f"| **All sites** | **{agg['s_sec'] / max(agg['p_sec'], 1e-9):.1f}x** | **{agg['s_sec'] / max(agg['t_sec'], 1e-9):.2f}x** | "
           f"**{pct(agg['gated'] / max(agg['pages'], 1))}** | "
           f"**{pct(agg['tpg'] / agg['tp']) if agg['tp'] else 'n/a'}** | |", "",
           "Caveat: the reference tables come from the same `find_tables()` detector, so on gated pages the selective "
           "version matches the full version by construction. What this measures is how many table pages the gate "
           "misses (gate recall) and how much time it saves."]

    # ---------------- scanned pages / OCR cost
    md += ["", "## 3. Scanned pages across sites", "",
           f"{tot_no_text:,} of {tot_pages:,} pages ({pct(tot_no_text / max(tot_pages, 1))}) have no text layer, "
           f"from {min(stats[s['site']]['no_text'] / max(stats[s['site']]['pages'], 1) for s in sites) * 100:.1f}% "
           f"to {max(stats[s['site']]['no_text'] / max(stats[s['site']]['pages'], 1) for s in sites) * 100:.1f}% by site.",
           "", "![Scanned pages](charts/m2_scanned.png)"]
    if args.ocr_summary and os.path.exists(args.ocr_summary):
        ocr = json.load(open(args.ocr_summary))
        corpus_pages = tot_pages / tot_mb * CORPUS_MB
        corpus_scanned = corpus_pages * tot_no_text / max(tot_pages, 1)
        md += ["", f"Scaled to the corpus by MB, that is roughly {corpus_pages / 1e6:,.1f} M pages, of which "
               f"~{corpus_scanned / 1e6:,.2f} M need OCR. At the rates measured in the OCR test:", "",
               "| OCR engine | Hardware in test | Seconds per page | Corpus estimate |", "|---|---|---:|---:|"]
        for e, r in ocr["engines"].items():
            unit = "GPU-hours" if r.get("gpu") else "CPU-core-hours"
            per = r["sec_per_page"] * (1 if r.get("gpu") else r.get("cpus", 1))
            md.append(f"| {r['label']} | {r['hardware']} | {r['sec_per_page']:.2f} s wall | "
                      f"{corpus_scanned * per / 3600:,.0f} {unit} |")

    # ---------------- cleaning
    md += ["", "## 4. Duplicates and boilerplate (PyMuPDF output)", "",
           "| Site | Duplicate pairs | Near-duplicate pairs (kept) | Docs dropped | Pages dropped | Header/footer lines removed | "
           "Repeated lines before → after |", "|---|---:|---:|---:|---:|---:|---|"]
    for s in sites:
        c = stats[s["site"]]["clean"]
        if not c:
            md.append(f"| {s['site']} | not run | | | | | |")
            continue
        md.append(f"| {s['site']} | {c['duplicate_pairs']} | {c['near_pairs']} | {c['docs_dropped']} of {c['docs']} | "
                  f"{pct(c['pages_dropped'] / max(c['pages'], 1))} | {pct(c['line_share_removed'])} | "
                  f"{pct(c['repeated_line_ratio_before'])} → {pct(c['repeated_line_ratio_after'])} |")
    bc = stats[base["site"]]["clean"]
    if bc and bc.get("expected_pairs_found"):
        found = bc["expected_pairs_found"]
        md += ["", f"**Known duplicate pairs on the baseline site:** {sum(found.values())} of {len(found)} found "
               f"({', '.join(f'{k} {chr(10003) if v else chr(10007)}' for k, v in found.items())})."]
    md += ["", "**Header/footer lines removed** is the boilerplate figure to use. \"Repeated lines\" is the 10-5-26 "
           "report's measure (any line appearing 3+ times in a document, as a share of the original lines). It also "
           "counts repeated table values and list entries (names, units, \"ND\"), which are real content, so the "
           "10-5-26 figure of about 40% overstated boilerplate. Cleaning only removes lines in the top/bottom 4 lines "
           "of a page, so most of what remains is that kind of content. Check `<site>/pymupdf/clean/boilerplate.csv` "
           "for what was removed and `duplicates.csv` for every pair found."]

    text = "\n".join(md) + "\n"
    with open(os.path.join(root, "MULTISITE.md"), "w") as f:
        f.write(text)
    write_html(root, text, "MULTISITE.html", "Multi-site Condensing")
    print(text)


if __name__ == "__main__":
    main()
