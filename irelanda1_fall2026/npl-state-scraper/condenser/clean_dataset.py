"""
Clean one condenser's output for one site: drop duplicate documents (and, only with --strip_boilerplate,
strip running headers/footers).

  <site_out>/<model>/text/*.txt  ->  <site_out>/<model>/clean/text/*.txt   (one copy per duplicate group)
                                     <site_out>/<model>/clean/duplicates.csv   every pair found, with the copy kept
                                     <site_out>/<model>/clean/boilerplate.csv  the lines removed, per document
                                     <site_out>/<model>/clean/clean_summary.json

Headers/footers are kept by default: they carry the document type, date and page numbers that RAG answers
cite. With --strip_boilerplate, a line is boilerplate if it sits in the top or bottom ZONE lines of a page and the same
line (digits ignored, so "Page 3" == "Page 4") appears there on at least 30% of the document's pages
(minimum 3). Lines elsewhere on the page are never touched, so repeated table values survive. A bare
page number is removed only when it is the first or last line and page numbers recur in that position.

Duplicates: 5-word shingles, MinHash + LSH to find candidate pairs, then exact Jaccard on the shingle
sets. A pair is a duplicate only if Jaccard >= --dup_jaccard (default 0.98) AND the two are about the
same length (shorter/longer word count >= --dup_length_ratio, default 0.95). Everything from 0.5 up
is listed as "near" for review but kept, so a report that contains another document (an appendix, an
excerpt, a later revision) is never dropped. In each duplicate group the copy kept is: not redacted,
then most words, then lowest ID; its header lists every dropped copy ("# Also filed as: <ID> <title>")
so the dropped document IDs and titles stay citable.
"""
import argparse
import csv
import json
import os
import re
import sys
import zlib
from collections import Counter, defaultdict

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from condense_compare import text_quality  # noqa: E402

PAGE_SPLIT = re.compile(r"<!-- Page (\d+) -->\n")
TOKEN_RE = re.compile(r"[a-z0-9]+")
DIGITS = re.compile(r"\d+")
PAGE_NO = re.compile(r"^(page\s*)?#([-.]#)?(\s*(of|/)\s*#)?$|^-\s*#\s*-$")
LETTERS = re.compile(r"[a-z]")
ZONE = 4
SHINGLE = 5
NPERM, BANDS = 128, 32
MIN_WORDS = 50  # shorter documents are not compared (blank scans, cover pages)


# ---------------------------------------------------------------- io
def read_doc(path):
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        raw = f.read()
    parts = PAGE_SPLIT.split(raw)
    pages = [parts[i].strip("\n") for i in range(2, len(parts), 2)]
    return parts[0], pages


def write_doc(path, header, pages):
    body = "\n\n".join(f"<!-- Page {i+1} -->\n{p.strip()}" for i, p in enumerate(pages))
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(f"{header.rstrip()}\n\n{body}\n")


# ---------------------------------------------------------------- headers / footers
def line_key(line):
    return DIGITS.sub("#", " ".join(line.lower().split()))


def zone_index(lines):
    nonblank = [i for i, l in enumerate(lines) if l.strip()]
    return nonblank, set(nonblank[:ZONE] + nonblank[-ZONE:])


def find_boilerplate(pages, min_share=0.3, min_pages=3):
    if len(pages) < min_pages:
        return set(), False
    zone_keys, edge_numbers = Counter(), 0
    for p in pages:
        lines = p.splitlines()
        nonblank, zone = zone_index(lines)
        zone_keys.update({line_key(lines[i]) for i in zone})
        edges = {line_key(lines[i]) for i in nonblank[:1] + nonblank[-1:]}
        edge_numbers += any(PAGE_NO.match(k) for k in edges)
    need = max(min_pages, min_share * len(pages))
    keys = {k for k, c in zone_keys.items() if c >= need and len(LETTERS.findall(k)) >= 3}
    return keys, edge_numbers >= need


def strip_page(text, keys, numbered):
    lines = text.splitlines()
    nonblank, zone = zone_index(lines)
    edges = set(nonblank[:1] + nonblank[-1:])
    kept, removed = [], []
    for i, l in enumerate(lines):
        k = line_key(l)
        if i in zone and (k in keys or (numbered and i in edges and PAGE_NO.match(k))):
            removed.append(l.strip())
        else:
            kept.append(l)
    return "\n".join(kept), removed


# ---------------------------------------------------------------- duplicates
_rng = np.random.default_rng(12345)
_P = np.uint64((1 << 61) - 1)
_A = _rng.integers(1, (1 << 61) - 1, NPERM, dtype=np.uint64)
_B = _rng.integers(0, (1 << 61) - 1, NPERM, dtype=np.uint64)


def shingles(text):
    toks = TOKEN_RE.findall(text.lower())
    return {zlib.crc32(" ".join(toks[i:i + SHINGLE]).encode()) for i in range(len(toks) - SHINGLE + 1)}


def minhash(sh):
    x = np.fromiter(sh, dtype=np.uint64, count=len(sh))
    sig = np.empty(NPERM, dtype=np.uint64)
    for j in range(0, len(x), 200_000):  # chunks keep memory flat on very long documents
        part = ((x[j:j + 200_000, None] * _A + _B) % _P).min(axis=0)
        sig = part if j == 0 else np.minimum(sig, part)
    return sig


def candidate_pairs(sigs):
    rows = NPERM // BANDS
    buckets = defaultdict(list)
    for doc, sig in sigs.items():
        for b in range(BANDS):
            buckets[(b, sig[b * rows:(b + 1) * rows].tobytes())].append(doc)
    pairs = set()
    for docs in buckets.values():
        for i in range(len(docs)):
            for j in range(i + 1, len(docs)):
                pairs.add(tuple(sorted((docs[i], docs[j]))))
    return pairs


def find_duplicates(texts, titles, dup_jaccard, dup_length_ratio):
    sh = {d: shingles(t) for d, t in texts.items()}
    sh = {d: s for d, s in sh.items() if len(s) >= MIN_WORDS}
    sigs = {d: minhash(s) for d, s in sh.items()}
    words = {d: len(TOKEN_RE.findall(texts[d].lower())) for d in texts}
    found = []
    for a, b in sorted(candidate_pairs(sigs)):
        inter = len(sh[a] & sh[b])
        jac = inter / len(sh[a] | sh[b])
        if jac >= 0.5:
            ratio = min(words[a], words[b]) / max(words[a], words[b], 1)
            found.append({"doc_a": a, "doc_b": b, "jaccard": round(jac, 4),
                          "containment": round(inter / min(len(sh[a]), len(sh[b])), 4),
                          "length_ratio": round(ratio, 4),
                          "kind": "duplicate" if jac >= dup_jaccard and ratio >= dup_length_ratio else "near"})
    parent = {}

    def root(x):
        while parent.get(x, x) != x:
            x = parent[x]
        return x
    for p in found:
        if p["kind"] == "duplicate":
            parent[root(p["doc_a"])] = root(p["doc_b"])
    groups = defaultdict(list)
    for d in {x for p in found if p["kind"] == "duplicate" for x in (p["doc_a"], p["doc_b"])}:
        groups[root(d)].append(d)
    keep_of = {}
    for members in groups.values():
        keep = min(members, key=lambda d: ("REDACTED" in titles.get(d, "").upper(), -words[d], d))
        for d in members:
            keep_of[d] = keep
    for p in found:
        p["kept"] = keep_of.get(p["doc_a"], "both") if p["kind"] == "duplicate" else "both"
        p["title_a"], p["title_b"] = titles.get(p["doc_a"], ""), titles.get(p["doc_b"], "")
    dropped = {d: k for d, k in keep_of.items() if d != k}  # dropped copy -> copy kept
    return found, dropped


# ---------------------------------------------------------------- main
def load_titles(master_csv, site):
    titles = {}
    if not master_csv or not os.path.exists(master_csv):
        return titles
    with open(master_csv, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if r.get("EPA ID") == site:
                titles[os.path.splitext(os.path.basename(r["path"]))[0]] = r.get("title", "")
    return titles


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site_out", required=True, help="one site's output root (holds <model>/text/)")
    ap.add_argument("--model", default="pymupdf")
    ap.add_argument("--site", default="")
    ap.add_argument("--master_csv", default="")
    ap.add_argument("--dup_jaccard", type=float, default=0.98)
    ap.add_argument("--dup_length_ratio", type=float, default=0.95,
                    help="shorter/longer word count a duplicate pair must reach")
    ap.add_argument("--strip_boilerplate", action="store_true",
                    help="remove running headers/footers and page numbers (off: pages are kept whole)")
    ap.add_argument("--expect_pairs", default="", help="known duplicate pairs to check, e.g. 'a:b,c:d'")
    args = ap.parse_args()

    src = os.path.join(args.site_out, args.model, "text")
    dst = os.path.join(args.site_out, args.model, "clean")
    os.makedirs(os.path.join(dst, "text"), exist_ok=True)
    titles = load_titles(args.master_csv, args.site)

    docs, bp_rows = {}, []
    lines_before = lines_removed = chars_before = chars_after = 0
    rep_before = rep_after = 0.0  # repeated-line ratio per document, weighted by characters as in the report
    for f in sorted(os.listdir(src)):
        if not f.endswith(".txt"):
            continue
        doc = f[:-4]
        header, pages = read_doc(os.path.join(src, f))
        keys, numbered = find_boilerplate(pages) if args.strip_boilerplate else (set(), False)
        cleaned, removed = [], Counter()
        for p in pages:
            # untouched when not stripping (re-joining splitlines() would turn form feeds into newlines)
            text, rem = strip_page(p, keys, numbered) if args.strip_boilerplate else (p, [])
            cleaned.append(text)
            removed.update(rem)
        n_lines = sum(1 for p in pages for l in p.splitlines() if l.strip())
        lines_before += n_lines
        lines_removed += sum(removed.values())
        chars_before += sum(map(len, pages))
        chars_after += sum(map(len, cleaned))
        rep_before += text_quality(pages)["repeated_line_ratio"] * sum(map(len, pages))
        # "after" over the original line count: removing non-repeated lines (page numbers) must not raise it
        n_after = sum(1 for p in cleaned for l in p.splitlines() if l.strip())
        rep_after += (text_quality(cleaned)["repeated_line_ratio"] * n_after / max(n_lines, 1)
                      * sum(map(len, pages)))
        for line, c in removed.most_common(10):
            bp_rows.append({"doc": doc, "line": line[:200], "times_removed": c, "doc_lines": n_lines})
        docs[doc] = (header, cleaned)

    found, dropped = find_duplicates({d: "\n".join(p) for d, (_, p) in docs.items()}, titles,
                                     args.dup_jaccard, args.dup_length_ratio)
    aliases = defaultdict(list)
    for d, k in sorted(dropped.items()):
        aliases[k].append(f"# Also filed as: {d} {titles.get(d, '')}".rstrip())
    for doc, (header, pages) in docs.items():
        out = os.path.join(dst, "text", doc + ".txt")
        if doc in dropped:
            if os.path.exists(out):
                os.remove(out)  # stale copy from an earlier run of this script
            continue
        write_doc(out, "\n".join([header.rstrip(), *aliases[doc]]), pages)

    fields = ["doc_a", "doc_b", "kind", "jaccard", "containment", "length_ratio", "kept", "title_a", "title_b"]
    with open(os.path.join(dst, "duplicates.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(sorted(found, key=lambda p: -p["jaccard"]))
    with open(os.path.join(dst, "boilerplate.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["doc", "line", "times_removed", "doc_lines"])
        w.writeheader()
        w.writerows(bp_rows)

    pair_set = {(p["doc_a"], p["doc_b"]) for p in found if p["kind"] == "duplicate"}
    expected = [tuple(sorted(x.split(":"))) for x in args.expect_pairs.split(",") if x]
    pages_dropped = sum(len(docs[d][1]) for d in dropped)
    summary = {
        "site": args.site, "model": args.model, "strip_boilerplate": args.strip_boilerplate,
        "dup_jaccard": args.dup_jaccard, "dup_length_ratio": args.dup_length_ratio, "docs": len(docs), "pages": sum(len(p) for _, p in docs.values()),
        "duplicate_pairs": len(pair_set), "near_pairs": sum(p["kind"] == "near" for p in found),
        "docs_dropped": len(dropped), "pages_dropped": pages_dropped, "dropped": dict(sorted(dropped.items())),
        "lines_before": lines_before, "lines_removed": lines_removed,
        "line_share_removed": lines_removed / max(lines_before, 1),
        "chars_before": chars_before, "chars_after": chars_after,
        "repeated_line_ratio_before": rep_before / max(chars_before, 1),
        "repeated_line_ratio_after": rep_after / max(chars_before, 1),
        "expected_pairs_found": {f"{a}:{b}": (a, b) in pair_set for a, b in expected},
    }
    with open(os.path.join(dst, "clean_summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "dropped"}, indent=1))


if __name__ == "__main__":
    main()
