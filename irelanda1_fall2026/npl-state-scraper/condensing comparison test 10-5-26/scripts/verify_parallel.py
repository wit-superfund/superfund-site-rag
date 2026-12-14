"""
Check that the parallel pipeline lost nothing: compare its outputs against the
original (baseline) run, file by file. Only timing fields may differ.
Writes VERIFICATION.md in the new run's folder; exits 1 if any check fails.
"""
import argparse
import csv
import glob
import hashlib
import json
import os
import re
import sys

MODELS = ("pymupdf", "pypdf", "pymupdf_tables")
TIMING_COLS = {"time_sec", "inventory_sec"}
PAGE_RE = re.compile(r"^<!-- Page (\d+) -->$", re.M)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def read_csv(path, key):
    with open(path, newline="", encoding="utf-8") as f:
        return {r[key]: r for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--subset", action="store_true", help="new run covers only some documents (smoke test)")
    ap.add_argument("--timing", default="", help="optional markdown with wall-clock timing to include")
    args = ap.parse_args()

    checks, details = [], []

    def check(name, ok, info):
        checks.append((name, ok, info))

    inv_new = read_csv(f"{args.new}/original/inventory_raw.csv", "doc")
    inv_old = read_csv(f"{args.baseline}/original/inventory_raw.csv", "doc")
    docs = sorted(inv_new)
    if not args.subset:
        check("Same documents as baseline", set(inv_new) == set(inv_old),
              f"{len(inv_new)} new vs {len(inv_old)} baseline")

    # 1. condensed text, byte for byte
    for m in MODELS:
        diff, missing = [], []
        for d in (docs if args.subset else sorted(inv_old)):
            a, b = f"{args.baseline}/{m}/text/{d}.txt", f"{args.new}/{m}/text/{d}.txt"
            if not os.path.exists(b):
                missing.append(d)
            elif sha(a) != sha(b):
                diff.append(d)
        check(f"{m}: condensed text identical", not diff and not missing,
              f"{len(docs) - len(diff) - len(missing)} identical, {len(diff)} different, {len(missing)} missing")
        details += [f"- {m} text differs: {d}" for d in diff] + [f"- {m} text missing: {d}" for d in missing]

    # 2. every page present: page markers 1..N match the PDF's page count
    bad = []
    for m in MODELS:
        for d in docs:
            path = f"{args.new}/{m}/text/{d}.txt"
            if not os.path.exists(path):
                continue
            with open(path, encoding="utf-8") as f:
                nums = [int(x) for x in PAGE_RE.findall(f.read())]
            n = int(inv_new[d]["pages"])
            if nums != list(range(1, n + 1)):
                bad.append(f"{m}/{d}: {len(nums)} page markers, PDF has {n}")
    check("Every page present, in order", not bad, f"{len(docs) * len(MODELS) - len(bad)} of {len(docs) * len(MODELS)} files complete")
    details += [f"- {b}" for b in bad]

    # 3. per-document metrics: every column except timing
    for m in MODELS:
        new, old = read_csv(f"{args.new}/{m}/metrics_raw.csv", "doc"), read_csv(f"{args.baseline}/{m}/metrics_raw.csv", "doc")
        diffs = []
        for d in docs:
            for col, v in new[d].items():
                if col not in TIMING_COLS and old[d].get(col) != v:
                    diffs.append(f"{d}.{col}: {old[d].get(col)} -> {v}")
        check(f"{m}: per-document metrics identical (excluding time)", not diffs,
              f"{len(docs)} documents, {len(new[docs[0]]) - 1} columns, {len(diffs)} differences")
        details += [f"- {m} metric {x}" for x in diffs[:50]]

    # 4. original-PDF inventory (pages, images, tables, agreement, ...)
    diffs = []
    for d in docs:
        for col, v in inv_new[d].items():
            if col not in TIMING_COLS and inv_old[d].get(col) != v:
                diffs.append(f"{d}.{col}: {inv_old[d].get(col)} -> {v}")
    check("Original-PDF inventory identical (excluding time)", not diffs, f"{len(diffs)} differences")
    details += [f"- inventory {x}" for x in diffs[:50]]

    if not args.subset:
        # 5. page-level RAG datasets
        for m in MODELS:
            a = glob.glob(f"{args.baseline}/{m}/*_pages.jsonl")[0]
            b = glob.glob(f"{args.new}/{m}/*_pages.jsonl")[0]
            with open(b, encoding="utf-8") as f:
                n_lines = sum(1 for _ in f)
            check(f"{m}: page dataset identical", sha(a) == sha(b), f"{n_lines:,} pages")
        # 6. summary metrics outside the Speed section
        def rows(p):
            with open(p, newline="", encoding="utf-8") as f:
                return [r for r in csv.DictReader(f) if r["Section"] != "Speed"]
        ra, rb = rows(f"{args.baseline}/metrics_comparison.csv"), rows(f"{args.new}/metrics_comparison.csv")
        diff_rows = [f"{x['Metric']}: {x} -> {y}" for x, y in zip(ra, rb) if x != y]
        check("Summary metrics identical (all sections except Speed)", ra == rb and not diff_rows,
              f"{len(rb)} metrics compared")
        details += [f"- {x}" for x in diff_rows]

    ok = all(c[1] for c in checks)
    md = ["# Parallel pipeline verification", "",
          f"**Result: {'PASS, nothing lost' if ok else 'FAIL, see differences below'}**", "",
          f"Baseline: `{args.baseline}`  ", f"New run: `{args.new}`", "",
          "Every output of the parallel run was compared with the original run. Only timing fields are allowed to differ.", "",
          "| Check | Result | Detail |", "|---|---|---|"]
    md += [f"| {n} | {'✅ pass' if o else '❌ FAIL'} | {i} |" for n, o, i in checks]
    if details:
        md += ["", "## Differences", ""] + details
    if args.timing and os.path.exists(args.timing):
        md += ["", open(args.timing, encoding="utf-8").read()]
    with open(f"{args.new}/VERIFICATION.md", "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
