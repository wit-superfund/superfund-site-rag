"""
Condenser comparison: PyMuPDF vs pypdf on one Superfund site.

Each array task handles one shard of the site's PDFs. For every PDF it:
  1. reads the file into memory once (so disk I/O doesn't bias timing),
  2. condenses it with PyMuPDF and with pypdf (order alternated per PDF),
  3. inventories the original PDF (pages, images, tables, text layer),
  4. scores table preservation and text quality for each condenser.

Outputs (per shard, merged later by build_report.py):
  <out>/pymupdf/text/<doc>.txt, <out>/pypdf/text/<doc>.txt
  <out>/<model>/shards/metrics_<k>.jsonl, <out>/original/shards/inventory_<k>.jsonl
"""
import argparse
import io
import json
import os
import re
import signal
import time
import unicodedata
from collections import Counter
from concurrent.futures import ProcessPoolExecutor, as_completed

import pymupdf
import pypdf

MODELS = ("pymupdf", "pypdf", "pymupdf_tables", "pymupdf_smart")
EXTRACT_TIMEOUT = 1800      # seconds per condenser per PDF
TABLE_SCAN_TIMEOUT = 900    # seconds for table/image inventory per PDF
MAX_TABLES_PER_DOC = 200
TOKEN_RE = re.compile(r"[a-z0-9]+")
ALPHA_RE = re.compile(r"[A-Za-z]+")
CAPTION_RE = re.compile(r"\b(figure|fig\.|table|exhibit|chart|graph|map)\s*([0-9]+[-.]?[0-9]*[a-z]?)", re.I)
CID_RE = re.compile(r"\(cid:\d+\)|(?:/c[0-9a-f]{2}){2,}")  # undecoded glyph ids: "(cid:12)" or "/c43/c6c..."
VOWEL_RE = re.compile(r"[aeiouy]", re.I)


class Timeout(Exception):
    pass


def _alarm(signum, frame):
    raise Timeout()


def with_timeout(seconds, fn, *a):
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(seconds)
    try:
        return fn(*a)
    finally:
        signal.alarm(0)


# ---------------------------------------------------------------- condensers
def condense_pymupdf(data):
    doc = pymupdf.open(stream=data, filetype="pdf")
    pages = [page.get_text("text") for page in doc]
    doc.close()
    return pages


def condense_pypdf(data):
    reader = pypdf.PdfReader(io.BytesIO(data))
    return [(p.extract_text() or "") for p in reader.pages]


def _table_page_text(page):
    """Text blocks outside detected tables, plus each table as 'cell | cell' rows, in reading order."""
    try:
        tables = page.find_tables().tables
    except Exception:
        tables = []
    boxes = [pymupdf.Rect(t.bbox) for t in tables]
    items = []
    for x0, y0, x1, y1, text, _, btype in page.get_text("blocks"):
        if btype == 0 and not any(pymupdf.Rect(x0, y0, x1, y1).intersects(b) for b in boxes):
            items.append((y0, x0, text.strip()))
    for t, b in zip(tables, boxes):
        rows = [" | ".join(" ".join((c or "").split()) for c in r) for r in t.extract()]
        items.append((b.y0, b.x0, "\n".join(r for r in rows if r.strip(" |"))))
    items.sort(key=lambda it: (round(it[0], 1), it[1]))
    return "\n".join(t for _, _, t in items if t)


def condense_pymupdf_tables(data):
    doc = pymupdf.open(stream=data, filetype="pdf")
    pages = [_table_page_text(page) for page in doc]
    doc.close()
    return pages


class Pages(list):
    """Page texts, plus the indices of the pages that went through table detection."""
    gated = ()


def looks_tabular(page):
    """Cheap pre-check before find_tables(). Its default 'lines' strategy builds cells only from vector
    ruling lines and rectangles, so a page without at least two horizontal and two vertical edges
    cannot produce a table and is not worth the full detector."""
    h = v = 0
    for path in page.get_cdrawings():
        for it in path["items"]:
            kind = it[0]
            if kind == "l":
                (x0, y0), (x1, y1) = it[1], it[2]
                h += abs(y0 - y1) < 1
                v += abs(x0 - x1) < 1
            elif kind in ("re", "qu"):
                h += 2
                v += 2
            if h >= 2 and v >= 2:
                return True
    return False


def smart_page_text(page):
    """Plain PyMuPDF text, with table detection only on pages that have text and table-like ruling."""
    text = page.get_text("text")
    if len(text.strip()) < 20 or not looks_tabular(page):
        return text, False
    return _table_page_text(page), True


def condense_pymupdf_smart(data, start=0, end=None):
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        out = Pages()
        out.gated = []
        for i in range(start, doc.page_count if end is None else end):
            text, gated = smart_page_text(doc[i])
            out.append(text)
            if gated:
                out.gated.append(i)
    return out


CONDENSERS = {"pymupdf": condense_pymupdf, "pypdf": condense_pypdf, "pymupdf_tables": condense_pymupdf_tables,
              "pymupdf_smart": condense_pymupdf_smart}


# ---------------------------------------------------------------- original-PDF inventory
def inventory_original(data):
    """Structure of the source PDF: pages, images, vector drawings, tables (cells kept for scoring)."""
    doc = pymupdf.open(stream=data, filetype="pdf")
    inv = {"pages": doc.page_count, "image_count": 0, "pages_with_images": 0,
           "pages_with_drawings": 0, "native_text_chars": 0, "table_count": 0,
           "tables_truncated": False}
    tables = []  # (page_no, [[cell, ...], ...])
    for pno, page in enumerate(doc):
        imgs = page.get_images(full=False)
        inv["image_count"] += len(imgs)
        inv["pages_with_images"] += bool(imgs)
        try:
            inv["pages_with_drawings"] += len(page.get_drawings()) > 20
        except Exception:
            pass
        inv["native_text_chars"] += len(page.get_text("text").strip())
        if len(tables) < MAX_TABLES_PER_DOC:
            try:
                for t in page.find_tables().tables:
                    rows = [[c for c in r if c] for r in t.extract()]
                    rows = [r for r in rows if r]
                    if rows:
                        tables.append((pno, rows))
            except Exception:
                pass
        else:
            inv["tables_truncated"] = True
    doc.close()
    inv["table_count"] = len(tables)
    return inv, tables


# ---------------------------------------------------------------- quality metrics
def norm(s):
    return " ".join(s.lower().split())


def text_quality(pages):
    text = "\n".join(pages)
    n = max(len(text), 1)
    bad = sum(1 for ch in text if ch == "�"
              or (unicodedata.category(ch) in ("Cc", "Co", "Cs") and ch not in "\n\t\r"))
    bad += sum(len(m) for m in CID_RE.findall(text))
    words = ALPHA_RE.findall(text)
    nw = max(len(words), 1)
    wordlike = sum(1 for w in words if 2 <= len(w) <= 20 and VOWEL_RE.search(w)
                   and (w.islower() or w.isupper() or w.istitle()))
    merged = sum(1 for w in words if len(w) > 25)
    single = sum(1 for w in words if len(w) == 1 and w not in ("a", "A", "I"))
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    line_counts = Counter(lines)
    dup_lines = sum(c for l, c in line_counts.items() if c >= 3 and len(l) > 3)
    return {
        "chars": len(text),
        "words": len(words),
        "pages_with_text": sum(1 for p in pages if len(p.strip()) >= 20),
        "garbage_ratio": bad / n,
        "wordlike_ratio": wordlike / nw if words else 0.0,
        "merged_word_rate": merged / nw if words else 0.0,
        "split_letter_rate": single / nw if words else 0.0,
        "repeated_line_ratio": dup_lines / max(len(lines), 1),
        "captions": sorted({f"{m.group(1).lower().rstrip('.')} {m.group(2)}" for m in CAPTION_RE.finditer(text)}),
    }


def table_scores(tables, pages):
    """Cell recall: table cells found on the right page. Row integrity: whole row on one line, in order."""
    cells_total = cells_found = rows_total = rows_intact = 0
    page_norm = {}
    for pno, rows in tables:
        if pno >= len(pages):
            continue
        if pno not in page_norm:
            page_norm[pno] = (norm(pages[pno]), [norm(l) for l in pages[pno].splitlines()])
        flat, lines = page_norm[pno]
        for r in rows:
            cells = [norm(c) for c in r if norm(c)]
            cells_total += len(cells)
            cells_found += sum(1 for c in cells if c in flat)
            if len(cells) >= 2:
                rows_total += 1
                for l in lines:
                    pos, ok = 0, True
                    for c in cells:
                        i = l.find(c, pos)
                        if i < 0:
                            ok = False
                            break
                        pos = i + len(c)
                    if ok:
                        rows_intact += 1
                        break
    return {"table_cells_total": cells_total, "table_cells_found": cells_found,
            "table_rows_total": rows_total, "table_rows_intact": rows_intact}


def gate_scores(gated, tables):
    """How well the selective-table gate matched the pages where the reference scan found tables."""
    table_pages = {pno for pno, _ in tables}
    return {"pages_gated": len(gated), "table_pages_total": len(table_pages),
            "table_pages_gated": len(table_pages & set(gated))}


def token_f1(a, b):
    ca, cb = Counter(TOKEN_RE.findall(a.lower())), Counter(TOKEN_RE.findall(b.lower()))
    inter = sum((ca & cb).values())
    tot = sum(ca.values()) + sum(cb.values())
    return 2 * inter / tot if tot else 1.0


# ---------------------------------------------------------------- per-PDF worker
def process_pdf(pdf_path, out_root, index):
    name = os.path.splitext(os.path.basename(pdf_path))[0]
    with open(pdf_path, "rb") as f:
        data = f.read()
    pdf_bytes = len(data)

    k = index % len(MODELS)  # rotate run order so no condenser always goes first
    order = MODELS[k:] + MODELS[:k]
    results, pages_by, gated_by = {}, {}, {}
    for m in order:
        t0 = time.perf_counter()
        err = ""
        try:
            pages = with_timeout(EXTRACT_TIMEOUT, CONDENSERS[m], data)
        except Timeout:
            pages, err = [], f"timeout>{EXTRACT_TIMEOUT}s"
        except Exception as e:
            pages, err = [], f"{type(e).__name__}: {e}"[:200]
        elapsed = time.perf_counter() - t0
        pages_by[m] = pages
        gated_by[m] = list(getattr(pages, "gated", ()))

        out_path = os.path.join(out_root, m, "text", name + ".txt")
        body = "\n\n".join(f"<!-- Page {i+1} -->\n{p.strip()}" for i, p in enumerate(pages))
        with open(out_path, "w", encoding="utf-8", errors="replace") as f:
            f.write(f"# {os.path.basename(pdf_path)}\n\n{body}\n")
        results[m] = {"doc": name, "model": m, "pdf_bytes": pdf_bytes,
                      "out_bytes": os.path.getsize(out_path), "time_sec": elapsed,
                      "pages_out": len(pages), "error": err, **text_quality(pages)}

    t0 = time.perf_counter()
    try:
        inv, tables = with_timeout(TABLE_SCAN_TIMEOUT, inventory_original, data)
        inv_err = ""
    except Exception as e:
        inv, tables, inv_err = {"pages": max(len(p) for p in pages_by.values())}, [], f"{type(e).__name__}"
    inv.update({"doc": name, "pdf_bytes": pdf_bytes, "inventory_error": inv_err,
                "inventory_sec": time.perf_counter() - t0})

    a, b = pages_by["pymupdf"], pages_by["pypdf"]
    inv["agreement_f1"] = token_f1("\n".join(a), "\n".join(b))
    # lowest-agreeing pages, kept as samples for manual review
    page_f1 = [(i, token_f1(a[i], b[i])) for i in range(min(len(a), len(b)))
               if len(a[i].strip()) + len(b[i].strip()) > 200]
    page_f1.sort(key=lambda x: x[1])
    inv["worst_pages"] = [{"page": i + 1, "f1": round(f, 3), "pymupdf": a[i].strip()[:300],
                           "pypdf": b[i].strip()[:300]} for i, f in page_f1[:2]]
    both_empty = sum(1 for i in range(min(len(a), len(b))) if len(a[i].strip()) < 20 and len(b[i].strip()) < 20)
    inv["pages_no_text_layer"] = both_empty if a and b else None

    for m in MODELS:
        results[m].update(table_scores(tables, pages_by[m]))
        results[m]["pages_pdf"] = inv["pages"]
    results["pymupdf_smart"].update(gate_scores(gated_by["pymupdf_smart"], tables))
    return results, inv


def shard_files(pdf_dir, shard, nshards, limit):
    files = sorted((os.path.join(pdf_dir, f) for f in os.listdir(pdf_dir) if f.lower().endswith(".pdf")),
                   key=lambda p: (-os.path.getsize(p), p))
    buckets = [[0, []] for _ in range(nshards)]  # greedy size balancing
    for p in files:
        b = min(buckets, key=lambda x: x[0])
        b[0] += os.path.getsize(p)
        b[1].append(p)
    mine = buckets[shard][1]
    return mine[-limit:] if limit else mine  # smoke test takes the smallest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pdf_dir", required=True)
    ap.add_argument("--out_root", required=True)
    ap.add_argument("--shard", type=int, default=int(os.environ.get("SLURM_ARRAY_TASK_ID", 0)))
    ap.add_argument("--nshards", type=int, default=1)
    ap.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 1)))
    ap.add_argument("--limit", type=int, default=0, help="only the N smallest PDFs of the shard (smoke test)")
    args = ap.parse_args()

    for m in MODELS:
        os.makedirs(os.path.join(args.out_root, m, "text"), exist_ok=True)
        os.makedirs(os.path.join(args.out_root, m, "shards"), exist_ok=True)
    os.makedirs(os.path.join(args.out_root, "original", "shards"), exist_ok=True)

    files = shard_files(args.pdf_dir, args.shard, args.nshards, args.limit)
    print(f"shard {args.shard}/{args.nshards}: {len(files)} PDFs, "
          f"{sum(map(os.path.getsize, files))/1e6:.1f} MB, workers={args.workers}", flush=True)
    print(f"pymupdf {pymupdf.__version__}, pypdf {pypdf.__version__}", flush=True)

    outs = {m: open(os.path.join(args.out_root, m, "shards", f"metrics_{args.shard}.jsonl"), "w") for m in MODELS}
    inv_out = open(os.path.join(args.out_root, "original", "shards", f"inventory_{args.shard}.jsonl"), "w")
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(process_pdf, p, args.out_root, i): p for i, p in enumerate(files)}
        for fut in as_completed(futs):
            p = futs[fut]
            try:
                results, inv = fut.result()
            except Exception as e:
                print(f"  FAILED {p}: {e}", flush=True)
                continue
            for m in MODELS:
                outs[m].write(json.dumps(results[m]) + "\n")
                outs[m].flush()
            inv_out.write(json.dumps(inv) + "\n")
            inv_out.flush()
            print(f"  {inv['doc']}: {inv['pages']} pages | "
                  + " | ".join(f"{m} {results[m]['time_sec']:.1f}s {results[m]['error']}" for m in MODELS), flush=True)
    for f in [*outs.values(), inv_out]:
        f.close()


if __name__ == "__main__":
    main()
