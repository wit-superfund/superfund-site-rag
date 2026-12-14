"""
Build the v2 summary web page from the run's result files.

  <dest>/index.html     the page, with every number and text inlined as JSON (opens from disk or as an artifact)
  <dest>/pages/*.jpg    each page of the sample document, rendered for the side-by-side viewer
  <dest>/original.pdf   the sample document itself

Nothing on the page is typed in by hand: figures come from multisite/, ocr/ and the sample's condensed texts.
"""
import argparse
import csv
import glob
import json
import os
import re
import shutil
import statistics as st
import sys

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from clean_dataset import read_doc  # noqa: E402

CONDENSERS = ["pymupdf", "pypdf", "pymupdf_tables", "pymupdf_smart"]
LABEL = {"pymupdf": "PyMuPDF", "pypdf": "pypdf", "pymupdf_tables": "PyMuPDF + tables",
         "pymupdf_smart": "PyMuPDF + selective tables"}
ENGINES = ["tesseract", "doctr", "docling"]
ERROR_PAGE = "file you are trying to access is unavailable"
CORPUS_MB = 1.9e6


def jsonl(pattern):
    return [json.loads(l) for p in sorted(glob.glob(pattern)) for l in open(p) if l.strip()]


def sample_doc(out_root, pdf_dir, doc, dest):
    site = os.path.join(out_root, "multisite", "ILD981000417")
    texts = {m: read_doc(os.path.join(site, m, "text", doc + ".txt"))[1] for m in CONDENSERS}
    inv = json.load(open(os.path.join(site, "parts", "inventory", doc, "00000.json")))["pages"]
    gated = set(json.load(open(os.path.join(site, "parts", "pymupdf_smart", doc, "00000.json"))).get("gated", []))
    ocr = {e: {} for e in ENGINES}
    manifest = json.load(open(os.path.join(out_root, "ocr", "manifest.json")))
    for e in ENGINES:
        res = {r["id"]: r for r in jsonl(os.path.join(out_root, "ocr", e, "results.jsonl"))}
        for m in manifest:
            if m["doc"] == doc and m["kind"] == "scan" and m["id"] in res:
                for src, t in zip(m["src_pages"], res[m["id"]]["pages"]):
                    ocr[e][src] = t
    os.makedirs(os.path.join(dest, "pages"), exist_ok=True)
    pdf = os.path.join(pdf_dir, doc + ".pdf")
    shutil.copyfile(pdf, os.path.join(dest, "original.pdf"))
    pages = []
    with pymupdf.open(pdf) as d:
        for i, page in enumerate(d):
            img = f"pages/p{i + 1:02d}.jpg"
            pix = page.get_pixmap(dpi=90 if page.rect.width < 700 else 60)
            with open(os.path.join(dest, img), "wb") as f:
                f.write(pix.tobytes("jpeg", jpg_quality=72))
            t = {m: texts[m][i] if i < len(texts[m]) else "" for m in CONDENSERS}
            t.update({e: ocr[e][i + 1] for e in ENGINES if i + 1 in ocr[e]})
            pages.append({"n": i + 1, "img": img, "w": pix.width, "h": pix.height,
                          "scanned": len(texts["pymupdf"][i].strip()) < 20, "tables": len(inv[i]["tables"] or []),
                          "gated": i in gated, "text": t})
    return pages


def parse_scores(md_path):
    """Overall and per-criterion scores from a site's SUMMARY.md score table."""
    rows, out = open(md_path).read().split("\n"), {}
    start = next(i for i, l in enumerate(rows) if l.startswith("| Criterion |"))
    head = [c.strip() for c in rows[start].strip("|").split("|")]
    for l in rows[start + 2:]:
        if not l.startswith("|"):
            break
        cells = [c.strip().strip("*") for c in l.strip("|").split("|")]
        out[cells[0]] = {h: c for h, c in zip(head[1:], cells[1:])}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_root", required=True)
    ap.add_argument("--pdf_dir", required=True)
    ap.add_argument("--doc", default="05980250")
    ap.add_argument("--template", required=True)
    ap.add_argument("--dest", required=True)
    args = ap.parse_args()
    multi = os.path.join(args.out_root, "multisite")

    sites = list(csv.DictReader(open(os.path.join(multi, "sites.csv"))))
    metrics = list(csv.DictReader(open(os.path.join(multi, "multisite_metrics.csv"))))
    for s in sites:
        d = os.path.join(multi, s["site"])
        s["scores"] = parse_scores(os.path.join(d, "SUMMARY.md"))
        s["clean"] = json.load(open(os.path.join(d, "pymupdf", "clean", "clean_summary.json")))
        s["clean"].pop("dropped", None)
        inv = jsonl(os.path.join(d, "original", "shards", "inventory_*.jsonl"))
        s["pages"] = sum(r["pages"] for r in inv)
        s["no_text"] = sum(r.get("pages_no_text_layer") or 0 for r in inv)
        s["scanned_docs"] = sum(1 for r in inv if r["pages"] and (r.get("pages_no_text_layer") or 0) / r["pages"] > 0.5)
        s["error_pages"] = sum(1 for f in glob.glob(os.path.join(d, "pymupdf", "text", "*.txt"))
                               if ERROR_PAGE in open(f, encoding="utf-8", errors="replace").read())
        s["models"] = {LABEL_KEY: {} for LABEL_KEY in CONDENSERS}
        for r in metrics:
            if r["site"] == s["site"]:
                key = next(k for k, v in LABEL.items() if v == r["condenser"])
                s["models"][key] = {k: r[k] for k in ("sec_per_page", "sec_per_mb", "corpus_cpu_hours", "cpu_sec",
                                                      "cell_recall", "row_integrity", "pages_gated",
                                                      "table_pages_total", "table_pages_gated", "pdf_mb")}
    pooled = {}
    for m in CONDENSERS:
        rows = [r for r in metrics if r["condenser"] == LABEL[m]]
        pooled[m] = {"corpus_cpu_hours": sum(float(r["cpu_sec"]) for r in rows) / sum(float(r["pdf_mb"]) for r in rows)
                     * CORPUS_MB / 3600,
                     "min": min(float(r["corpus_cpu_hours"]) for r in rows),
                     "max": max(float(r["corpus_cpu_hours"]) for r in rows),
                     "median_ms_per_page": 1000 * st.median(float(r["sec_per_page"]) for r in rows)}

    il = os.path.join(multi, "ILD981000417")
    il_metrics = list(csv.DictReader(open(os.path.join(il, "metrics_comparison.csv"))))

    ocr = json.load(open(os.path.join(args.out_root, "ocr", "ocr_summary.json")))
    ocr_md = open(os.path.join(args.out_root, "ocr", "OCR_RESULTS.md")).read()
    ocr["agreement"] = [{"pair": m.group(1), "value": float(m.group(2))}
                        for m in re.finditer(r"^- (.+?): ([0-9.]+)%$", ocr_md, re.M)]
    ocr["nobody"] = int(re.search(r"\*\*Pages no engine could read:\*\* ([0-9,]+)", ocr_md).group(1).replace(",", ""))
    by_doc = []
    for l in ocr_md.split("## Pages recovered by document")[1].split("##")[0].splitlines():
        if re.match(r"^\| \d", l):
            c = [x.strip() for x in l.strip("|").split("|")]
            by_doc.append({"doc": c[0], "pages": int(c[1]), "tesseract": int(c[2]), "docling": int(c[3]),
                           "doctr": int(c[4])})
    ocr["by_doc"] = by_doc

    inv_rows = {r["Document"]: r for r in csv.DictReader(open(os.path.join(il, "original", "inventory.csv")))}
    data = {
        "doc": {"id": args.doc, "title": inv_rows[args.doc]["Title"], "pdf_mb": float(inv_rows[args.doc]["PDF size (MB)"]),
                "pages": sample_doc(args.out_root, args.pdf_dir, args.doc, args.dest)},
        "sites": sites, "pooled": pooled, "il_metrics": il_metrics, "ocr": ocr,
        "totals": {"pdfs": sum(len(jsonl(os.path.join(multi, s["site"], "original", "shards", "inventory_*.jsonl")))
                               for s in sites),
                   "pages": sum(s["pages"] for s in sites), "no_text": sum(s["no_text"] for s in sites),
                   "pdf_mb": sum(float(s["models"]["pymupdf"]["pdf_mb"]) for s in sites),
                   "text_mb": sum(r["out_bytes"] for r in jsonl(os.path.join(multi, "*", "pymupdf", "shards",
                                                                             "metrics_*.jsonl"))) / 1e6,
                   "error_pages": sum(s["error_pages"] for s in sites)},
    }
    blob = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    html = open(args.template, encoding="utf-8").read()
    assert "/*__DATA__*/null" in html
    with open(os.path.join(args.dest, "index.html"), "w", encoding="utf-8") as f:
        f.write(html.replace("/*__DATA__*/null", blob))
    size = sum(os.path.getsize(p) for p in glob.glob(os.path.join(args.dest, "**"), recursive=True) if os.path.isfile(p))
    print(f"wrote {args.dest}: index.html {os.path.getsize(os.path.join(args.dest, 'index.html')) / 1e6:.2f} MB, "
          f"{len(data['doc']['pages'])} page images, total {size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
