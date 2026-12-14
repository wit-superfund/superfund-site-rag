# Mining RAG evaluation: Milltown and Summitville

**2026-11-10.** This document summarises two evaluations of the mining-site RAG experiments:

1. **A blinded A/B review** of the corrected five-site matrix (`output/rag_matrix_v3_pdf_fallback`), covering Milltown and Summitville only.
2. **An unblinded read** of the revised, site-explicit question run (`output/ssha_fair_questions_20261029_v3`).

The full method, per-item scores and corrections for the blinded review are in [`BLINDED_COMPARISON_REPORT.md`](BLINDED_COMPARISON_REPORT.md). No experiment outputs, pipeline code or permissions were changed for either evaluation.

## Bottom line

- **Qwen beats E5-Mistral at Milltown in both runs.** E5 keeps retrieving Five-Year Review interview pages instead of decision documents, then abstains. At Summitville, E5 holds its own.
- **Adding BM25 to Qwen has no clear net benefit.** It helps some questions and hurts others about equally. BM25 alone is the weakest arm tested.
- **Strict citation verification has shown no benefit.** It caught no errors in either run and, in the revised-question run, suppressed one supported, useful answer.
- **Question wording matters about as much as retrieval.** Naming the site and its "associated area" fixed a Milltown abstention that no retrieval change had fixed.
- **Some gaps persist across all arms:** health answers present risk as documented harm, Summitville mining history skips the 1984–92 heap-leach era, and EPA's responses to public concerns are often missing.

All conclusions rest on 10 questions per arm (2 sites × 5 questions). Treat them as patterns and specific failures, not a general ranking.

---

## 1. Arms

All arms use the same generator (`gemma4-27b`, greedy decoding), chunk size 2,400 with 300 overlap, `candidate_k=30`, `top_k=6`, all pages, and the same 47-PDF corpus in `five_sites/`.

| Arm | Retrieval | Verifier | In blind test | In revised-question run |
|---|---|---|---|---|
| `I_pages` | E5-Mistral dense | Legacy | Yes | Yes |
| `L2` | Instructed Qwen3 dense | Legacy | Yes | Yes |
| `L3` | Qwen3 + BM25 (RRF) | Legacy | Yes | Yes |
| `L4` | Qwen3 + BM25 (RRF) | Strict | Yes | Yes |
| `SSHA_bm25_allpages` | BM25 only | Legacy | No | Yes |

The comparisons follow the "clean evaluation comparisons" in `docs/mining_experiment_registry.md`:

| Comparison | Arms | Caveat |
|---|---|---|
| E5-Mistral vs Qwen | `I_pages` vs `L2` | Also adds a query instruction, so it cannot isolate the embedding model |
| Qwen vs Qwen + BM25 | `L2` vs `L3` | None |
| With vs without strict verification | `L3` vs `L4` | None |

The strict verifier checks citation syntax and provenance only. It does not check whether a citation supports the claim.

---

## 2. Blinded A/B review (main matrix)

**Scope:** `rag_matrix_v3_pdf_fallback`, PDF source, the five canonical questions in `questions_mining.tsv`, Milltown (`MTD980717565`) and Summitville (`COD983778432`). That gives 30 A/B items, 10 per comparison.

**Method:**
1. A script shuffled the items, randomised A/B and hid every arm-identifying field.
2. A SLURM job (`66977927`) extracted page text from all 47 PDFs.
3. Each claim was checked against its cited text and each abstention against what had been retrieved.
4. Scores were locked (SHA-256 `2d43a96d…`) before the key was opened.

### Results

Counts are items out of 10, using the corrected scores.

| Comparison | Better evidence | More accurate | More complete | Verdict |
|---|---|---|---|---|
| E5 (`I_pages`) vs Qwen (`L2`) | Qwen 9, E5 0, tie 1 | Qwen 7, E5 0, tie 3 | Qwen 7, E5 0, tie 3 | **Qwen clearly better** |
| Qwen (`L2`) vs Qwen + BM25 (`L3`) | `L2` 4, `L3` 1, tie 5 | `L2` 3, `L3` 4, tie 3 | `L2` 4, `L3` 3, tie 3 | **Mixed** |
| `L3` vs strict verification (`L4`) | tie 10 | tie 10 | tie 10 | **No visible effect** |

### Key findings

- **E5 failed on retrieval, not interpretation.** For 6 of 10 questions it retrieved mostly Five-Year Review interview pages, including Milltown pages about Deer Lodge and Arrowstone Park, which are in a different operable unit far upstream. All 6 of its abstentions followed these failures.
- **Qwen alone made the one wrong company relationship.** It said Asarco's parent, Americas Mining Corporation, "owned or operated" Summitville. The source only says Asarco's 2009 settlement funded cleanup there among many sites. Qwen alone also overstated a cyanide risk by dropping the source's "very low" likelihood rating.
- **Adding BM25 traded errors.** The hybrid fixed the Americas Mining Corporation error and added Summitville chronology. It lost the ARCO–Anaconda merger link, Milltown's concern–response pairs, and EPA's reasons for changing the Milltown plan.
- **The strict verifier did nothing.** Retrieval was identical in all 10 rows and the raw output identical in 9; the tenth differs by one word ("would" vs "will"). The verifier rejected nothing and marked every answer `verified`.
- **Citations were reliable.** All 44 substantive claims checked appear in their cited chunks. The errors were in retrieval and interpretation, not fabrication.
- **Qwen and the hybrids over-abstained on Milltown mining history.** All three abstained even though their retrieved text said gold was found near Butte in 1864. The likely cause is geographic: the mining was upstream, not at the reservoir.
- **The `evidence_quote` CSV field is unusable.** It does not match the passages the answers cite and should not be used for evaluation.

### Corrections after unblinding and other limits

- **Three claims were wrongly scored as unsupported.** During scoring I approximated each chunk as one page plus the start of the next. The pipeline's chunks can span several short pages. Rebuilding the exact chunks after unblinding showed three claims I had marked unsupported were supported: 900 µg/L arsenic, modified Alternative 7A2, and the ARCO–Anaconda merger.
- **Effect of the corrections:** two Qwen vs Qwen + BM25 accuracy results moved from a Qwen win to a tie. Both changes went against the favoured arm.
- **Where the corrections are recorded:** the locked file is unchanged, and the corrections are listed separately in `packet/scores_CORRECTED.tsv`.
- **The verifier pair was not truly blind,** because 10 of 30 items showed identical outputs on both sides.
- **There was a single rater,** who knew the study design.

---

## 3. Revised-question run (`ssha_fair_questions_20261029_v3`)

**Scope:** the same five questions, rewritten to name each site and its "associated area", in `questions_ssha_milltown.tsv` and `questions_ssha_summitville.tsv`. I read all 50 PDF-source answers and the condensed-source disposition counts. I checked 17 of the most consequential claims against exact pipeline chunks, and all 17 were supported.

**This run was not blind-scored.** The judgements below were made with arm names visible, so they are less rigorous than section 2.

### Run consistency

All five arms share the same `compare_rag.py` and pipeline bundle hashes. `L3` ran on Nov 2 and `L4` on Oct 29, yet they produced identical retrieval and identical model output on all 10 PDF rows. The only difference between them is what the strict verifier did.

### Dispositions (PDF source)

| Arm | Answered | Abstained | Rejected by verifier |
|---|---|---|---|
| `I_pages` (E5) | 7 | 3, all Milltown | – |
| `L2` (Qwen) | 10 | 0 | – |
| `L3` (Qwen + BM25) | 9 | 1 | – |
| `L4` (Qwen + BM25, strict) | 8 | 1 | 1 |
| BM25 only | 7 | 3 | – |

On the condensed source, `I_pages` abstained on 4 of 5 Milltown questions. The other arms answered most questions.

### Best answer by question

| Question | Milltown | Summitville |
|---|---|---|
| Mining history | All arms gave 1864 gold, then silver and copper | All arms gave 1870 placer gold, with gold, silver and copper |
| Companies | **`L2`**: ARCO and NorthWestern, the 1977 ARCO–Anaconda merger, and Anaconda controlling the Butte facilities | **`L3`/`L4`/BM25**: SCMCI, with Galactic Resources as its parent |
| Health | **`L3`/`L4`**: the Milltown/Bonner groundwater pathway and four arsenic-contaminated community wells found in 1981 | No good answer from any arm |
| Public concerns | **`L2`**: 4,029 comments led EPA to add the Opportunity Ponds repository and a more natural channel design | **`I_pages`**: the TAG's "quick and easy remedy" concern and EPA's cost-analysis response |
| Plan changes | **`L3`/`L4`**: 1984 interim ROD, then the 2003 Proposed Plan, then the 2004 Revised Proposed Plan | **`L2`**: 1992 emergency response, centralised water treatment (1995), the dam impoundment (SDI, 1993–96), biotreatment dropped (1997) |

### Key findings

- **Naming the area fixed the Milltown mining abstention.** Every arm answered correctly, which supports the geographic explanation from the blind test.
- **E5's weakness depends on the site.** At Milltown it again pulled interview pages and abstained. At Summitville it matched the other arms and gave the best public-concerns answer. Milltown's corpus has large interview appendices that seem to crowd out the decision documents.
- **Qwen vs Qwen + BM25 is mixed again, in a similar pattern.**
  - Qwen alone again gave the ARCO–Anaconda link and was better on Milltown concerns and Summitville plan changes.
  - The hybrid was better on Milltown health, Milltown plan changes and Summitville companies.
  - Qwen alone made no company-relationship error in this run.
- **BM25 alone is the weakest arm.** It abstained 3 times, gave a generic "mining companies" answer for Milltown, and answered Summitville plan changes with a Community Involvement Plan update.
- **The strict verifier suppressed a useful answer.** It rejected the Summitville public-concerns answer as a mixed abstention. That answer correctly listed the community's three main concerns (water quality, funding, plant location) with a supported citation, and said EPA's response was not in the sources.

### Gaps across all arms

- **No documented human harm at Summitville.** Arms described the emergency response's purpose, abstained, or (`L2`) said the site is "protective, no exposure". That is supported but answers a different question. No arm retrieved the ROD's trespasser risk table or residents' private-well complaints, which are in the corpus.
- **Health answers present risk as harm.** The Milltown answers list general arsenic toxicity and the contaminated wells. None says that 33 residences lost their water supply, which is in the same retrieved chunk.
- **EPA responses go missing.** When concerns and EPA's replies are on different pages, arms say the response is not stated.
- **Summitville mining history** still leaves out the 1984–92 SCMCI open-pit heap-leach operation that led to the Superfund listing.

---

## 4. Combined conclusions

| Component | Evidence across both runs | Assessment |
|---|---|---|
| Qwen instead of E5-Mistral | Large gain at Milltown in both runs; similar at Summitville | **Supported for Milltown-like corpora.** It cannot separate the embedding model from the query instruction. |
| Adding BM25 to Qwen | Mixed in both runs; BM25 alone is weakest | **No clear net benefit at this sample size** |
| Strict verification | No errors caught; one supported answer suppressed | **No benefit shown.** Its mixed-abstention rule may be too blunt for two-part questions. |
| Site-explicit question wording | Removed the Milltown mining over-abstention | **Clear benefit** |

## 5. Recommended next steps

1. **Second rater:** have a second person score `packet/blind_packet.md` independently before reading the reports.
2. **Blind the revised-question run:** build a blind packet for it with `build_blind_packet.py`, so section 3 can be scored to the same standard as section 2.
3. **Test the verifier where it can fire:** use `I_verify`, `I_pages_verify` and two-part questions, and reconsider whether mixed abstentions should be rejected outright.
4. **Update the reference answers:** add the 1984–92 SCMCI heap-leach chronology, Milltown's upstream source areas, and the distinction between documented harm and risk.
5. **Expand the review:** cover Anaconda, Silver Bow/Butte and California Gulch before deciding to keep or revert BM25 or strict verification.

## 6. Files

All are under `/work/pi_larsonj_wit_edu/superfund/project/superfund/`:

| Path | Contents |
|---|---|
| `blinded_rag_comparison_v3/BLINDED_COMPARISON_REPORT.md` | Full blinded-review report: method, results, corrections |
| `blinded_rag_comparison_v3/packet/blind_packet.md` | What the blind reviewer saw |
| `blinded_rag_comparison_v3/packet/blind_scores_LOCKED.tsv` | Scores locked before unblinding |
| `blinded_rag_comparison_v3/packet/scores_CORRECTED.tsv` | Post-unblinding corrections, with reasons |
| `blinded_rag_comparison_v3/verify_claims_exact_chunks.py` | Rebuilds the pipeline's exact chunks to verify claims |
| `blinded_rag_comparison_v3/pdf_text/` | Per-page text for all 47 site PDFs |
| `output/rag_matrix_v3_pdf_fallback/` | Main matrix results (blind-tested) |
| `output/ssha_fair_questions_20261029_v3/` | Revised-question results (section 3) |
| `docs/mining_experiment_registry.md` | Experiment registry and clean comparison pairs |
