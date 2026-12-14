"""
Parallel version of condense_compare.py: same outputs, finer-grained work.

Work is split into items of (task, document, page range), where task is one of the
three condensers or the original-PDF inventory. Every SLURM array task runs one
coordinator that claims items from a shared queue (atomic mkdir on the shared
filesystem) heaviest-first and feeds them to a local process pool, so no node is
left holding all the large documents.

  work   claim and run items, writing one part file per item to <out>/parts/
  merge  stitch parts back into whole documents and write the same shard files
         condense_compare.py writes, so build_report.py runs unchanged

Finished parts are kept, so a re-run (or a preempted job) only redoes missing items.
"""
import argparse
import json
import os
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

import pymupdf
import pypdf

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from condense_compare import (EXTRACT_TIMEOUT, MAX_TABLES_PER_DOC, MODELS, TABLE_SCAN_TIMEOUT,  # noqa: E402
                              Timeout, _table_page_text, condense_pymupdf_smart, gate_scores, table_scores,
                              text_quality, token_f1, with_timeout)

TASKS = (*MODELS, "inventory")
# seconds per page measured on the 10/5/26 run; used only to order the queue (heaviest first)
COST_PER_PAGE = {"pymupdf": 0.0033, "pypdf": 0.0802, "pymupdf_tables": 0.14, "pymupdf_smart": 0.03,
                 "inventory": 0.0827}  # pymupdf_smart is a guess until measured


# ---------------------------------------------------------------- plan
def build_plan(pdf_dir, chunk_pages, docs=None, max_docs=0):
    plan, pages = [], {}
    files = sorted(f for f in os.listdir(pdf_dir) if f.lower().endswith(".pdf"))
    if docs:
        files = [f for f in files if os.path.splitext(f)[0] in docs]
    if max_docs:  # smoke test: the N smallest
        files = sorted(sorted(files, key=lambda f: os.path.getsize(os.path.join(pdf_dir, f)))[:max_docs])
    for f in files:
        doc = os.path.splitext(f)[0]
        path = os.path.join(pdf_dir, f)
        try:
            with pymupdf.open(path) as d:
                n = d.page_count
        except Exception:
            n = 1  # unreadable: one item per task so the error is recorded like before
        pages[doc] = (path, n)
        for task in TASKS:
            for start in range(0, max(n, 1), chunk_pages):
                end = min(start + chunk_pages, n)
                plan.append({"id": f"{task}__{doc}__{start:05d}", "task": task, "doc": doc, "path": path,
                             "start": start, "end": end, "cost": COST_PER_PAGE[task] * max(end - start, 1)})
    plan.sort(key=lambda it: (-it["cost"], it["id"]))
    return plan, pages


def part_path(out, item):
    return os.path.join(out, "parts", item["task"], item["doc"], f"{item['start']:05d}.json")


# ---------------------------------------------------------------- one work item
_cache = {"path": None, "data": None}


def _read(path):
    if _cache["path"] != path:
        with open(path, "rb") as f:
            _cache["data"] = f.read()
        _cache["path"] = path
    return _cache["data"]


def _pymupdf_pages(data, start, end):
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return [doc[i].get_text("text") for i in range(start, end)]


def _pypdf_pages(data, start, end):
    reader = pypdf.PdfReader(io_bytes(data))
    return [(reader.pages[i].extract_text() or "") for i in range(start, end)]


def _tables_pages(data, start, end):
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        return [_table_page_text(doc[i]) for i in range(start, end)]


def io_bytes(data):
    import io
    return io.BytesIO(data)


def _inventory_pages(data, start, end):
    """Per-page structure. Tables are collected until this chunk alone holds MAX_TABLES_PER_DOC;
    later pages get tables=None, which merge never needs (the global cap is reached first)."""
    out, local = [], 0
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for i in range(start, end):
            page = doc[i]
            imgs = page.get_images(full=False)
            try:
                heavy = len(page.get_drawings()) > 20
            except Exception:
                heavy = False
            rec = {"images": len(imgs), "drawings_heavy": heavy,
                   "native_chars": len(page.get_text("text").strip()), "tables": None}
            if local < MAX_TABLES_PER_DOC:
                rec["tables"] = []
                try:
                    for t in page.find_tables().tables:
                        rows = [[c for c in r if c] for r in t.extract()]
                        rows = [r for r in rows if r]
                        if rows:
                            rec["tables"].append(rows)
                except Exception:
                    pass
                local += len(rec["tables"])
            out.append(rec)
    return out


RUNNERS = {"pymupdf": _pymupdf_pages, "pypdf": _pypdf_pages, "pymupdf_tables": _tables_pages,
           "pymupdf_smart": condense_pymupdf_smart, "inventory": _inventory_pages}
PAGE_TIMEOUT = 120  # seconds per page when a failed chunk is retried page by page


def blank_page(task):
    """Stand-in for a page that failed even on its own, so page numbering stays aligned."""
    if task == "inventory":
        return {"images": 0, "drawings_heavy": False, "native_chars": 0, "tables": []}
    return ""


def _err(e, timeout):
    return f"timeout>{timeout}s" if isinstance(e, Timeout) else f"{type(e).__name__}: {e}"[:200]


def run_item(item, out):
    data = _read(item["path"])  # outside the timer, as in condense_compare.py
    task = item["task"]
    timeout = TABLE_SCAN_TIMEOUT if task == "inventory" else EXTRACT_TIMEOUT
    t0 = time.perf_counter()
    err, failed, gated = "", [], []
    try:
        pages = with_timeout(timeout, RUNNERS[task], data, item["start"], item["end"])
        gated = list(getattr(pages, "gated", ()))
    except Exception as e:
        # one bad page must not cost the whole chunk: retry page by page, blank only what still fails
        err, pages = _err(e, timeout), []
        for i in range(item["start"], item["end"]):
            try:
                got = with_timeout(PAGE_TIMEOUT, RUNNERS[task], data, i, i + 1)
                pages.append(got[0])
                gated += list(getattr(got, "gated", ()))
            except Exception as pe:
                pages.append(blank_page(task))
                failed.append(i)
                err = _err(pe, PAGE_TIMEOUT)
        if not failed:
            err = ""  # the chunk failed as a whole but every page came back on its own
    rec = {k: item[k] for k in ("task", "doc", "start", "end")}
    rec.update(time_sec=time.perf_counter() - t0, error=err, pdf_bytes=len(data), pages=pages,
               gated=gated, failed_pages=failed)
    path = part_path(out, item)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp{os.getpid()}"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(rec, f)
    os.replace(tmp, path)  # atomic: a part file is either complete or absent
    return item["id"], rec["time_sec"], err


# ---------------------------------------------------------------- work (one coordinator per node)
def cmd_work(args):
    docs = set(args.docs.split(",")) if args.docs else None
    plan, _ = build_plan(args.pdf_dir, args.chunk_pages, docs, args.max_docs)
    claims = os.path.join(args.out_root, "queue", args.run_id)
    os.makedirs(claims, exist_ok=True)
    print(f"node {os.uname().nodename}: {len(plan)} items in plan, workers={args.workers}", flush=True)

    def claim_iter():
        for item in plan:
            if os.path.exists(part_path(args.out_root, item)):
                continue  # finished in an earlier run
            try:
                os.mkdir(os.path.join(claims, item["id"]))
            except FileExistsError:
                continue  # another node has it
            yield item

    t_start, done = time.time(), 0
    items = claim_iter()
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        running = set()
        for item in items:  # fill the pool
            running.add(ex.submit(run_item, item, args.out_root))
            if len(running) >= args.workers:
                break
        while running:
            finished, running = wait(running, return_when=FIRST_COMPLETED)
            for fut in finished:
                iid, sec, err = fut.result()
                done += 1
                print(f"  {iid}: {sec:.1f}s {err}", flush=True)
                nxt = next(items, None)  # claim the next item only when a worker is free
                if nxt is not None:
                    running.add(ex.submit(run_item, nxt, args.out_root))
    print(f"node done: {done} items in {time.time() - t_start:.1f}s", flush=True)


# ---------------------------------------------------------------- merge
def _load_parts(out, task, doc, n):
    d = os.path.join(out, "parts", task, doc)
    parts = []
    for f in sorted(os.listdir(d)):
        if f.endswith(".json"):
            with open(os.path.join(d, f), encoding="utf-8") as fh:
                parts.append(json.load(fh))
    parts.sort(key=lambda p: p["start"])
    # completeness: the parts must tile pages 0..n-1 exactly
    expect = 0
    for p in parts:
        if p["start"] != expect:
            raise RuntimeError(f"{task}/{doc}: gap or overlap at page {expect} (part starts {p['start']})")
        expect = p["end"]
    if expect != n and not (n <= 1 and expect <= 1):
        raise RuntimeError(f"{task}/{doc}: parts cover {expect} of {n} pages")
    return parts


def _part_pages(p):
    """A part's pages, with failed pages blank. Parts written before the page-by-page retry hold no
    pages at all when they failed, so the whole chunk is blanked (and counted as failed) there."""
    if len(p["pages"]) == p["end"] - p["start"]:
        return p["pages"], p.get("failed_pages", [])
    return [blank_page(p["task"])] * (p["end"] - p["start"]), list(range(p["start"], p["end"]))


def merge_doc(out, doc, n, fname):
    """Rebuild what condense_compare.process_pdf produced for one PDF. A failed page stays in place as an
    empty page (listed in failed_pages) instead of emptying the whole document."""
    results, pages_by = {}, {}
    for m in MODELS:
        parts = _load_parts(out, m, doc, n)
        errs = [p["error"] for p in parts if p["error"]]
        pages, failed = [], []
        for p in parts:
            pg, f = _part_pages(p)
            pages += pg
            failed += f
        pages_by[m] = pages
        out_path = os.path.join(out, m, "text", doc + ".txt")
        body = "\n\n".join(f"<!-- Page {i+1} -->\n{p.strip()}" for i, p in enumerate(pages))
        with open(out_path, "w", encoding="utf-8", errors="replace") as f:
            f.write(f"# {fname}\n\n{body}\n")
        results[m] = {"doc": doc, "model": m, "pdf_bytes": parts[0]["pdf_bytes"],
                      "out_bytes": os.path.getsize(out_path), "time_sec": sum(p["time_sec"] for p in parts),
                      "pages_out": len(pages), "error": errs[0] if errs else "",
                      "failed_pages": [i + 1 for i in failed], **text_quality(pages)}

    parts = _load_parts(out, "inventory", doc, n)
    inv_errs = [p["error"] for p in parts if p["error"]]
    tables = []
    inv = {"pages": n, "image_count": 0, "pages_with_images": 0, "pages_with_drawings": 0,
           "native_text_chars": 0, "table_count": 0, "tables_truncated": False}
    pno = 0
    for p in parts:
        for rec in _part_pages(p)[0]:
            inv["image_count"] += rec["images"]
            inv["pages_with_images"] += bool(rec["images"])
            inv["pages_with_drawings"] += rec["drawings_heavy"]
            inv["native_text_chars"] += rec["native_chars"]
            if len(tables) < MAX_TABLES_PER_DOC:
                if rec["tables"] is None:
                    raise RuntimeError(f"inventory/{doc}: page {pno} tables not scanned but needed")
                tables += [(pno, rows) for rows in rec["tables"]]
            else:
                inv["tables_truncated"] = True
            pno += 1
    inv["table_count"] = len(tables)
    inv_err = ""
    if inv_errs:
        inv_err = "Timeout" if inv_errs[0].startswith("timeout") else inv_errs[0].split(":")[0]
    inv.update({"doc": doc, "pdf_bytes": parts[0]["pdf_bytes"], "inventory_error": inv_err,
                "inventory_sec": sum(p["time_sec"] for p in parts)})

    a, b = pages_by["pymupdf"], pages_by["pypdf"]
    inv["agreement_f1"] = token_f1("\n".join(a), "\n".join(b))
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
    gated = [g for p in _load_parts(out, "pymupdf_smart", doc, n) for g in p.get("gated", [])]
    results["pymupdf_smart"].update(gate_scores(gated, tables))
    return results, inv


def cmd_merge(args):
    docs = set(args.docs.split(",")) if args.docs else None
    _, pages = build_plan(args.pdf_dir, args.chunk_pages, docs, args.max_docs)
    for m in MODELS:
        os.makedirs(os.path.join(args.out_root, m, "text"), exist_ok=True)
        os.makedirs(os.path.join(args.out_root, m, "shards"), exist_ok=True)
    os.makedirs(os.path.join(args.out_root, "original", "shards"), exist_ok=True)
    t0 = time.time()
    outs = {m: open(os.path.join(args.out_root, m, "shards", "metrics_0.jsonl"), "w") for m in MODELS}
    inv_out = open(os.path.join(args.out_root, "original", "shards", "inventory_0.jsonl"), "w")
    with ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = {d: ex.submit(merge_doc, args.out_root, d, n, os.path.basename(path)) for d, (path, n) in sorted(pages.items())}
        for d, fut in futs.items():
            results, inv = fut.result()  # any gap/overlap raises here and fails the job
            for m in MODELS:
                outs[m].write(json.dumps(results[m]) + "\n")
            inv_out.write(json.dumps(inv) + "\n")
    for f in [*outs.values(), inv_out]:
        f.close()
    print(f"merged {len(pages)} documents in {time.time() - t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["work", "merge"])
    ap.add_argument("--pdf_dir", required=True)
    ap.add_argument("--out_root", required=True)
    ap.add_argument("--chunk_pages", type=int, default=100)
    ap.add_argument("--workers", type=int, default=int(os.environ.get("SLURM_CPUS_PER_TASK", 1)))
    ap.add_argument("--run_id", default=os.environ.get("SLURM_ARRAY_JOB_ID", os.environ.get("SLURM_JOB_ID", "local")))
    ap.add_argument("--docs", default="", help="comma-separated document IDs (smoke test)")
    ap.add_argument("--max_docs", type=int, default=0, help="only the N smallest PDFs (smoke test)")
    args = ap.parse_args()
    {"work": cmd_work, "merge": cmd_merge}[args.command](args)


if __name__ == "__main__":
    main()
