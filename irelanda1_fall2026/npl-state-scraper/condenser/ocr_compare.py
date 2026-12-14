"""
OCR comparison on pages with no text layer: Tesseract (via OCRmyPDF), Docling's default OCR
(RapidOCR in current docling; EasyOCR in older versions), and a GPU OCR model (docTR).

  prepare   copy each document's image-only pages into small PDFs (input/<doc>_scan_<k>.pdf), and build a
            reference set: native-text pages from the same documents, rasterized to image-only PDFs
            (input/<doc>_ref.pdf), with their original text kept as ground truth
  run       OCR every input with one engine -> <engine>/results.jsonl (resumable)
  report    pages recovered, accuracy, agreement and time -> OCR_RESULTS.md/.html, ocr_metrics.csv,
            ocr_summary.json, samples/

Every engine gets exactly the same input files. Accuracy is measured on the reference pages, whose
true text is known: character error rate (CER) and word F1 against the native text. Real scanned pages
have no ground truth, so for those the report gives pages recovered, text quality, cross-engine
agreement, and side-by-side samples with the page image for a manual check.
"""
import argparse
import csv
import json
import os
import random
import statistics
import subprocess
import sys
import time
from importlib import metadata

import pymupdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from condense_compare import TOKEN_RE, text_quality, token_f1  # noqa: E402

LABEL = {"tesseract": "Tesseract (OCRmyPDF)", "docling": "Docling (default OCR)", "doctr": "docTR (GPU)"}
MIN_CHARS = 20   # same "has text" threshold as the condenser comparison
RENDER_DPI = 200


def norm(s):
    """Letters and digits only, single-spaced: punctuation, rules (____) and spacing don't count as OCR errors."""
    return " ".join(TOKEN_RE.findall(s.lower()))


def has_big_image(page, share=0.05):
    """Images can hold text the text layer lacks (pasted forms, stamps), which OCR then 'adds'. Small logos are fine."""
    area = page.rect.width * page.rect.height
    return any(pymupdf.Rect(im["bbox"]).get_area() > share * area for im in page.get_image_info())


def is_prose(text):
    """A reference page should be running text: not a map, cover sheet or table, whose native text layer
    (hidden labels, odd reading order) is not a fair ground truth for OCR."""
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if len(text.strip()) < 800 or len(lines) < 5:
        return False
    q = text_quality([text])
    return (q["words"] >= 120 and q["wordlike_ratio"] > 0.8
            and sum(map(len, lines)) / len(lines) >= 25 and len(set(lines)) / len(lines) >= 0.8)


def version(pkg):
    try:
        return metadata.version(pkg)
    except metadata.PackageNotFoundError:
        return "?"


# ---------------------------------------------------------------- prepare
def cmd_prepare(args):
    os.makedirs(os.path.join(args.out, "input"), exist_ok=True)
    rng = random.Random(20261006)
    manifest = []
    for doc in args.docs.split(","):
        path = os.path.join(args.pdf_dir, doc + ".pdf")
        with pymupdf.open(path) as src:
            texts = [p.get_text("text") for p in src]
            scanned = [i for i, t in enumerate(texts) if len(t.strip()) < MIN_CHARS]
            if args.max_scan_pages:
                scanned = scanned[:args.max_scan_pages]
            for k in range(0, len(scanned), args.chunk_pages):
                chunk = scanned[k:k + args.chunk_pages]
                out = os.path.join(args.out, "input", f"{doc}_scan_{k // args.chunk_pages:02d}.pdf")
                with pymupdf.open() as new:
                    for i in chunk:
                        new.insert_pdf(src, from_page=i, to_page=i)
                    new.save(out, garbage=3, deflate=True)
                manifest.append({"id": os.path.basename(out)[:-4], "doc": doc, "kind": "scan", "path": out,
                                 "src_pages": [i + 1 for i in chunk]})
            native = [i for i, t in enumerate(texts) if is_prose(t) and not has_big_image(src[i])]
            ref = sorted(rng.sample(native, min(args.ref_pages, len(native))))
            if ref:
                out = os.path.join(args.out, "input", f"{doc}_ref.pdf")
                with pymupdf.open() as new:
                    for i in ref:
                        pg = src[i]
                        pix = pg.get_pixmap(dpi=RENDER_DPI, colorspace=pymupdf.csGRAY)
                        np_ = new.new_page(width=pg.rect.width, height=pg.rect.height)
                        np_.insert_image(np_.rect, pixmap=pix)
                    new.save(out, garbage=3, deflate=True)
                manifest.append({"id": f"{doc}_ref", "doc": doc, "kind": "ref", "path": out,
                                 "src_pages": [i + 1 for i in ref], "truth": [texts[i] for i in ref]})
        n_scan = sum(len(m["src_pages"]) for m in manifest if m["doc"] == doc and m["kind"] == "scan")
        print(f"{doc}: {len(texts)} pages, {n_scan} image-only, {len(ref)} reference pages", flush=True)
    with open(os.path.join(args.out, "manifest.json"), "w") as f:
        json.dump(manifest, f)


# ---------------------------------------------------------------- engines
def engine_tesseract(cpus, workdir):
    def run(path, n):
        side = os.path.join(workdir, os.path.basename(path)[:-4] + ".txt")
        outpdf = os.path.join(workdir, os.path.basename(path))
        subprocess.run(["ocrmypdf", "--force-ocr", "-l", "eng", "--jobs", str(cpus), "--optimize", "0",
                        "--output-type", "pdf", "--sidecar", side, "--quiet", path, outpdf],
                       check=True, capture_output=True, text=True)
        with open(side, encoding="utf-8", errors="replace") as f:
            pages = f.read().split("\f")
        return (pages + [""] * n)[:n]
    tv = subprocess.run(["tesseract", "--version"], capture_output=True, text=True).stdout.split("\n")[0]
    return run, {"version": f"ocrmypdf {version('ocrmypdf')}, {tv}", "hardware": f"{cpus} CPU cores",
                 "cpus": cpus, "gpu": False}


def _gpu_name():
    import torch
    return torch.cuda.get_device_name(0) if torch.cuda.is_available() else ""


def engine_docling(cpus, workdir):
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    try:  # current docling picks its OCR engine automatically (RapidOCR); older versions defaulted to EasyOCR
        from docling.datamodel.pipeline_options import OcrAutoOptions as DefaultOcr
    except ImportError:
        from docling.datamodel.pipeline_options import EasyOcrOptions as DefaultOcr
    from docling.document_converter import DocumentConverter, PdfFormatOption
    try:
        from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
    except ImportError:  # older docling
        from docling.datamodel.pipeline_options import AcceleratorDevice, AcceleratorOptions
    opts = PdfPipelineOptions()
    opts.do_ocr = True
    opts.do_table_structure = False  # isolate OCR; layout analysis still runs
    opts.ocr_options = DefaultOcr(force_full_page_ocr=True)
    opts.accelerator_options = AcceleratorOptions(num_threads=cpus, device=AcceleratorDevice.AUTO)
    conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
    conv.initialize_pipeline(InputFormat.PDF)

    def run(path, n):
        res = conv.convert(path)
        pages = [[] for _ in range(n)]
        for item, _ in res.document.iterate_items():
            text = getattr(item, "text", "")
            if text and getattr(item, "prov", None):
                p = item.prov[0].page_no - 1
                if 0 <= p < n:
                    pages[p].append(text)
        return ["\n".join(p) for p in pages]
    gpu = _gpu_name()
    return run, {"version": f"docling {version('docling')} ({DefaultOcr.__name__}; rapidocr {version('rapidocr')}, "
                            f"easyocr {version('easyocr')})",
                 "hardware": f"{gpu or 'CPU only'}, {cpus} CPU cores", "cpus": cpus, "gpu": bool(gpu)}


def engine_doctr(cpus, workdir):
    import numpy as np
    import torch
    from doctr.models import ocr_predictor
    model = ocr_predictor(det_arch="db_resnet50", reco_arch="crnn_vgg16_bn", pretrained=True)
    if torch.cuda.is_available():
        model = model.cuda()

    def run(path, n):
        out = []
        with pymupdf.open(path) as d, torch.inference_mode():
            for j in range(0, n, 16):
                imgs = []
                for i in range(j, min(j + 16, n)):
                    pix = d[i].get_pixmap(dpi=RENDER_DPI)
                    imgs.append(np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[..., :3].copy())
                out += [p.render() for p in model(imgs).pages]
        return out
    gpu = _gpu_name()
    return run, {"version": f"python-doctr {version('python-doctr')}, torch {version('torch')}",
                 "hardware": f"{gpu or 'CPU only'}, {cpus} CPU cores", "cpus": cpus, "gpu": bool(gpu)}


ENGINES = {"tesseract": engine_tesseract, "docling": engine_docling, "doctr": engine_doctr}


def cmd_run(args):
    with open(os.path.join(args.out, "manifest.json")) as f:
        manifest = json.load(f)
    edir = os.path.join(args.out, args.engine)
    work = os.path.join(edir, "work")
    os.makedirs(work, exist_ok=True)
    res_path = os.path.join(edir, "results.jsonl")
    done = set()
    if os.path.exists(res_path):
        with open(res_path) as f:
            done = {json.loads(l)["id"] for l in f if l.strip()}
    t0 = time.perf_counter()
    run, meta = ENGINES[args.engine](args.cpus, work)
    meta.update(engine=args.engine, label=LABEL[args.engine], load_sec=time.perf_counter() - t0)
    print(json.dumps(meta), flush=True)
    with open(os.path.join(edir, "meta.json"), "w") as f:
        json.dump(meta, f)
    with open(res_path, "a") as out:
        for item in manifest:
            if item["id"] in done:
                continue
            n = len(item["src_pages"])
            t0 = time.perf_counter()
            err = ""
            try:
                pages = run(item["path"], n)
            except Exception as e:  # recorded, not fatal: one bad file shouldn't sink the comparison
                pages, err = [""] * n, f"{type(e).__name__}: {getattr(e, 'stderr', '') or e}"[:300]
            sec = time.perf_counter() - t0
            out.write(json.dumps({"id": item["id"], "sec": sec, "error": err, "pages": pages}) + "\n")
            out.flush()
            print(f"  {item['id']}: {n} pages, {sec:.1f}s ({sec / n:.2f} s/page) {err}", flush=True)


# ---------------------------------------------------------------- report
def cer(truth, hyp):
    from rapidfuzz.distance import Levenshtein
    t, h = norm(truth), norm(hyp)
    return Levenshtein.distance(t, h), len(t)


def cmd_report(args):
    from build_report import write_html
    with open(os.path.join(args.out, "manifest.json")) as f:
        manifest = json.load(f)
    engines, res, meta = [], {}, {}
    for e in ENGINES:
        p = os.path.join(args.out, e, "results.jsonl")
        if not os.path.exists(p):
            continue
        engines.append(e)
        with open(p) as f:
            res[e] = {r["id"]: r for r in map(json.loads, filter(str.strip, f))}  # last run of an id wins
        with open(os.path.join(args.out, e, "meta.json")) as f:
            meta[e] = json.load(f)
    scans = [m for m in manifest if m["kind"] == "scan"]
    refs = [m for m in manifest if m["kind"] == "ref"]
    n_scan = sum(len(m["src_pages"]) for m in scans)
    docs = sorted({m["doc"] for m in manifest})

    def pages_of(e, items):
        return [(m, i, (res[e].get(m["id"]) or {"pages": [""] * len(m["src_pages"])})["pages"][i])
                for m in items for i in range(len(m["src_pages"]))]

    S = {}
    for e in engines:
        sp = [t for _, _, t in pages_of(e, scans)]
        rec = [t for t in sp if len(t.strip()) >= MIN_CHARS]
        q = text_quality(rec) if rec else {"wordlike_ratio": 0, "garbage_ratio": 0, "words": 0}
        sec = sum(res[e][m["id"]]["sec"] for m in scans if m["id"] in res[e])
        done_pages = sum(len(m["src_pages"]) for m in scans if m["id"] in res[e])
        dist = tot = 0
        f1s, cers = [], []
        for m in refs:
            r = res[e].get(m["id"])
            if not r:
                continue
            for truth, hyp in zip(m["truth"], r["pages"]):
                d, n = cer(truth, hyp)
                cers.append(min(d, n) / max(n, 1))
                dist += min(d, n)
                tot += n
                f1s.append(token_f1(truth, hyp))
        S[e] = {"recovered": len(rec), "done_pages": done_pages, "sec": sec,
                "sec_per_page": sec / max(done_pages, 1), "words": q["words"],
                "wordlike": q["wordlike_ratio"], "garbage": q["garbage_ratio"],
                "cer": dist / tot if tot else None, "cer_median": statistics.median(cers) if cers else None,
                "word_f1": sum(f1s) / len(f1s) if f1s else None,
                "ref_pages": len(f1s), "errors": sum(1 for m in manifest if res[e].get(m["id"], {}).get("error"))}

    # agreement on real scanned pages, and pages no engine could read
    by_engine = {e: [t for _, _, t in pages_of(e, scans)] for e in engines}
    nobody = sum(1 for i in range(n_scan) if all(len(by_engine[e][i].strip()) < MIN_CHARS for e in engines))
    agree = {}
    for a in range(len(engines)):
        for b in range(a + 1, len(engines)):
            ea, eb = engines[a], engines[b]
            v = [token_f1(x, y) for x, y in zip(by_engine[ea], by_engine[eb])
                 if len(x.strip()) >= MIN_CHARS and len(y.strip()) >= MIN_CHARS]
            agree[(ea, eb)] = sum(v) / len(v) if v else None

    L = lambda e: LABEL[e]
    md = ["# OCR comparison on image-only pages", "",
          f"**Documents:** {len(docs)} ({', '.join(docs)}) | **Image-only pages:** {n_scan:,} | "
          f"**Reference pages with known text:** {sum(len(m['src_pages']) for m in refs)}", "",
          "**Engines:**"]
    for e in engines:
        md.append(f"- **{L(e)}**: {meta[e]['version']}; {meta[e]['hardware']}; model load {meta[e]['load_sec']:.0f} s "
                  "(not included in the times below).")
    md += ["", "## Results", "",
           "| | " + " | ".join(L(e) for e in engines) + " |", "|---|" + "---:|" * len(engines)]
    row = lambda name, f: md.append(f"| {name} | " + " | ".join(f(S[e]) for e in engines) + " |")
    row("Image-only pages processed", lambda s: f"{s['done_pages']:,} of {n_scan:,}")
    row("**Pages recovered** (20+ characters)", lambda s: f"**{s['recovered']:,}** ({100 * s['recovered'] / max(n_scan, 1):.1f}%)")
    row("Words recovered", lambda s: f"{s['words']:,}")
    row("**Accuracy: character error rate** (reference pages, lower is better)",
        lambda s: "n/a" if s["cer"] is None else f"**{100 * s['cer']:.1f}%**")
    row("Character error rate, median page", lambda s: "n/a" if s["cer_median"] is None else f"{100 * s['cer_median']:.1f}%")
    row("**Accuracy: word F1** (reference pages, higher is better)",
        lambda s: "n/a" if s["word_f1"] is None else f"**{100 * s['word_f1']:.1f}%**")
    row("Word-like tokens on real scans", lambda s: f"{100 * s['wordlike']:.1f}%")
    row("Garbage characters on real scans", lambda s: f"{100 * s['garbage']:.2f}%")
    row("**Time** (wall clock, image-only pages)", lambda s: f"**{s['sec'] / 60:.1f} min**")
    row("Seconds per page (wall clock)", lambda s: f"{s['sec_per_page']:.2f} s")
    row("Files with errors", lambda s: str(s["errors"]))
    md += ["", f"**Pages no engine could read:** {nobody:,} of {n_scan:,}. These are probably blank sheets, photos "
           "or maps rather than OCR failures; check the samples.", "",
           "**Agreement between engines on real scanned pages** (mean word F1 on pages both read):", ""]
    for (a, b), v in agree.items():
        md.append(f"- {L(a)} vs {L(b)}: {'n/a' if v is None else f'{100 * v:.1f}%'}")
    md += ["", "## Pages recovered by document", "",
           "| Document | Image-only pages | " + " | ".join(L(e) for e in engines) + " |",
           "|---|---:|" + "---:|" * len(engines)]
    for d in docs:
        items = [m for m in scans if m["doc"] == d]
        n = sum(len(m["src_pages"]) for m in items)
        cells = [str(sum(1 for _, _, t in pages_of(e, items) if len(t.strip()) >= MIN_CHARS)) for e in engines]
        md.append(f"| {d} | {n} | " + " | ".join(cells) + " |")

    md += ["", "## How it was measured", "",
           "- **Input:** each document's pages with fewer than 20 characters of native text, copied unchanged into "
           "100-page PDFs. Every engine OCRs the same files.",
           f"- **Accuracy:** real scans have no ground truth, so up to {max((len(m['src_pages']) for m in refs), default=0)} pages per document that do "
           f"have a native text layer were rasterized at {RENDER_DPI} dpi grayscale into image-only PDFs and OCR'd. "
           "Reference pages are running text only (800+ characters, 120+ words, average line 25+ characters), not maps, "
           "covers or tables, and have no embedded image larger than 5% of the page (images can hold text the text "
           "layer lacks, which OCR would correctly read but be scored as wrong). CER = edit distance / reference length over letters and digits only (lowercased; "
           "punctuation, rules and spacing ignored). Multi-column pages can still be read in a different order, which "
           "CER counts and word F1 does not. Clean renders are "
           "easier than real scans (no skew, stains or fax noise), so read these as best-case accuracy; the ranking "
           "between engines is the useful part. Some older documents' native text is itself an earlier OCR, which "
           "puts a floor under the achievable CER.",
           "- **Time:** wall clock per input file, excluding one-time model loading. Tesseract used all CPU cores "
           "of its job (OCRmyPDF `--jobs`); the GPU engines used one GPU. Compare per hardware unit, not just per page.",
           "- **Docling** ran its default OCR engine on full pages with table structure off, so the comparison "
           "is OCR (layout analysis still runs).", ""]

    # samples for a manual check
    sdir = os.path.join(args.out, "samples")
    os.makedirs(sdir, exist_ok=True)
    cand = [(m, i) for m in scans for i in range(len(m["src_pages"]))
            if any(len(by_engine_page(res, e, m, i).strip()) >= MIN_CHARS for e in engines)]
    md += ["## Samples (compare against the page image)", ""]
    for m, i in sorted(random.Random(7).sample(cand, min(6, len(cand))), key=lambda x: (x[0]["id"], x[1])):
        img = f"samples/{m['id']}_{i:03d}.png"
        with pymupdf.open(m["path"]) as d:
            d[i].get_pixmap(dpi=60).save(os.path.join(args.out, img))
        md += [f"### {m['doc']}, page {m['src_pages'][i]}", "", f"![page]({img})", ""]
        for e in engines:
            t = by_engine_page(res, e, m, i).strip()[:500].replace("```", "'''")
            md += [f"**{L(e)}:**", "", "```", t or "(nothing)", "```", ""]

    text = "\n".join(md) + "\n"
    with open(os.path.join(args.out, "OCR_RESULTS.md"), "w") as f:
        f.write(text)
    write_html(args.out, text, "OCR_RESULTS.html", "OCR Comparison")
    with open(os.path.join(args.out, "ocr_metrics.csv"), "w", newline="") as f:
        w = csv.writer(f)
        keys = list(next(iter(S.values())).keys()) if S else []
        w.writerow(["engine", *keys])
        for e in engines:
            w.writerow([LABEL[e], *[S[e][k] for k in keys]])
    with open(os.path.join(args.out, "ocr_summary.json"), "w") as f:
        json.dump({"scanned_pages": n_scan, "engines": {e: {**S[e], "label": LABEL[e], "hardware": meta[e]["hardware"],
                                                            "cpus": meta[e]["cpus"], "gpu": meta[e]["gpu"]}
                                                        for e in engines}}, f, indent=1)
    print(text)


def by_engine_page(res, e, m, i):
    r = res[e].get(m["id"])
    return r["pages"][i] if r and i < len(r["pages"]) else ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["prepare", "run", "report"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--pdf_dir", default="")
    ap.add_argument("--docs", default="")
    ap.add_argument("--chunk_pages", type=int, default=100)
    ap.add_argument("--ref_pages", type=int, default=8)
    ap.add_argument("--max_scan_pages", type=int, default=0, help="per document (smoke test)")
    ap.add_argument("--engine", choices=list(ENGINES))
    ap.add_argument("--cpus", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 1)))
    args = ap.parse_args()
    {"prepare": cmd_prepare, "run": cmd_run, "report": cmd_report}[args.command](args)


if __name__ == "__main__":
    main()
