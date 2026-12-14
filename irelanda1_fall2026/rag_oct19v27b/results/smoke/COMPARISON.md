# RAG: original PDFs vs condensed text

**Setup:** embeddings `e5-mistral-7b`, LLM `gemma4-27b`, top-k 6, chunks 2400/300 chars, first 3 pages per document (0 = all), GPU NVIDIA H200 NVL. Same prompt, retrieval and citation check as `benchmark_rag.py`.

## Speed

| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Milltown Reservoir Sediments | Original PDFs (pypdf) | 29 | 83 | 67 | 3.3 | 6.4 | 180.2 | 1.93 |
| Milltown Reservoir Sediments | Condensed (pymupdf) | 29 | 83 | 69 | 0.2 | 3.0 | 12.5 | 1.76 |

Extract = getting text out (pypdf at index time vs reading the condensed .txt files). Model loading is excluded; embedding and LLM load times are in the timing CSVs.

## Answer quality

| Metric | Original PDFs (pypdf) | Condensed (pymupdf) |
|---|---:|---:|
| Answers | 5 | 5 |
| Citations verified | 100% | 100% |
| Answers with at least one citation | 0% | 40% |
| NOT PRESENT | 5 | 3 |
| Avg answer length | 11 chars | 129 chars |
| Max answer length | 11 chars | 353 chars |
| Repetitions | 0 | 0 |

Correctness is graded by hand, as in the earlier experiments: fill in `grading_sheet.csv` (Good / Partial / Weak / Wrong for each answer).

## Do both sources retrieve the same documents?

| Site | Question | Shared docs in top-k | PDF-only docs | Condensed-only docs |
|---|---|---:|---|---|
| Milltown Reservoir Sediments | Q0 | 3 | 08100009361.pdf | 08100020264.pdf |
| Milltown Reservoir Sediments | Q1 | 4 | 08100009361.pdf, 08100011080.pdf | 08100013692.pdf, 08100020264.pdf |
| Milltown Reservoir Sediments | Q2 | 3 | 08100009361.pdf, 08100011080.pdf, 081890535.pdf | 08100013689.pdf, 08100013692.pdf, 08100020264.pdf |
| Milltown Reservoir Sediments | Q3 | 3 | 08100013691.pdf, 081890535.pdf | 08100013694.pdf, 08100020264.pdf |
| Milltown Reservoir Sediments | Q4 | 2 | 08100009361.pdf, 08100011080.pdf, 08100013693.pdf | 08100013694.pdf, 08100013695.pdf, 08100020264.pdf |

## Answers

### Milltown Reservoir Sediments (MTD980717565)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (4.89 s, citations verified): NOT PRESENT

<sub>Sources: 081562157.pdf:p3 | 082237835.pdf:p2 | 082237835.pdf:p1 | 08100011080.pdf:p1 | 082237835.pdf:p2 | 08100009361.pdf:p3</sub>

*Condensed (pymupdf)* (0.79 s, citations verified): NOT PRESENT

<sub>Sources: 08100020264.pdf:p2 | 081562157.pdf:p3 | 082237835.pdf:p1 | 082237835.pdf:p2 | 08100011080.pdf:p1 | 082237835.pdf:p2</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (0.81 s, citations verified): NOT PRESENT

<sub>Sources: 082237835.pdf:p2 | 081890535.pdf:p3 | 08100009361.pdf:p3 | 08100013690.pdf:p3 | 08100013691.pdf:p3 | 08100011080.pdf:p1</sub>

*Condensed (pymupdf)* (1.02 s, citations verified): NOT PRESENT

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 081890535.pdf:p3 | 08100013690.pdf:p3 | 08100013692.pdf:p3 | 08100013691.pdf:p3</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (1.51 s, citations verified): NOT PRESENT

<sub>Sources: 082237835.pdf:p2 | 08100013690.pdf:p3 | 08100011080.pdf:p1 | 08100013691.pdf:p3 | 081890535.pdf:p3 | 08100009361.pdf:p3</sub>

*Condensed (pymupdf)* (2.73 s, citations verified): The provided documents do not document specific harms to human health or identify affected individuals; they only mention that EPA is evaluating the arsenic plume to determine if additional cleanup or restrictions are needed to protect human health [Source 2].

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 08100013691.pdf:p3 | 08100013690.pdf:p3 | 08100013689.pdf:p3 | 08100013692.pdf:p3</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (1.64 s, citations verified): NOT PRESENT

<sub>Sources: 082237835.pdf:p2 | 082237835.pdf:p2 | 08100011080.pdf:p1 | 081890535.pdf:p3 | 08100013690.pdf:p3 | 08100013691.pdf:p3</sub>

*Condensed (pymupdf)* (0.78 s, citations verified): NOT PRESENT

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 082237835.pdf:p2 | 08100011080.pdf:p1 | 08100013690.pdf:p3 | 08100013694.pdf:p3</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (0.79 s, citations verified): NOT PRESENT

<sub>Sources: 082237835.pdf:p2 | 082237835.pdf:p2 | 081890535.pdf:p3 | 08100013693.pdf:p3 | 08100009361.pdf:p3 | 08100011080.pdf:p1</sub>

*Condensed (pymupdf)* (3.48 s, citations verified): The MRSOU remedy is generally functioning as designed, with the Milltown Dam removed and contaminated sediments excavated and capped [Source 2]. However, EPA is evaluating the remaining arsenic plume to determine if additional groundwater cleanup or use restrictions are necessary because some monitoring wells still exceed cleanup standards [Source 2].

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 082237835.pdf:p2 | 081890535.pdf:p3 | 08100013694.pdf:p3 | 08100013695.pdf:p3</sub>

