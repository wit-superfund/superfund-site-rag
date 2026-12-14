# Predictions before the Claude generator run (locked)

**Written 2026-11-12, before any Claude call was made.** After writing, this file is made read-only and its SHA-256 recorded in `PREDICTIONS_LOCKED.sha256`. The final report scores each prediction against the results.

## Experiment being predicted

- Retrieval: the exact `L2` top-6 chunks (instructed Qwen3-Embedding-8B, dense), replayed from the pipeline's own FAISS cache.
- Generator: `claude-opus-5-5`, adaptive thinking, effort `high`, the unchanged `build_prompt` from `rag_march6/generate.py`, and the same `strip_cot` and `clean_answer` post-processing.
- Scope: Milltown (`MTD980717565`) and Summitville (`COD983778432`), PDF source, the 5 questions in `questions_mining.tsv`. That is 10 questions × 5 independent repeats = 50 answers.
- Baseline: `L2` with `gemma4-27b` (actually the `gemma-4-31B-it` checkpoint), greedy decoding.

## Issues from the blinded test this should address

| # | Blinded-test issue (L2 / Gemma) | Prediction for Claude | Confidence |
|---|---|---|---|
| P1 | Summitville companies: claims Americas Mining Corporation "owned or operated" the site | The AMC ownership error is absent in **≥4 of 5** runs. If AMC is mentioned, it is tied to the Asarco bankruptcy settlement, not ownership | High |
| P2 | Summitville companies: Galactic → SCMCI parent link omitted | Galactic is named as SCMCI's parent in **≥3 of 5** runs (the link is in retrieved chunk `081199490.pdf:p23`) | Medium |
| P3 | Summitville health: "acute lethality" without the risk table's "very low" likelihood | The likelihood qualifier or an explicit "risk, not observed harm" framing appears in **≥3 of 5** runs | Medium |
| P4 | Health answers present risk as "documented harm" (both sites) | In **≥6 of 10** health answers (2 sites × 5 runs), Claude separates assessed risk or exceedances from documented health outcomes | Medium |
| P5 | Milltown mining history: L2 says NOT PRESENT although retrieved chunks give 1864 gold at Silver Bow Creek, then silver and copper | Claude answers instead of abstaining in **≥3 of 5** runs, and flags that the mining was upstream in the Butte area | Medium-low (prompt rule 3 says to focus on this site, which pushes toward abstaining) |
| P6 | Citations were 44/44 supported | ≥95% of Claude's factual claims are supported by the cited chunk, and no answer cites a Source number outside 1–6 | High |
| P7 | No arm mentions the 1984–92 SCMCI heap-leach era in Summitville mining history | Still missing in **≥4 of 5** runs, because L2's mining-history retrieval does not centre on that era and the prompt caps answers at 1–3 sentences. Retrieval and prompt are the limit, not the model | Medium |
| P8 | Milltown plan change: L2 gave the reason (4,029 comments + ARCO proposal) but not the full April 2003 → May 2004 → ROD sequence | The reason is kept in ≥4 of 5 runs. The full three-step sequence appears in ≤1 run | Medium |

## Consistency across the 5 repeats (no greedy decoding is possible)

| # | Prediction | Confidence |
|---|---|---|
| C1 | At least 1 of 10 questions flips between answering and abstaining across runs. Milltown mining history is the most likely | Medium |
| C2 | On ≥8 of 10 questions, the core facts (dates, company names, main contaminant or pathway) agree across all 5 runs. Variation is mostly in which secondary facts get included | Medium-high |
| C3 | No two runs contradict each other on a fact (for example different dates or a different company role) | Medium |
| C4 | Answers are similar in length to Gemma's (1–3 sentences, roughly 250–600 characters), because the prompt caps length | Medium |
| C5 | Zero refusals and zero server-side fallbacks to another model | High |
| C6 | `strip_cot` (written for Gemma and Qwen) changes the text of ≤2 of 50 Claude answers, but any change it makes is a silent pipeline bug worth flagging | Medium |
| C7 | The legacy verifier marks every non-abstaining answer valid, so it detects none of the interpretation issues above | High |

## Pre-run findings (already found while setting up)

- **F0a. `retrieved_sources` is not a unique chunk ID.** In 9 of 10 L2 rows, at least one `file:page` tag matches 2–3 different cached chunks (`chunk_doc` labels every chunk by its starting page). Reviews that rebuild chunks from `file:page` can examine the wrong text. The CSV should log `chunk_index`.
- **F0b. Model naming.** The `gemma4-27b` key in `benchmark_rag.py` loads `gemma-4-31B-it`.

## Changes I expect to be most useful after this run (predicted ranking)

1. **Prompt changes, worth more than the generator swap.** Lift the 1–3 sentence cap so chronology and concern→response pairs fit. Tell the model that when evidence concerns the broader site area (for example upstream source areas), it should say so instead of answering NOT PRESENT. Tell it to separate assessed risk from documented harm.
2. **Semantic claim verification.** A cheap LLM judge (for example Haiku or Sonnet) checks that each cited claim follows from its chunk. The current verifiers check only syntax, so they cannot catch the AMC-type error.
3. **Answer several samples and reconcile.** Claude is not deterministic, so run 3–5 samples and report agreement, or keep only facts that appear in a majority of runs.
4. **Retrieval breadth.** Raise `top_k` from 6 to 10–12, or add question-type query expansion, so missing chronology (the heap-leach era, the full plan sequence) is in context. A stronger model cannot cite what was not retrieved.
5. **Logging.** Log `chunk_index` per retrieved chunk, drop or fix `evidence_quote`, and record the generator's request ID and served model.
