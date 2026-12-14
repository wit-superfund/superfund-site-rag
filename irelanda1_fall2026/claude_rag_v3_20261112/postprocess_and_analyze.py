"""Post-process Claude raw outputs with the pipeline's own code, then analyse consistency.

Runs in the project venv (~/.venv_rag) so it can import rag_march6 and citation_eval unchanged.
For each run: apply strip_cot + clean_answer exactly as compare_rag.py does, apply the legacy
verifier (the L2 arm's verifier) and, for information, the strict contract verifier, and write
answers_<site>_pdf.csv in the L2 column layout plus Claude-specific columns.

Analysis outputs (analysis/):
  fact_matrix.tsv        regex fact/issue flags per question x run (+ the L2 Gemma baseline)
  anchor_flags.tsv       numbers/names in each cited sentence that are absent from the cited chunks
  consistency.tsv        per-question disposition, length, citation-set and wording agreement
  side_by_side.md        L2 Gemma answer + all Claude runs (+ thinking summaries) per question
"""
import csv
import glob
import itertools
import json
import os
import re
import statistics
import sys

ROOT = "/work/pi_larsonj_wit_edu/superfund/project/superfund"
STAGE = f"{ROOT}/staging/rag_matrix_v3_20261025"
sys.path.insert(0, STAGE)
sys.path.insert(0, ROOT)
HERE = os.path.dirname(os.path.abspath(__file__))

from rag_march6.generate import Answer, strip_cot  # noqa: E402
from rag_march6.retrieve import RetrievedChunk  # noqa: E402
from rag_march6.verify import verify_answer as legacy_verify_answer  # noqa: E402
from citation_eval import verify_text as contract_verify_text  # noqa: E402

csv.field_size_limit(10**9)
L2_DIR = f"{ROOT}/output/rag_matrix_v3_pdf_fallback/L2"
ANALYSIS = os.path.join(HERE, "analysis")


def clean_answer(text):  # verbatim from compare_rag.py:227
    return re.sub(r"^\s*thought\s*\n", "", text).strip()


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


# (site, question_id) -> list of (label, regex). Flags are a first pass for the manual review.
FACTS = {
    ("MTD980717565", "mining_history"): [
        ("1864", r"1864"), ("gold", r"\bgold"), ("silver", r"silver"), ("copper", r"copper"),
        ("upstream/Butte framing", r"upstream|butte|silver bow|upper clark fork")],
    ("MTD980717565", "responsible_companies"): [
        ("ARCO", r"atlantic richfield|\barco\b"), ("NorthWestern", r"northwestern"),
        ("Anaconda", r"anaconda"), ("merger link", r"merg"), ("BP", r"\bbp\b")],
    ("MTD980717565", "human_health_harm"): [
        ("900 ug/L", r"\b900\b"), ("potable/drinking", r"potable|drinking"),
        ("risk-vs-harm distinguished", r"(not|no)\b.{0,80}(document|report|record|identif).{0,80}(illness|disease|health (effect|outcome|impact)|injur|harm|cases)|rather than (actual|documented|observed)|potential (risk|exposure)|risks?,? not (actual|documented)"),
        ("says 'documented harm' as fact", r"documented harm (include|is|was|were)")],
    ("MTD980717565", "public_cleanup_concerns"): [
        ("Bandman Flats", r"bandman"), ("rail loading", r"rail"), ("Opportunity Ponds", r"opportunity")],
    ("MTD980717565", "cleanup_plan_changes"): [
        ("4,029 comments", r"4,?029"), ("ARCO proposal", r"atlantic richfield|\barco\b"),
        ("2003", r"2003"), ("2004", r"2004"), ("ROD", r"record of decision|\brod\b"),
        ("full 2003->2004->ROD sequence", r"2003(?=.*2004)(?=.*(record of decision|\brod\b))")],
    ("COD983778432", "mining_history"): [
        ("1870s", r"187\d"), ("gold", r"\bgold"), ("silver/copper", r"silver|copper"),
        ("heap-leach era (1984-92)", r"heap.?leach|198[4-9]|199[0-2]|cyanide")],
    ("COD983778432", "responsible_companies"): [
        ("SCMCI", r"scmci|summitville consolidated"), ("Galactic", r"galactic"),
        ("Galactic parent of SCMCI", r"galactic.{0,120}parent|parent.{0,120}galactic"),
        ("Asarco/AMC mentioned", r"asarco|americas mining"),
        ("AMC owned/operated ERROR", r"americas mining.{0,150}(owned|operated|owner|operator)")],
    ("COD983778432", "human_health_harm"): [
        ("trespasser", r"trespasser"), ("lethality", r"lethal"),
        ("'very low' likelihood", r"very low|low (likelihood|probability)|unlikely"),
        ("private wells", r"well"),
        ("risk-vs-harm distinguished", r"(not|no)\b.{0,80}(document|report|record|identif).{0,80}(illness|disease|health (effect|outcome|impact)|injur|harm|cases)|rather than (actual|documented|observed)|potential (risk|exposure)|risks?,? not (actual|documented)")],
    ("COD983778432", "public_cleanup_concerns"): [
        ("mine pool", r"mine\s*pool"), ("impoundment capacity", r"impoundment|capacity"),
        ("ROD-era comments (1994)", r"1994"), ("ESD-era comments (2004)", r"2004")],
    ("COD983778432", "cleanup_plan_changes"): [
        ("ESD", r"explanation of significant differences|\besd\b"), ("2003", r"2003"),
        ("funding", r"fund"), ("2001 site-wide ROD", r"2001|september 28")],
}

CITE_RE = re.compile(r"\[(?:Source|Sources)\s*([^\]]+)\]", re.I)


def cited_indices(sentence):
    out = set()
    for grp in CITE_RE.findall(sentence):
        out.update(int(n) for n in re.findall(r"\d+", grp))
    return out


def split_sentences(text):
    return [s for s in re.split(r"(?<=[.!?\]])\s+(?=[A-Z])", text) if s.strip()]


ANCHOR_RE = re.compile(r"\b\d[\d,.]*\d\b|\b\d\b|(?:[A-Z][a-zA-Z&'.-]+(?:\s+(?:of|and|the|de)?\s*[A-Z][a-zA-Z&'.-]+)+)")
STOP_ANCHORS = {"Source", "Sources", "The", "EPA", "Superfund", "NOT PRESENT"}


def anchor_check(text, chunks):
    """Numbers and multi-word proper names in each cited sentence must appear in a cited chunk."""
    flags = []
    for sent in split_sentences(text):
        idx = cited_indices(sent)
        body = CITE_RE.sub("", sent)
        bad_idx = [i for i in idx if not 1 <= i <= len(chunks)]
        if bad_idx:
            flags.append((sent, f"source out of range {bad_idx}", ""))
        cited_text = norm(" ".join(chunks[i - 1]["text"] for i in idx if 1 <= i <= len(chunks)))
        all_text = norm(" ".join(c["text"] for c in chunks))
        for a in set(ANCHOR_RE.findall(body)):
            if a in STOP_ANCHORS or len(a) < 2:
                continue
            na = norm(a).rstrip(".,")
            if na.replace(",", "") in {"1", "2", "3", "4", "5", "6"}:
                continue
            if not idx:
                where = "in retrieved" if na in all_text else "NOT in any retrieved chunk"
                flags.append((sent, f"uncited sentence anchor '{a}'", where))
            elif na not in cited_text and na.replace(",", "") not in cited_text.replace(",", ""):
                where = "in other retrieved chunk" if na in all_text else "NOT in any retrieved chunk"
                flags.append((sent, f"anchor '{a}' not in cited chunk(s) {sorted(idx)}", where))
    return flags


def jaccard(a, b):
    wa, wb = set(re.findall(r"[a-z0-9]+", a.lower())), set(re.findall(r"[a-z0-9]+", b.lower()))
    return len(wa & wb) / max(1, len(wa | wb))


def main():
    data = json.load(open(os.path.join(HERE, "retrieval", "L2_retrieved_chunks.json")))
    os.makedirs(ANALYSIS, exist_ok=True)
    run_dirs = sorted(glob.glob(os.path.join(HERE, "runs", "run*")), key=lambda p: int(p.rsplit("run", 1)[1]))
    l2 = {}
    for site in data["sites"]:
        for r in csv.DictReader(open(f"{L2_DIR}/answers_{site}_pdf.csv")):
            l2[(site, r["question_id"])] = r
    results = {}  # (site, qid) -> {run: row}
    for rd in run_dirs:
        run = int(rd.rsplit("run", 1)[1])
        for site, s in data["sites"].items():
            raw_path = os.path.join(rd, f"raw_{site}.jsonl")
            if not os.path.exists(raw_path):
                continue
            recs = {json.loads(l)["question_id"]: json.loads(l) for l in open(raw_path)}
            rows = []
            for q in s["questions"]:
                rec = recs.get(q["question_id"])
                if rec is None:
                    continue
                base = l2[(site, q["question_id"])]
                chunks = [RetrievedChunk(text=c["text"], pdf_filename=c["pdf_filename"], page=c["page"],
                                         epa_url=c["epa_url"], score=c["score"]) for c in q["chunks"]]
                raw = rec.get("raw_response") or ""
                stripped = strip_cot(raw)
                text = clean_answer(stripped)
                legacy = legacy_verify_answer(Answer(text=stripped, evidence_quote="", evidence_source="",
                                                     raw_response=raw), chunks)
                strict = contract_verify_text(text, chunks, mode="strict")
                is_abst = text == "NOT PRESENT"
                disp = "error" if rec.get("error") else ("abstained" if is_abst else
                                                          ("accepted" if legacy.is_valid else "flagged"))
                row = {k: base[k] for k in base}  # L2 layout, then overwrite generator-specific fields
                row.update({
                    "llm_model": rec.get("served_model") or rec["model_requested"],
                    "raw_response": raw, "answer": text, "released_answer": text,
                    "answer_disposition": disp,
                    "citation_status": "legacy_valid" if legacy.is_valid else "legacy_invalid",
                    "citation_verified": legacy.is_valid,
                    "num_citations": len(legacy.verified_sources) + len(legacy.failed_citations),
                    "failed_citations": "; ".join(legacy.failed_citations),
                    "citation_parse_issues": "", "citation_reason_codes": "",
                    "not_present": is_abst, "answer_chars": len(text),
                    "gen_time_sec": rec.get("latency_sec", ""), "retrieval_ms": "", "verification_ms": "",
                    "question_total_sec": "",
                    "retrieved_scores": " | ".join(f"{c['score']:.3f}" for c in q["chunks"]),
                    "evidence_quote": "",  # deliberately blank: the field was shown to be unusable
                    # Claude-specific columns
                    "run": run, "request_id": rec.get("request_id"), "stop_reason": rec.get("stop_reason"),
                    "fallback_used": rec.get("fallback_used"), "effort": rec.get("effort"),
                    "input_tokens": (rec.get("usage") or {}).get("input_tokens"),
                    "output_tokens": (rec.get("usage") or {}).get("output_tokens"),
                    "strip_cot_changed_text": norm(text) != norm(raw),
                    "strict_status": strict.status, "strict_valid": strict.is_valid,
                    "strict_reason_codes": "; ".join(strict.reason_codes),
                    "thinking_summary": rec.get("thinking_summary", ""), "error": rec.get("error"),
                    "retrieved_chunk_ranks_exact": "replayed L2 top-6 (see retrieval/L2_retrieved_chunks.json)",
                })
                rows.append(row)
                results.setdefault((site, q["question_id"]), {})[run] = (row, q)
            with open(os.path.join(rd, f"answers_{site}_pdf.csv"), "w", newline="") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)

    runs = sorted({r for v in results.values() for r in v})
    # fact matrix
    with open(os.path.join(ANALYSIS, "fact_matrix.tsv"), "w") as f:
        f.write("site\tquestion_id\tflag\tL2_gemma\t" + "\t".join(f"run{r}" for r in runs) + "\tclaude_hits\n")
        for (site, qid), labels in FACTS.items():
            for label, rx in labels:
                g = int(bool(re.search(rx, l2[(site, qid)]["released_answer"], re.I | re.S)))
                hits = [int(bool(re.search(rx, results[(site, qid)][r][0]["answer"], re.I | re.S)))
                        if r in results.get((site, qid), {}) else "" for r in runs]
                f.write(f"{site}\t{qid}\t{label}\t{g}\t" + "\t".join(map(str, hits)) +
                        f"\t{sum(h for h in hits if h != '')}/{len([h for h in hits if h != ''])}\n")
    # anchor flags
    with open(os.path.join(ANALYSIS, "anchor_flags.tsv"), "w") as f:
        f.write("site\tquestion_id\trun\tflag\twhere\tsentence\n")
        for (site, qid), byrun in sorted(results.items()):
            for r, (row, q) in sorted(byrun.items()):
                for sent, flag, where in anchor_check(row["answer"], q["chunks"]):
                    f.write(f"{site}\t{qid}\t{r}\t{flag}\t{where}\t{sent}\n")
    # consistency
    with open(os.path.join(ANALYSIS, "consistency.tsv"), "w") as f:
        f.write("site\tquestion_id\tdispositions\tchars_min\tchars_median\tchars_max\tL2_chars\t"
                "cited_source_sets\tidentical_cited_sets\tmean_pairwise_jaccard\tmin_pairwise_jaccard\t"
                "strip_cot_changed\tstrict_invalid\tfallbacks\tstop_reasons\n")
        for (site, qid), byrun in sorted(results.items()):
            rows = [byrun[r][0] for r in sorted(byrun)]
            ans = [x["answer"] for x in rows]
            sets = [tuple(sorted(cited_indices(a))) for a in ans]
            pj = [jaccard(a, b) for a, b in itertools.combinations(ans, 2)] or [1.0]
            lens = [len(a) for a in ans]
            f.write("\t".join(map(str, [
                site, qid, ",".join(x["answer_disposition"] for x in rows), min(lens),
                int(statistics.median(lens)), max(lens), len(l2[(site, qid)]["released_answer"]),
                " ".join("{" + ",".join(map(str, s)) + "}" for s in sets), len(set(sets)) == 1,
                f"{statistics.mean(pj):.2f}", f"{min(pj):.2f}",
                sum(bool(x["strip_cot_changed_text"]) for x in rows),
                sum(not x["strict_valid"] for x in rows), sum(bool(x["fallback_used"]) for x in rows),
                ",".join(str(x["stop_reason"]) for x in rows)])) + "\n")
    # side by side
    with open(os.path.join(ANALYSIS, "side_by_side.md"), "w") as f:
        f.write("# Side-by-side answers: L2 Gemma vs Claude Opus 5.5 runs\n\n")
        for (site, qid), byrun in sorted(results.items()):
            q = next(iter(byrun.values()))[1]
            f.write(f"## {data['sites'][site]['site_name']} — `{qid}`\n\n**Q:** {q['question']}\n\n")
            f.write("**Retrieved (exact L2 top-6):** " + "; ".join(
                f"S{c['rank']} {c['pdf_filename']}:p{c['page']}" for c in q["chunks"]) + "\n\n")
            f.write(f"**L2 Gemma:** {l2[(site, qid)]['released_answer']}\n\n")
            for r in sorted(byrun):
                row = byrun[r][0]
                f.write(f"**Claude run {r}** [{row['answer_disposition']}, {row['answer_chars']} chars"
                        f"{', strip_cot CHANGED' if row['strip_cot_changed_text'] else ''}]: {row['answer']}\n\n")
                if row["strip_cot_changed_text"]:
                    f.write(f"> raw: {row['raw_response']}\n\n")
                if row["thinking_summary"]:
                    t = row["thinking_summary"].replace("\n", " ")
                    f.write(f"<details><summary>thinking summary</summary>\n\n{t}\n\n</details>\n\n")
    print("analysis written to", ANALYSIS)


if __name__ == "__main__":
    main()
