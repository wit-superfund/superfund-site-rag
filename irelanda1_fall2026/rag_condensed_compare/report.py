"""Combine compare_rag.py outputs into COMPARISON.md and a side-by-side grading sheet."""
import argparse
import csv
import glob
import os
from collections import defaultdict


def read(pattern):
    rows = []
    for p in sorted(glob.glob(pattern)):
        with open(p, newline="", encoding="utf-8") as f:
            rows += list(csv.DictReader(f))
    return rows


def mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def pct(xs):
    xs = list(xs)
    return 100.0 * sum(xs) / len(xs) if xs else 0.0


def truthy(v):
    return str(v).strip().lower() == "true"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output_dir", required=True)
    args = ap.parse_args()
    d = args.output_dir
    answers = read(os.path.join(d, "answers_*.csv"))
    timing = read(os.path.join(d, "timing_*.csv"))
    if not answers:
        raise SystemExit("no answers_*.csv found")
    sources = [s for s in ("pdf", "condensed") if any(r["source"] == s for r in answers)]
    label = {"pdf": "Original PDFs (pypdf)", "condensed": f"Condensed ({next((r['condenser'] for r in answers if r['source'] == 'condensed'), '')})"}
    sites = list(dict.fromkeys(r["site_key"] for r in answers))
    name = {r["site_key"]: r["site_name"] for r in answers}

    md = ["# RAG: original PDFs vs condensed text", ""]
    t0 = timing[0] if timing else {}
    md += [f"**Setup:** embeddings `{t0.get('embed_model', '')}`, LLM `{t0.get('llm_model', '')}`, "
           f"top-k {t0.get('top_k', '')}, chunks 2400/300 chars, first {t0.get('max_pages', '')} pages per document "
           f"(0 = all), GPU {t0.get('gpu', '')}. Same prompt, retrieval and citation check as `benchmark_rag.py`.", ""]

    # Speed
    md += ["## Speed", "",
           "| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for site in sites:
        for s in sources:
            t = next((r for r in timing if r["site_key"] == site and r["source"] == s), None)
            a = [r for r in answers if r["site_key"] == site and r["source"] == s]
            if not t:
                continue
            md.append(f"| {name[site]} | {label[s]} | {int(t['num_docs']):,} | {int(t['num_pages']):,} | "
                      f"{int(t['num_chunks']):,} | {float(t['extract_sec']):,.1f} | {float(t['embed_sec']):,.1f} | "
                      f"{mean(float(r['retrieval_ms']) for r in a):.1f} | {mean(float(r['gen_time_sec']) for r in a):.2f} |")
    md += ["", "Extract = getting text out (pypdf at index time vs reading the condensed .txt files). "
           "Model loading is excluded; embedding and LLM load times are in the timing CSVs.", ""]

    # Quality, in the Experiment 1 table's terms
    md += ["## Answer quality", "",
           "| Metric | " + " | ".join(label[s] for s in sources) + " |",
           "|---|" + "---:|" * len(sources)]
    by = {s: [r for r in answers if r["source"] == s] for s in sources}
    metrics = [
        ("Answers", lambda a: f"{len(a)}"),
        ("Citations verified", lambda a: f"{pct(truthy(r['citation_verified']) for r in a):.0f}%"),
        ("Answers with at least one citation", lambda a: f"{pct(int(r['num_citations']) > 0 for r in a):.0f}%"),
        ("NOT PRESENT", lambda a: f"{sum(truthy(r['not_present']) for r in a)}"),
        ("Avg answer length", lambda a: f"{mean(int(r['answer_chars']) for r in a):.0f} chars"),
        ("Max answer length", lambda a: f"{max(int(r['answer_chars']) for r in a)} chars"),
        ("Repetitions", lambda a: f"{sum(truthy(r['repetitive']) for r in a)}"),
    ]
    for m, fn in metrics:
        md.append(f"| {m} | " + " | ".join(fn(by[s]) for s in sources) + " |")
    md += ["", "Correctness is graded by hand, as in the earlier experiments: fill in `grading_sheet.csv` "
           "(Good / Partial / Weak / Wrong for each answer).", ""]

    # Retrieval overlap
    if len(sources) == 2:
        md += ["## Do both sources retrieve the same documents?", "",
               "| Site | Question | Shared docs in top-k | PDF-only docs | Condensed-only docs |", "|---|---|---:|---|---|"]
        for site in sites:
            qs = defaultdict(dict)
            for r in answers:
                if r["site_key"] == site:
                    qs[int(r["question_id"])][r["source"]] = {x.split(":p")[0] for x in r["retrieved_sources"].split(" | ") if x}
            for q in sorted(qs):
                p, c = qs[q].get("pdf", set()), qs[q].get("condensed", set())
                md.append(f"| {name[site]} | Q{q} | {len(p & c)} | {', '.join(sorted(p - c)) or '-'} | {', '.join(sorted(c - p)) or '-'} |")
        md.append("")

    # Answers side by side
    md += ["## Answers", ""]
    grading = []
    for site in sites:
        md += [f"### {name[site]} ({site})", ""]
        qids = sorted({int(r["question_id"]) for r in answers if r["site_key"] == site})
        for q in qids:
            rs = {r["source"]: r for r in answers if r["site_key"] == site and int(r["question_id"]) == q}
            first = next(iter(rs.values()))
            md += [f"**Q{q}. {first['question']}**", ""]
            g = {"site_key": site, "site_name": name[site], "question_id": q, "question": first["question"]}
            for s in sources:
                r = rs.get(s)
                if not r:
                    continue
                md += [f"*{label[s]}* ({r['gen_time_sec']} s, citations {'verified' if truthy(r['citation_verified']) else 'FAILED'}): "
                       + r["answer"].replace("\n", " "), "", f"<sub>Sources: {r['retrieved_sources']}</sub>", ""]
                g[f"{s}_answer"] = r["answer"]
                g[f"{s}_sources"] = r["retrieved_sources"]
                g[f"{s}_grade"] = ""
            g["better"] = ""
            g["notes"] = ""
            grading.append(g)

    with open(os.path.join(d, "COMPARISON.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(d, "grading_sheet.csv"), "w", newline="", encoding="utf-8") as f:
        keys = list(dict.fromkeys(k for g in grading for k in g))
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(grading)
    print("\n".join(md[:40]))
    print(f"\nwrote {d}/COMPARISON.md and grading_sheet.csv")


if __name__ == "__main__":
    main()
