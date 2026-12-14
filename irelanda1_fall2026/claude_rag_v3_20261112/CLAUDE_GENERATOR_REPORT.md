# Claude generator over Qwen retrieval: Milltown and Summitville

**Status as of 2026-11-12: complete for Milltown and Summitville (PDF source, five questions per site, five independent repeats, 50 answers).**

This experiment keeps the `L2` retrieval exactly as it was (instructed Qwen3-Embedding-8B, dense, top 6) and replaces the answer model `gemma4-27b` with **Claude Opus 5.5** (`claude-opus-5-5`, adaptive thinking, effort `high`). Prompt, post-processing and verifier are unchanged. The goal was to find inconsistencies and issues, so each question was run five times. Predictions were written and checksum-locked before any Claude call (section 7).

## 1. Results at a glance

| Measure | `L2` Gemma (1 run) | `L2` + Claude (5 runs) |
|---|---|---|
| Answers released | 9 of 10 (1 wrong abstention) | **50 of 50** (0 abstentions) |
| Blinded-test errors fixed | — | Americas Mining Corporation error gone 5/5; Galactic → SCMCI parent stated 5/5; Milltown mining answered 5/5 with the upstream framing; risk presented as risk, not harm, in 9/10 health answers |
| Unsupported or wrong claims | 1 interpretation error, 1 overstated risk (blinded test) | **1 wrong date in ~175 claims** (run 4, Summitville plan) |
| Contradictions between runs | n/a | **1** (date of the Summitville plant redesign) |
| Questions where all 5 runs agree on core facts | n/a | 10 of 10 |
| Questions with identical cited-source sets in all 5 runs | n/a | 1 of 10 |
| Systematic regression vs Gemma | — | **Summitville public concerns:** EPA's response from the OU5 responsiveness summary was dropped in 5/5 runs |
| Answer length (median characters) | 329 | 621 (about 1.9× Gemma; 8/50 break the 1–3 sentence rule) |
| Verifiers (legacy and strict) | all valid | all 50 valid, **including the wrong date** |
| Cost and speed | local GPU | $1.73 for 50 calls; median 5.1 s per answer |

**Verdict.** On these 10 questions, Claude fixes every interpretation problem the blinded test attributed to the answer model, and its answers are much more complete. It also adds three new failure modes: over-caution when a chunk does not name the site, misreading a table whose columns OCR flattened, and wording and scope that drift from run to run. These are single-rater, unblinded judgments over 10 questions. Treat them as patterns and specific failures, not a general ranking.

## 2. Findings by question

Each row compares the `L2` Gemma answer with the five Claude runs. All claims were checked against the exact cited chunks (section 5).

| Site · question | Claude vs Gemma | What changed | Run-to-run variation |
|---|---|---|---|
| Milltown · mining history | **Better** | Gemma said `NOT PRESENT`. Claude answered in 5/5: mining began in Butte in 1864 (placer gold, Silver Bow Creek), then silver and copper, then zinc and manganese in the 1920s, and it says plainly that no mining happened at the reservoir itself | Low. Same facts; the dam's 1907 construction appears in 1/5 |
| Milltown · responsible companies | **Better** | Same ARCO → 1977 Anaconda merger link as Gemma. Adds that Northwestern is tied to the dam (Montana Power obtained it in 1929), not to mining | Low. Run 2 uses bullets |
| Milltown · human health | **Better, with scope drift** | 1981 discovery, 900 vs 50 µg/L, alternative water supply. 4/5 say no illnesses are documented | **Runs 1 and 4 add Eastside Road residents in Deer Lodge** (Clark Fork River OU, upstream). Runs 2, 3 and 5 leave them out. The thinking summaries show the model weighing this each time |
| Milltown · public concerns | **Better** | Bandman Flats and rail loading opposition, community push for dam removal, Opportunity Ponds, changed excavation timing, rail area moved onto the reservoir site | Low. 98% support figure in 2/5 |
| Milltown · plan changes | **Better** | Adds the April 2003 → May 2004 Revised Proposed Plan (modified 7A2) → December 15, 2004 ROD sequence, which every arm missed in the blinded test | **Moderate.** Full sequence 3/5; "4,029 comments" 3/5; the 1996 ice-scour driver 1/5 |
| Summitville · mining history | **Better** | 1870 placer gold, 1873 lode, 1875 open cuts, 1943–45 copper, 1950–84 sporadic production, 1984 open pit (5/5) | Low. **No run mentions the heap-leach operation, the 1986 pad leak or the 1992 abandonment, though those are in retrieved sources 5 and 6** |
| Summitville · responsible companies | **Better** | No Americas Mining Corporation ownership claim in any run. Galactic stated as SCMCI's parent 5/5. Adds the 1996/1998 settlements with earlier operators | **Wording on Asarco varies.** Runs 2 and 5 say AMC's plan funded "sites Asarco owned or operated, including Summitville" (two source sentences joined). Runs 2 and 4 add that the sources don't say what Asarco did there |
| Summitville · human health | **Better framing** | 5/5 open with "potential risks, not documented injuries", give the trespasser receptor, and say no sensitive subpopulations were identified | Low. Conejos County stigma and private wells in 5/5 |
| Summitville · public concerns | **Worse (regression)** | Gemma reported EPA's response from Source 2 (bigger impoundment capacity, mine-pool management). Claude **dropped it in 5/5**, because Source 2 never names Summitville and the prompt shows only the file name. It answered instead from the 1992–93 farmer concerns | **Inconsistent handling.** Run 1 silently ignores Source 2. Runs 2–5 add a disclaimer that it "does not name Summitville" |
| Summitville · plan changes | **Better, one error** | Adds the 1992 bankruptcy → December 1994 interim RODs → September 28, 2001 OU5 ROD, plus the 2003 ESD, and says the sources don't explain why the plant moved | **Contradiction:** run 4 dates the plant redesign to 2010–2011; runs 2 and 3 say 2008–2012. The chronology table's OCR separates dates from events, and 2008–2012 is correct. Runs 1 and 5 avoided giving a date |

## 3. Cross-cutting findings

**Inconsistencies across the five runs, ranked by importance:**

1. **One factual contradiction.** Run 4 puts the Summitville plant redesign in 2010–2011. The real span is 2008–2012; 2010–2011 belongs to the next row (Reynolds Adit). The cause is OCR: table 2-1 in `081199490.pdf` p. 19 comes out as one run of 23 dates followed by one run of events, so the model has to pair them by counting. Run 5's thinking shows it trying to do exactly that. Both verifiers accepted the wrong date.
2. **Scope drift on Milltown health.** Deer Lodge appears in 2 of 5 runs. This is the same operable-unit ambiguity the blinded test flagged for `I_pages`. Here the cited chronology covers the whole Milltown Reservoir/Clark Fork River site, so the claim is supported, but whether it belongs depends on the run.
3. **Content selection varies.** Only 1 of 10 questions had identical cited-source sets across all runs. Secondary facts appear in some runs and not others: the plan sequence 3/5, the 4,029 count 3/5, ice scour 1/5, the 98% figure 2/5.
4. **Format drift.** 14/50 answers use markdown bold or bullets, 8/50 break the 1–3 sentence rule, and most of the rest pack 2–4 clauses into each sentence. Median length is 1.9× Gemma's, which makes completeness comparisons unfair to Gemma.
5. **Citation granularity.** In 4/5 Milltown plan answers, the first sentence (April 2003, 4,029 comments, 88%) has no citation. Its facts come from Source 6, which is cited in the next sentence.

**No inconsistency in:** whether to answer or abstain (50/50 answered), refusals (0), server-side fallbacks (0), or `strip_cot` changes to the text (0).

**Over-caution is the new failure mode.** Claude takes prompt rule 3 ("focus on this site") literally. When a chunk does not name the site, it does not use the chunk, even when the file is plainly a Summitville ROD. Gemma used the chunk. The prompt shows only `[filename, p.N]`, and the document's title and site never reach the model.

**Retrieval wasted slots.** For Summitville public concerns, 5 of the 6 retrieved chunks are near-identical copies of the same 1994 "Community Participation" section, from five versions of the interim RODs (`081061083`, `081061084`, `081061085`, `081061086`, `082040505`). Only one chunk carried new information, and that is the one Claude declined to use.

**Source conflicts are noticed but hidden.** For Friedland's settlement, Source 5 says about $20 million in June 2001, while Source 6 says $27.75 million in December 2000; the sources also differ on "chairman" vs "President". Claude noted the conflict in 2 thinking summaries, then left it out of all 5 answers.

**The remaining gaps come from the prompt, not the model.** The heap-leach era, the 1926 gold find and the 1934 cyanide mill were all retrieved but did not fit in three sentences.

**Verifiers.** The legacy and strict verifiers marked all 50 answers valid (`all_citations_resolve`). They check citation syntax and range only, so they could not catch the one real error.

## 4. Comparisons and setup

| Item | Value |
|---|---|
| Sites | `MTD980717565` Milltown Reservoir Sediments, `COD983778432` Summitville Mine; PDF source, all pages |
| Questions | The 5 in `staging/rag_matrix_v3_20261025/questions_mining.tsv` |
| Retrieval | `L2`: instructed Qwen3-Embedding-8B, dense, `top_k=6`. Replayed from the pipeline's cached FAISS index (job `1516827`, A100 80 GB). All 10 questions returned the **same chunk set** as `L2`. 3 questions had near-tie order swaps (score difference ≤ 0.006), which were restored to `L2`'s recorded order, so every source number matches what Gemma saw |
| Prompt | `rag_march6.generate.build_prompt`, unchanged (rules 1–5, including "Be brief (1-3 sentences max)") |
| Generator | `claude-opus-5-5`, thinking `adaptive` (summarized display, recorded), effort `high`, `max_tokens` 16,000, server-side refusal fallback on (never used). Sampling parameters cannot be set on this model, so runs are not deterministic |
| Post-processing | `strip_cot` and `clean_answer`, as in `compare_rag.py` |
| Verifier | Legacy (the `L2` verifier) for disposition; strict reported for information |
| Repeats | 5 independent runs, no prompt caching |
| Baseline | `output/rag_matrix_v3_pdf_fallback/L2` (`gemma4-27b` key, which loads `gemma-4-31B-it`, greedy) |

## 5. Method

1. **Predictions first.** `PREDICTIONS_LOCKED.md` was written, set read-only and hashed before any Claude call. SHA-256 `5723ff9890884e09859d9df21924dd05b4a6a60d94d437658753ecf158756601`, 2026-11-12 18:01 UTC.
2. **Exact retrieval.** `replay_l2_retrieval.py` loads the `L2` FAISS index and the chunk store from the shared cache (read-only) and embeds each question with the same query profile. `align_to_l2_order.py` checks the chunk sets match `L2`, restores `L2`'s order and rebuilds each prompt with the pipeline's own `build_prompt`.
3. **Generation.** `run_claude_generation.py` uses a separate venv (`~/.venv_claude_rag`, `anthropic` 2.8.0) and runs as a CPU-only SLURM job: smoke test `1518105`, full run `1518282`. Each record stores the raw text, the thinking summary, request ID, served model, usage and stop reason.
4. **Post-processing and flags.** `postprocess_and_analyze.py` runs in `~/.venv_rag` (job `1518285`) using the pipeline's own `strip_cot`, legacy verifier and `citation_eval`. It writes `L2`-layout CSVs plus a regex fact matrix, an anchor check (numbers and names that are not in the cited chunk), consistency statistics and a side-by-side file.
5. **Manual review.** I read all 50 answers and checked every flagged claim, plus every claim that differed between runs, against the exact chunk text. Regex flags were treated as leads only. For example, the "AMC owned/operated" flag fired on runs 2 and 5, but reading them shows a paraphrase of the settlement, not the `L2` error.

**Limits.** One unblinded rater, 10 questions, and no second sample of Gemma, so Gemma's own run-to-run variation is unmeasured (it was greedy). Claude's answers are about 1.9× longer, which favours it on completeness. Claim support was checked against the retrieved chunks, not against the full documents.

## 6. Corrections to the blinded report

**The "very low" likelihood finding (blinded ITEM-13/15) is a chunking problem, not an answer-model error.** The retrieved chunk `082004302.pdf` p. 41 ends at character 2,399, just before the risk table's likelihood column, which is on p. 42. No answer model could have reported "very low" from what `L2` retrieved. Both Claude and Gemma gave the toxic effects without likelihood. Claude added a "potential risk" framing; Gemma did not.

## 7. Predictions vs results

Predictions were locked before the run (`PREDICTIONS_LOCKED.md`). Scoring: **10 correct, 2 partly correct, 3 wrong** out of 15 checkable predictions.

| # | Prediction | Result | Score |
|---|---|---|---|
| P1 | AMC ownership error absent in ≥4/5 runs | Absent 5/5; AMC tied to the 2009 settlement | ✅ |
| P2 | Galactic → SCMCI parent in ≥3/5 runs | 5/5 | ✅ |
| P3 | "Very low" qualifier or risk-not-harm framing in ≥3/5 runs | Framing 5/5; qualifier 0/5, because it was never in the chunk (section 6). My reasoning assumed it was | ✅ (premise wrong) |
| P4 | Risk separated from harm in ≥6/10 health answers | 9/10 | ✅ |
| P5 | Milltown mining answered in ≥3/5 runs, with upstream framing | 5/5 and 5/5. I was underconfident (medium-low) | ✅ |
| P6 | ≥95% of claims supported; no source number outside 1–6 | About 99% (1 wrong of about 175); none out of range | ✅ |
| P7 | Heap-leach era still missing in ≥4/5 runs, because of retrieval and the brevity cap | Missing 5/5 (only the 1984 open-pit start appears). **But the era was retrieved**, so the cause is the cap and the model's selection, not retrieval | ◐ |
| P8 | Plan-change reason kept ≥4/5; full 2003 → 2004 → ROD sequence in ≤1 run | Reason 5/5 ✅. Full sequence **3/5** ❌ | ◐ |
| C1 | At least one question flips between answer and abstain | **0 flips**; 50/50 answered | ❌ |
| C2 | Core facts agree on ≥8/10 questions | 10/10 | ✅ |
| C3 | No contradictions between runs | **1 contradiction** (2010–2011 vs 2008–2012) | ❌ |
| C4 | Length similar to Gemma (about 250–600 characters) | **Median 621, about 1.9×**; 8/50 over 3 sentences | ❌ |
| C5 | Zero refusals and zero fallbacks | 0 and 0 | ✅ |
| C6 | `strip_cot` changes ≤2 answers | 0 | ✅ |
| C7 | The legacy verifier marks every answer valid and catches nothing | 50/50 valid, including the wrong date | ✅ |

**Where my model of the system was wrong:**
- **Abstention.** I expected the model to hesitate on Milltown and flip between answering and abstaining. It answered every time. It turned site ambiguity into a caveat, not an abstention.
- **The failure mode I did not predict.** I did not anticipate over-caution about attribution (Summitville Source 2). That is the most important regression.
- **Length.** I assumed the 1–3 sentence rule would hold length near Gemma's. The model stayed within three sentences mostly by making each one longer.
- **Table errors.** I did not anticipate errors from OCR-flattened tables.
- **Where the gaps come from.** I blamed missing chronology partly on retrieval. The chunks were there; the brevity rule and redundant chunks were the real limits.

**My ranking of useful changes, revisited:** prompt changes (1) and semantic verification (2) are confirmed as most valuable. Multi-sample answering (3) is confirmed by the run-to-run variation. Retrieval breadth (4) should be reframed: the problem was **redundant near-duplicate chunks and chunk boundaries**, not `top_k`. Logging (5) is confirmed; the replay needed extra work because `file:page` is ambiguous.

## 8. Files

All files are in `claude_rag_v3_20261112/`:

| File | Purpose |
|---|---|
| `PREDICTIONS_LOCKED.md`, `.sha256` | Predictions locked before the run |
| `replay_l2_retrieval.py`, `.slurm` | Exact `L2` retrieval replay from the shared cache (job `1516827`) |
| `align_to_l2_order.py` | Chunk-set check, order alignment, prompt rebuild |
| `retrieval/L2_retrieved_chunks.json` | Exact chunks, scores and prompts for all 10 questions |
| `run_claude_generation.py`, `.slurm` | Claude generation; the key is read from `~/.config/anthropic/api_key` (mode 600) |
| `runs/run{1..5}/raw_*.jsonl` | Raw outputs, thinking summaries, request IDs, usage |
| `runs/run{1..5}/answers_*_pdf.csv` | `L2`-layout CSVs plus Claude columns (usable with `build_blind_packet.py`) |
| `postprocess_and_analyze.py` | Pipeline post-processing, verifiers, analysis |
| `analysis/side_by_side.md` | Gemma and all 5 Claude answers, with thinking, per question |
| `analysis/fact_matrix.tsv`, `consistency.tsv`, `anchor_flags.tsv` | Automated flags (leads for review, not verdicts) |
| `smoke/` | One-question smoke test |

Nothing outside this folder was modified. The shared cache, pipeline code and existing outputs were only read.

## 9. Issues found and how to address them

Ranked by expected impact.

| # | Issue | Evidence | How to address |
|---|---|---|---|
| 1 | **The model never learns which document or site a chunk comes from**, so a careful model refuses relevant chunks | Summitville public concerns: EPA's response dropped 5/5; Source 2 ignored or disclaimed | Put document metadata in each source header: `Source 2 [Summitville Mine OU5 ROD, Responsiveness Summary, 082004302.pdf p.90]`. Build it from the site JSON or the PDF title page. Change rule 3 to: "All sources come from this site's record. Use them unless a passage clearly concerns another site." |
| 2 | **The brevity rule drops required content and is broken anyway** | Heap-leach era 0/5; plan sequence 3/5; 8/50 over 3 sentences; answer length ranges from 424 to 829 characters | Replace "1–3 sentences" with a structured target, for example "up to 5 short sentences; for 'how did X change' questions give a dated sequence". Or allow a short answer plus up to 4 cited bullets. Remove the cap when comparing models, and score completeness separately |
| 3 | **No semantic verification** | The wrong 2010–2011 date passed both verifiers; the blinded AMC error also passed | Add a claim-level check: split the answer into cited claims and have a judge model (for example `claude-haiku-5-5` or `claude-sonnet-5-5`) decide whether each claim follows from its cited chunk. Flag or strip failures. It costs pennies per answer |
| 4 | **Non-deterministic generation** | Core facts stable, but citations, scope and secondary facts vary; no temperature control | For evaluation, run 3–5 samples and report agreement per question. For production, keep claims that appear in a majority of samples, or generate once and verify (issue 3). Record request IDs (already done) |
| 5 | **Near-duplicate chunks fill top-k** | 5/6 Summitville public-concern chunks are the same 1994 boilerplate | Deduplicate before top-k: drop chunks with high text overlap (for example MinHash or Jaccard > 0.8), or use MMR. Group the ROD variants (`08106108x`, `082040505`) as one document family |
| 6 | **Chunk boundaries split tables and key sentences** | Risk-likelihood column (p. 42) cut off; correction in section 6 | Chunk with overlap at table boundaries, or retrieve neighbouring chunks (expand ±1 chunk for the top hits). Consider layout-aware extraction (pdfplumber or Docling) for tables |
| 7 | **OCR-flattened tables** | Chronology table: 23 dates, then 23 events, wrongly paired in run 4 | Use table-aware extraction for chronology and risk tables, or at least keep line breaks and row order. Until then, add a prompt line: "If a table's columns are separated, do not pair dates and events unless the pairing is explicit." |
| 8 | **Operable-unit scope is ambiguous** | Deer Lodge in 2/5 Milltown health answers; the same issue appeared in the blinded test | Define scope in each question or the system prompt (for example "Milltown Reservoir Sediments OU, plus the Clark Fork River OU only when stated"). Ask the model to label out-of-scope facts, not silently include or drop them. The revised site-explicit questions (`ssha_fair_questions_20261029_v3`) already showed wording matters |
| 9 | **Source conflicts are silently resolved** | Friedland $20M vs $27.75M noted in thinking, absent from answers | Add the instruction: "If sources disagree on a fact, state both values with their citations." |
| 10 | **Retrieval provenance is not reproducible** | `file:page` matches 2–3 chunks in 9/10 rows; A100 replay swapped near-tie order in 3/10 questions | Log `chunk_index` (and a chunk hash) for every retrieved chunk, and log the GPU type. Store the exact prompt sent to the generator |
| 11 | **Markdown in answers** | 14/50 use bold or bullets | Either ask for plain text, or make sure the blind packet and CSV consumers render markdown the same way for both arms, so formatting doesn't reveal which arm is which |
| 12 | **`evidence_quote` field is unusable** (from the blinded test) | Still mismatched with cited passages | Left blank in these CSVs. Replace it with the text of the chunks actually cited, keyed by `chunk_index` |
| 13 | **Model naming** | `gemma4-27b` loads `gemma-4-31B-it` | Rename the key, or record the checkpoint in every manifest |

**Suggested next run:** apply fixes 1, 2, 5 and 8 (prompt metadata, structured length, deduplication, scope line). Then run both generators (Gemma and Claude) for 3 samples each across all five mining sites, and score them with a blind second rater using `build_blind_packet.py` and the claim-level judge from fix 3. The Claude part costs about $2 per run of 10 questions × 5 samples at the current prompt size.
