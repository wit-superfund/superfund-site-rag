#!/usr/bin/env python3
"""Build an anonymous A/B review packet from rag_matrix_v3 answer CSVs.

Safe on a login node: standard library only, reads 8 small CSVs.

Writes to --out:
  blind_packet.md        what the reviewer reads (no arm-identifying fields)
  pages_to_extract.tsv   every retrieved file/page, with no arm information
  unblinding_key.json    DO NOT OPEN until scores are locked
"""
import argparse
import csv
import json
import os
import secrets
import sys

SITES = ["MTD980717565", "COD983778432"]  # Milltown, Summitville
SOURCE = "pdf"
QUESTION_IDS = {
    "mining_history",
    "responsible_companies",
    "human_health_harm",
    "public_cleanup_concerns",
    "cleanup_plan_changes",
}
COMPARISONS = {
    "embedding": ("I_pages", "L2"),
    "bm25": ("L2", "L3"),
    "verifier": ("L3", "L4"),
}
# NOT PRESENT and INSUFFICIENT_EVIDENCE would identify the strict arm on sight.
NO_ANSWER_VALUES = {"NOT PRESENT", "INSUFFICIENT_EVIDENCE"}
NO_ANSWER_MASK = "[NO ANSWER RELEASED]"


def answer_path(results, arm, site):
    return os.path.join(results, arm, f"answers_{site}_{SOURCE}.csv")


def load_rows(results, arm, site):
    with open(answer_path(results, arm, site), newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["source"] == SOURCE]
    found = [r["question_id"] for r in rows]
    if len(found) != len(set(found)) or set(found) != QUESTION_IDS:
        raise SystemExit(f"{arm}/{site}: unexpected question_ids {sorted(found)}")
    if {r["site_key"] for r in rows} != {site}:
        raise SystemExit(f"{arm}/{site}: site_key does not match the file name")
    return {r["question_id"]: r for r in rows}


def mask_answer(text):
    return NO_ANSWER_MASK if text.strip() in NO_ANSWER_VALUES else text


def render_output(label, row):
    sources = [s.strip() for s in row["retrieved_sources"].split("|") if s.strip()]
    lines = [f"### Output {label}", "", "Retrieved, in rank order:", ""]
    lines += [f"{i}. `{s}`" for i, s in enumerate(sources, 1)]
    lines += ["", "Answer:", "", "````text", mask_answer(row["released_answer"]), "````", ""]
    if row.get("evidence_quote", "").strip():
        lines += ["Evidence quote:", "", "````text", row["evidence_quote"], "````", ""]
    return lines


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    arms = sorted({arm for pair in COMPARISONS.values() for arm in pair})
    denied = [
        answer_path(args.results, arm, site)
        for arm in arms
        for site in SITES
        if not os.access(answer_path(args.results, arm, site), os.R_OK)
    ]
    if denied:
        sys.exit("Cannot read:\n  " + "\n  ".join(denied))

    data = {(arm, site): load_rows(args.results, arm, site) for arm in arms for site in SITES}

    rng = secrets.SystemRandom()
    items = [
        (comparison, site, qid)
        for comparison in COMPARISONS
        for site in SITES
        for qid in sorted(QUESTION_IDS)
    ]
    rng.shuffle(items)

    packet = ["# Blind A/B packet", ""]
    key = {}
    pages = set()
    for number, (comparison, site, qid) in enumerate(items, 1):
        arm_a, arm_b = rng.sample(COMPARISONS[comparison], 2)
        row_a, row_b = data[arm_a, site][qid], data[arm_b, site][qid]
        if row_a["question"] != row_b["question"]:
            sys.exit(f"Question text differs for {site}/{qid}")
        item_id = f"ITEM-{number:02d}"
        key[item_id] = {
            "comparison": comparison, "site_key": site, "source": SOURCE,
            "question_id": qid, "A": arm_a, "B": arm_b,
        }
        packet += [
            f"## {item_id}", "",
            f"**Site:** {row_a['site_name']}", "",
            f"**Question:** {row_a['question']}", "",
        ]
        packet += render_output("A", row_a) + render_output("B", row_b)
        for row in (row_a, row_b):
            for source in row["retrieved_sources"].split("|"):
                filename, _, page = source.strip().rpartition(":p")
                if filename:
                    pages.add((site, filename, int(page)))

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "blind_packet.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(packet))
    with open(os.path.join(args.out, "pages_to_extract.tsv"), "w", encoding="utf-8") as f:
        f.write("site_key\tfilename\tpage\n")
        f.writelines(f"{s}\t{n}\t{p}\n" for s, n, p in sorted(pages))
    with open(os.path.join(args.out, "unblinding_key.json"), "w", encoding="utf-8") as f:
        json.dump(key, f, indent=2)
    print(f"Wrote {len(items)} items and {len(pages)} unique pages to {args.out}")


if __name__ == "__main__":
    main()
