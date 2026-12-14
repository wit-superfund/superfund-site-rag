# Blinded RAG comparison: Milltown and Summitville

**Status as of 2026-11-09: complete for Milltown and Summitville (PDF source, five questions per site, three comparisons, 30 A/B items).**

## 1. Results at a glance

| Comparison | Arms | Better evidence | More accurate | More complete | Verdict |
|---|---|---|---|---|---|
| E5-Mistral vs Qwen | `I_pages` vs `L2` | `L2` 9, `I_pages` 0, tie 1 | `L2` 7, `I_pages` 0, tie 3 | `L2` 7, `I_pages` 0, tie 3 | **Qwen clearly better** |
| Qwen vs Qwen + BM25 | `L2` vs `L3` | `L2` 4, `L3` 1, tie 5 | `L2` 3, `L3` 4, tie 3 | `L2` 4, `L3` 3, tie 3 | **Mixed, no clear winner** |
| Hybrid without vs with strict verification | `L3` vs `L4` | tie 10 | tie 10 | tie 10 | **No visible effect** |

Counts are items out of 10. They use the corrected scores (section 6). The locked blind scores differ only in the Qwen vs Qwen + BM25 accuracy and completeness counts.

With 10 rows per comparison and one scorer, these results describe patterns and specific failures. They do not establish a general ranking.

## 2. Findings by comparison

### E5-Mistral (`I_pages`) vs Qwen (`L2`)

- **Retrieval is the main difference.** For 6 of 10 questions, `I_pages` retrieved mostly Five-Year Review interview appendices and none of the decision documents. Every one of its 6 abstentions followed such a retrieval failure. The abstentions were appropriate given what was retrieved, but the answers existed elsewhere in the corpus.
  - Milltown pages retrieved: `08100010818.pdf` pp. 93–123 and `08100020231.pdf` pp. 65–78.
  - Summitville pages retrieved: `08100008703.pdf` p. 53, `081828384.pdf` pp. 52–68 and `08100017901.pdf` p. 63.
- **`I_pages` pulled in the wrong place.** For Milltown it retrieved interviews about Deer Lodge and Arrowstone Park, which are in the Clark Fork River operable unit, roughly 100 river miles upstream of the reservoir. This is a geographic retrieval error, though no answer repeated it.
- **`L2` introduced the comparison's two content errors:**
  - **Company relationship (ITEM-19, ITEM-27):** `L2` says Asarco's parent, Americas Mining Corporation, "owned or operated the site". The source (`081199490.pdf` p. 24) only says Asarco's 2009 bankruptcy settlement funded remediation at Summitville among other sites. The same answer also omits that Galactic Resources was SCMCI's parent company.
  - **Overstated risk (ITEM-13, ITEM-15):** `L2` lists "acute lethality" for on-site trespassers without the risk table's likelihood rating, which is "very low" for most entries.
- **Confound:** `L2` also adds a query instruction, so this comparison cannot separate the embedding model from the instruction.

### Qwen (`L2`) vs Qwen + BM25 (`L3`)

Adding BM25 helped some questions and hurt others:

| Where `L3` was better | Where `L2` was better |
|---|---|
| Corrected the Americas Mining Corporation error and stated the Galactic → SCMCI parent relationship (ITEM-27) | Linked ARCO to the Anaconda Company through their 1977 merger; `L3` named ARCO and NorthWestern without explaining the link to mining (ITEM-24) |
| Added the September 28, 2001 site-wide ROD to the Summitville plan-change chronology (ITEM-04) | Matched specific Milltown public concerns to EPA responses (Bandman Flats repository, rail loading area); `L3` relied partly on interview comments (ITEM-08) |
| Included EPA's commitment to re-evaluate Terrace Reservoir and Alamosa River sediments (ITEM-05) | Explained why the Milltown plan changed (4,029 comments plus an Atlantic Richfield proposal); `L3` described the 2004 preferred alternative but not the reason (ITEM-03) |
| | Stated the exposure pathway, ingestion of groundwater in the Milltown/Bonner area (ITEM-30) |

### Hybrid (`L3`) vs hybrid with strict verification (`L4`)

- **The two arms produced the same outputs.** Retrieval was identical for all 10 rows. Raw model output was identical for 9 rows, and the tenth differs by one word ("would" vs "will") despite greedy decoding. That points to small run-to-run differences in generation, not an effect of the verifier.
- **The strict verifier rejected nothing.** It marked all 9 non-abstaining `L4` answers `verified` and passed the one exact `NOT PRESENT` as an abstention.
- **The test was weak.** The verifier only checks citation syntax and provenance, and every `L3`/`L4` claim in this sample was supported by the retrieved text, so there was little for it to catch.
- **One relevant counterfactual from outside this pair:** `I_pages` gave a mixed abstention for the Milltown public-concerns question, part answer and part `[NOT PRESENT]` (ITEM-09). Strict mode rejects mixed abstentions, so it would likely have suppressed that answer, even though the answered part was supported.

## 3. Cross-cutting findings

**Citation support is high across all arms.** I checked 44 claims against the exact chunks they cited, rebuilt from the pipeline's own chunking code. All 44 were found in the cited chunks. The errors are in how evidence was interpreted and which evidence was retrieved, not in fabricated citations. In one case (ITEM-19) a claim cited two chunks but only one held the information.

**Abstentions:**

| Arm | Abstentions | Appropriate given retrieval? | Retrieval contained the answer? |
|---|---|---|---|
| `I_pages` | 6 | Yes, all 6 | No, retrieval failed each time |
| `L2` | 1 (Milltown mining history) | No | Yes |
| `L3` | 1 (Milltown mining history) | No | Yes |
| `L4` | 1 (Milltown mining history) | No | Yes |

The Milltown mining abstention is the clearest over-abstention. The retrieved chunks state that gold was discovered in Silver Bow Creek in 1864, followed by silver and then copper mining. A likely cause is geographic: the mining took place upstream near Butte, not at the reservoir, so "mining at the site" is ambiguous. A good answer would say so rather than abstain.

**Missing chronology:**
- No Summitville mining-history answer from any arm mentions the 1984–1992 SCMCI open-pit cyanide heap-leach operation. That operation caused the Superfund listing and appears in the retrieved site-chronology chunks.
- No Milltown plan-change answer gives the full sequence: Original Proposed Plan (April 2003), Revised Proposed Plan (May 2004), then Record of Decision.
- Summitville public-concern answers cover either the 1994 ROD comments or the 2004 ESD comments, never both.

**Geographic ambiguity:**
- Milltown answers combine the reservoir operable unit (MRSOU) with the upstream Butte and Anaconda source areas without saying so.
- `I_pages` retrieval pulled material from a different operable unit (Deer Lodge and Arrowstone Park).

**Company relationships:**
- One incorrect relationship, from `L2` (Americas Mining Corporation; ITEM-19 and ITEM-27).
- One omitted relationship, in `L3`/`L4` (no ARCO–Anaconda link; ITEM-24 and ITEM-26).
- NorthWestern was consistently described as "the facility owner", which matches the ROD.

**Contradictions:** none found, either within an answer or between arms on the same question.

**Harm vs risk:** the Milltown and Summitville health answers describe exposure pathways and risk assessments as "documented harm". The documents mostly record exceedances and risks, not health outcomes.

**`evidence_quote` is unusable.** This CSV field joins truncated openings of three chunks and does not match the passages the answer cites. It should not be used for evaluation.

## 4. Comparisons and setup

All arms use site IDs `MTD980717565` (Milltown Reservoir Sediments) and `COD983778432` (Summitville Mine), source `pdf`, and all pages. Rows were matched on `site_key`, `source` and `question_id`. The arm pairs match the "clean evaluation comparisons" in `docs/mining_experiment_registry.md`.

| Comparison | Arm 1 | Arm 2 | What changes |
|---|---|---|---|
| E5-Mistral vs Qwen | `I_pages` | `L2` | Embedding model **and** query instruction |
| Qwen vs Qwen + BM25 | `L2` | `L3` | Dense vs hybrid (RRF) retrieval |
| Hybrid without vs with strict verification | `L3` | `L4` | Legacy vs strict verifier |

Shared settings: `gemma4-27b`, greedy decoding, chunk size 2,400 with 300 overlap, `candidate_k=30`, `top_k=6`, `rrf_k=60`.

The manifests, `compare_rag.py` and `questions_mining.tsv` hashes all match. The answer CSVs report no extraction fallbacks and no failed pages.

Questions: `mining_history`, `responsible_companies`, `human_health_harm`, `public_cleanup_concerns`, `cleanup_plan_changes`. The full text is in `staging/rag_matrix_v3_20261025/questions_mining.tsv`.

## 5. Method

1. **Blinding.** `build_blind_packet.py` shuffled the 30 items, randomised A/B within each item and hid comparison names. The reviewer saw only the site, question, ranked retrieved `file:page` list, released answer and `evidence_quote`. `NOT PRESENT` and `INSUFFICIENT_EVIDENCE` were both shown as `[NO ANSWER RELEASED]`.
2. **Source text.** SLURM job `66977927` (CPU only, 4 minutes) extracted per-page text from all 47 site PDFs with `pypdf`, the pipeline's primary extractor.
3. **Scoring.** Each claim was checked against its cited text, and every abstention was checked against the retrieved text for an available answer. Scores were then locked: `packet/blind_scores_LOCKED.tsv`, read-only, SHA-256 `2d43a96d47abd1f4b6143c21c30b9faa9d2158729c17ed9cf37c0bb1fa2633fd`.
4. **Unblinding.** The key was opened only after locking. `raw_response`, `answer_disposition` and `citation_status` were then checked for every withheld answer.

**Limits of the blinding:**
- 10 of 30 items showed identical outputs on both sides. All 10 were verifier-pair items, so that pair was effectively not blind. Repeated answers across items also let some of the ladder structure be inferred.
- The scorer knew the study design and was the only rater.
- A second rater scoring `packet/blind_packet.md` independently would make the results much stronger.

## 6. Corrections after unblinding

During blind scoring I approximated each retrieved chunk as page *p* plus the start of page *p*+1. The pipeline's `chunk_doc` joins non-empty pages and labels each 2,400-character chunk with its starting page, so a chunk can span several short pages. After unblinding I rebuilt the exact chunks with that code (`verify_claims_exact_chunks.py`) and found three claims I had wrongly marked unsupported:

| Claim | Where it actually is |
|---|---|
| 900 µg/L arsenic | Chunk tagged `08100020231.pdf` p. 6, which spans the short pages 7–8 |
| Modified Alternative 7A2 | Chunk tagged `081097885.pdf` p. 158 |
| 1977 ARCO–Anaconda merger | Source 1 chunk, `081143085.pdf` p. 30 |

These corrections change the winner on only two items, ITEM-03 and ITEM-30. In both, the accuracy edge for `L2` became a tie, and ITEM-30's completeness edge also became a tie. Both changes go against the arm that had been favoured.

Each change and its reason is listed in `packet/scores_CORRECTED.tsv`. The locked file is unchanged and its checksum still verifies.

## 7. Files

All files are in `blinded_rag_comparison_v3/`:

| File | Purpose |
|---|---|
| `build_blind_packet.py` | Builds the blind packet, page list and key |
| `extract_site_text.py`, `extract_site_text.slurm` | PDF text extraction job (`66977927`) |
| `pdf_text/` | Per-page text for both sites, one JSONL per PDF (13 MB) |
| `page_lookup.py` | Page lookup and corpus search (uses the approximate window) |
| `verify_claims_exact_chunks.py` | Exact-chunk verification of every claim and abstention |
| `packet/blind_packet.md` | What the reviewer saw |
| `packet/blind_scores_LOCKED.tsv`, `.sha256` | Scores locked before unblinding |
| `packet/scores_CORRECTED.tsv` | Post-unblinding corrections, with reasons |
| `packet/unblinding_key.json` | Item-to-arm key (mode `600`) |

Nothing outside this folder was modified. No result files, pipeline code or permissions were changed.

## 8. Suggested next steps

1. Have a second rater score `packet/blind_packet.md` before reading this report.
2. Test the strict verifier on arms where it can fire. `I_verify`, `I_pages_verify` and the revised-question runs in `ssha_fair_questions_20261029_v3` include mixed abstentions and weaker retrieval.
3. Add the 1984–1992 SCMCI heap-leach chronology and the Milltown upstream-source framing to the reference answers. Every arm missed both.
4. Extend the review to the other three sites before keeping or reverting BM25.
