# RAG: original PDFs vs condensed text

**Setup:** embeddings `e5-mistral-7b`, LLM `gemma4-12b`, top-k 6, chunks 2400/300 chars, first 3 pages per document (0 = all), GPU NVIDIA A100-SXM4-80GB. Same prompt, retrieval and citation check as `benchmark_rag.py`.

## Speed

| Site | Source | Docs | Pages | Chunks | Extract s | Embed s | Retrieval ms (avg) | Generation s (avg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Milltown Reservoir Sediments | Original PDFs (pypdf) | 29 | 83 | 67 | 5.4 | 4.3 | 74.9 | 1.73 |
| Milltown Reservoir Sediments | Condensed (pymupdf_smart) | 29 | 83 | 69 | 0.3 | 4.0 | 26.7 | 1.96 |

Extract = getting text out (pypdf at index time vs reading the condensed .txt files). Model loading is excluded; embedding and LLM load times are in the timing CSVs.

## Answer quality

| Metric | Original PDFs (pypdf) | Condensed (pymupdf_smart) |
|---|---:|---:|
| Answers | 5 | 5 |
| Citations verified | 100% | 100% |
| Answers with at least one citation | 20% | 20% |
| NOT PRESENT | 3 | 3 |
| Avg answer length | 77 chars | 82 chars |
| Max answer length | 237 chars | 203 chars |
| Repetitions | 0 | 0 |

Correctness is graded by hand, as in the earlier experiments: fill in `grading_sheet.csv` (Good / Partial / Weak / Wrong for each answer).

## Do both sources retrieve the same documents?

| Site | Question | Shared docs in top-k | PDF-only docs | Condensed-only docs |
|---|---|---:|---|---|
| Milltown Reservoir Sediments | Q0 | 3 | 08100009361.pdf | 08100020264.pdf |
| Milltown Reservoir Sediments | Q1 | 3 | 08100009361.pdf, 08100011080.pdf, 081890535.pdf | 08100013692.pdf, 08100020264.pdf |
| Milltown Reservoir Sediments | Q2 | 3 | 08100009361.pdf, 08100011080.pdf, 081890535.pdf | 08100013692.pdf, 08100020264.pdf |
| Milltown Reservoir Sediments | Q3 | 3 | 08100013691.pdf, 081890535.pdf | 08100020264.pdf |
| Milltown Reservoir Sediments | Q4 | 1 | 08100009361.pdf, 08100011080.pdf, 08100013693.pdf, 081890535.pdf | 08100013690.pdf, 08100013691.pdf, 08100020264.pdf |

## Answers

### Milltown Reservoir Sediments (MTD980717565)

**Q0. When did mining begin at the site, and what was mined?**

*Original PDFs (pypdf)* (1.37 s, citations verified): NOT PRESENT

<sub>Sources: 081562157.pdf:p3 | 082237835.pdf:p2 | 082237835.pdf:p1 | 08100011080.pdf:p1 | 082237835.pdf:p2 | 08100009361.pdf:p3</sub>

*Condensed (pymupdf_smart)* (3.89 s, citations verified): From the 1860s until well into the 20th century, mining companies disposed of mining and milling wastes containing metals and arsenic in creeks in the headwaters of the Clark Fork River Basin [Source 5].

<sub>Sources: 08100020264.pdf:p2 | 081562157.pdf:p3 | 082237835.pdf:p1 | 082237835.pdf:p2 | 08100011080.pdf:p1 | 08100020264.pdf:p3</sub>

**Q1. Which companies are identified as responsible, and how were they connected to the mining?**

*Original PDFs (pypdf)* (0.71 s, citations verified): NOT PRESENT

<sub>Sources: 082237835.pdf:p2 | 081890535.pdf:p3 | 08100009361.pdf:p3 | 08100013690.pdf:p3 | 08100013691.pdf:p3 | 08100011080.pdf:p1</sub>

*Condensed (pymupdf_smart)* (0.71 s, citations verified): NOT PRESENT

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 08100020264.pdf:p3 | 08100013690.pdf:p3 | 08100013691.pdf:p3 | 08100013692.pdf:p3</sub>

**Q2. What harm to human health is documented, and who was affected?**

*Original PDFs (pypdf)* (3.61 s, citations verified): The documents do not specify any documented harm to human health or identify specific individuals who were affected [Source 3]. However, the cleanup is currently determined to be protective of human health and the environment [Source 3].

<sub>Sources: 082237835.pdf:p2 | 08100013690.pdf:p3 | 08100011080.pdf:p1 | 08100013691.pdf:p3 | 081890535.pdf:p3 | 08100009361.pdf:p3</sub>

*Condensed (pymupdf_smart)* (0.71 s, citations verified): NOT PRESENT

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 08100020264.pdf:p3 | 08100013690.pdf:p3 | 08100013691.pdf:p3 | 08100013692.pdf:p3</sub>

**Q3. What concerns did the public raise about the cleanup plan, and how did EPA respond?**

*Original PDFs (pypdf)* (0.72 s, citations verified): NOT PRESENT

<sub>Sources: 082237835.pdf:p2 | 082237835.pdf:p2 | 08100011080.pdf:p1 | 081890535.pdf:p3 | 08100013690.pdf:p3 | 08100013691.pdf:p3</sub>

*Condensed (pymupdf_smart)* (0.74 s, citations verified): NOT PRESENT

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 082237835.pdf:p2 | 08100020264.pdf:p3 | 08100011080.pdf:p1 | 08100013690.pdf:p3</sub>

**Q4. How did the cleanup plan change over time, and why?**

*Original PDFs (pypdf)* (2.23 s, citations verified): The documents do not provide information on how the cleanup plan changed over time or the reasons for such changes

<sub>Sources: 082237835.pdf:p2 | 082237835.pdf:p2 | 081890535.pdf:p3 | 08100013693.pdf:p3 | 08100009361.pdf:p3 | 08100011080.pdf:p1</sub>

*Condensed (pymupdf_smart)* (3.75 s, citations verified): The documents do not provide information on how the cleanup plan changed over time or the reasons for such changes [Source 1, Source 2, Source 3, Source 4, Source 5, Source 6].

<sub>Sources: 08100020264.pdf:p2 | 082237835.pdf:p2 | 082237835.pdf:p2 | 08100013690.pdf:p3 | 08100013691.pdf:p3 | 082237835.pdf:p1</sub>

