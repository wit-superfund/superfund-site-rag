# Multi-site condensing check

**Sites:** 7 (6 new + baseline MTD093291656) | 254,705 pages | 30,322 MB
**Re-clean:** job 65766858 (10-16-26 clean defaults)

| Site | State | EPA region | Listed | Era | PDFs | Pages | MB | No text layer | Mostly-scanned docs | Name |
|---|---|---:|---|---|---:|---:|---:|---:|---:|---|
| MTD093291656 (baseline) | MT | 8 | 09/08/1983 | 1983-1986 | 242 | 43,698 | 5,931 | 16.5% | 13 | ANACONDA CO. SMELTER |
| MTD980502777 | MT | 8 | 09/08/1983 | 1983-1986 | 732 | 104,364 | 13,543 | 10.9% | 38 | SILVER BOW CREEK/BUTTE AREA |
| MTD980717565 | MT | 8 | 09/08/1983 | 1983-1986 | 29 | 6,153 | 786 | 20.3% | 4 | MILLTOWN RESERVOIR SEDIMENTS |
| IDD048340921 | ID | 10 | 09/08/1983 | 1983-1986 | 280 | 23,145 | 2,147 | 2.8% | 2 | BUNKER HILL MINING & METALLURGICAL COMPLEX |
| COD980717938 | CO | 8 | 09/08/1983 | 1983-1986 | 294 | 42,748 | 4,708 | 5.2% | 4 | CALIFORNIA GULCH |
| COD983778432 | CO | 8 | 05/31/1994 | 1987-1994 | 18 | 1,956 | 240 | 2.4% | 0 | SUMMITVILLE MINE |
| OKD980629844 | OK | 6 | 09/08/1983 | 1983-1986 | 998 | 32,641 | 2,966 | 2.5% | 7 | TAR CREEK (OTTAWA COUNTY) |

## 1. Do the corpus-wide time estimates hold?

Each site's CPU seconds per MB of PDF, scaled to the ~1.9 TB corpus (the same method as the one-site report). Single-process CPU time, so divide by the number of cores for wall-clock time.

| Condenser | Baseline site only | All sites pooled | Lowest site | Highest site | Spread (high / low) |
|---|---:|---:|---:|---:|---:|
| PyMuPDF | 12 h | **16 h** | 8 h | 29 h | 3.7x |
| pypdf | 272 h | **335 h** | 121 h | 701 h | 5.8x |
| PyMuPDF + tables | 530 h | **746 h** | 277 h | 2,201 h | 7.9x |
| PyMuPDF + selective tables | 372 h | **620 h** | 62 h | 2,129 h | 34.6x |

Per-site seconds per page:

| Site | PyMuPDF | pypdf | PyMuPDF + tables | PyMuPDF + selective tables |
|---|---:|---:|---:|---:|
| MTD093291656 | 3.2 ms | 69.9 ms | 136.3 ms | 95.6 ms |
| MTD980502777 | 4.7 ms | 95.3 ms | 205.8 ms | 188.5 ms |
| MTD980717565 | 1.9 ms | 29.3 ms | 67.1 ms | 39.2 ms |
| IDD048340921 | 5.1 ms | 123.2 ms | 386.8 ms | 374.3 ms |
| COD980717938 | 1.6 ms | 32.1 ms | 59.7 ms | 12.8 ms |
| COD983778432 | 2.2 ms | 29.7 ms | 88.9 ms | 23.4 ms |
| OKD980629844 | 2.9 ms | 55.2 ms | 102.6 ms | 69.6 ms |

![Corpus estimate per site](charts/m1_corpus_estimate.png)

**Reading it:** the pooled estimate is 1.30x the baseline-only figure for PyMuPDF, 1.23x the baseline-only figure for pypdf, 1.41x the baseline-only figure for PyMuPDF + tables, 1.67x the baseline-only figure for PyMuPDF + selective tables. A spread of several times between sites means a corpus estimate from any single site is rough; the pooled figure is the better planning number.

## 2. Selective table detection

PyMuPDF + selective tables runs `find_tables()` only on pages with text and at least two horizontal and two vertical ruling edges. *Gate recall* is the share of pages where the reference scan found a table that the gate sent to table detection; *pages gated* is how many pages paid the full table cost.

| Site | Time vs plain PyMuPDF | Time vs PyMuPDF + tables | Pages gated | Gate recall | Row integrity: plain / selective / full |
|---|---:|---:|---:|---:|---|
| MTD093291656 | 30.1x | 0.70x | 37.5% | 99.7% | 1.6% / 100.0% / 100.0% |
| MTD980502777 | 40.5x | 0.92x | 58.7% | 99.9% | 1.2% / 100.0% / 100.0% |
| MTD980717565 | 20.2x | 0.58x | 27.8% | 100.0% | 0.1% / 100.0% / 100.0% |
| IDD048340921 | 73.4x | 0.97x | 62.9% | 99.9% | 0.8% / 100.0% / 100.0% |
| COD980717938 | 7.9x | 0.22x | 3.7% | 99.9% | 0.3% / 100.0% / 100.0% |
| COD983778432 | 10.8x | 0.26x | 15.0% | 100.0% | 0.9% / 100.0% / 100.0% |
| OKD980629844 | 24.2x | 0.68x | 39.3% | 99.7% | 1.6% / 100.0% / 100.0% |
| **All sites** | **38.6x** | **0.83x** | **42.6%** | **99.8%** | |

Caveat: the reference tables come from the same `find_tables()` detector, so on gated pages the selective version matches the full version by construction. What this measures is how many table pages the gate misses (gate recall) and how much time it saves.

## 3. Scanned pages across sites

23,538 of 254,705 pages (9.2%) have no text layer, from 2.4% to 20.3% by site.

![Scanned pages](charts/m2_scanned.png)

## 4. Duplicates and boilerplate (PyMuPDF output)

| Site | Duplicate pairs | Near-duplicate pairs (kept) | Docs dropped | Pages dropped | Header/footer lines removed | Repeated lines before → after |
|---|---:|---:|---:|---:|---:|---|
| MTD093291656 | 8 | 38 | 8 of 242 | 3.6% | 0.0% | 26.1% → 26.1% |
| MTD980502777 | 4 | 584 | 4 of 732 | 0.3% | 0.0% | 50.5% → 50.5% |
| MTD980717565 | 0 | 2 | 0 of 29 | 0.0% | 0.0% | 27.2% → 27.2% |
| IDD048340921 | 1 | 11 | 1 of 280 | 0.0% | 0.0% | 43.5% → 43.5% |
| COD980717938 | 0 | 21 | 0 of 294 | 0.0% | 0.0% | 30.6% → 30.6% |
| COD983778432 | 0 | 1 | 0 of 18 | 0.0% | 0.0% | 13.7% → 13.7% |
| OKD980629844 | 2 | 306 | 2 of 998 | 0.0% | 0.0% | 35.2% → 35.2% |

**Header/footer lines removed** is the boilerplate figure to use. "Repeated lines" is the 10-5-26 report's measure (any line appearing 3+ times in a document, as a share of the original lines). It also counts repeated table values and list entries (names, units, "ND"), which are real content, so the 10-5-26 figure of about 40% overstated boilerplate. Cleaning only removes lines in the top/bottom 4 lines of a page, so most of what remains is that kind of content. Check `<site>/pymupdf/clean/boilerplate.csv` for what was removed and `duplicates.csv` for every pair found.
