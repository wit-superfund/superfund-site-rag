# PyMuPDF + tables results ()

Condensed 123 PDFs (23,460 pages, 1,803.9 MB) into 35.9 MB of text in 3,284.6 s.

## Scores (0-10)

| Speed | Accuracy | Graph & dataset | Size reduction | Overall |
|---:|---:|---:|---:|---:|
| 0.2 | 6.8 | 9.5 | 9.8 | **6.6** |

## Contents of this folder

- `text/`: one condensed `.txt` per PDF, with `<!-- Page N -->` markers
- `ILD981000417_pymupdf_tables_pages.jsonl`: page-level dataset, 20,786 non-empty pages (JSON lines: site, doc, title, page, text)
- `metrics.csv`: per-document metrics

## Slowest documents

| Doc | Pages | PDF MB | Seconds |
|---|---:|---:|---:|
| 05979073 | 2978 | 264.1 | 1191.2 |
| 05984570 | 2867 | 62.0 | 338.2 |
| 05984569 | 3087 | 116.3 | 305.1 |
| 05984530 | 951 | 42.7 | 216.8 |
| 05309238 | 1071 | 96.1 | 104.0 |

## Errors (0)

None.
