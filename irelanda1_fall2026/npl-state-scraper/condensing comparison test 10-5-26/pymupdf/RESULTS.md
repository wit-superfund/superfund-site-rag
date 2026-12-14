# PyMuPDF results (1.28.2)

Condensed 123 PDFs (23,460 pages, 1,803.9 MB) into 34.6 MB of text in 77.1 s.

## Scores (0-10)

| Speed | Accuracy | Graph & dataset | Size reduction | Overall |
|---:|---:|---:|---:|---:|
| 10.0 | 6.9 | 7.8 | 9.8 | **8.6** |

## Contents of this folder

- `text/`: one condensed `.txt` per PDF, with `<!-- Page N -->` markers
- `ILD981000417_pymupdf_pages.jsonl`: page-level dataset, 20,786 non-empty pages (JSON lines: site, doc, title, page, text)
- `metrics.csv`: per-document metrics

## Slowest documents

| Doc | Pages | PDF MB | Seconds |
|---|---:|---:|---:|
| 05979073 | 2978 | 264.1 | 15.3 |
| 05984569 | 3087 | 116.3 | 8.9 |
| 05984570 | 2867 | 62.0 | 8.8 |
| 05309238 | 1071 | 96.1 | 6.2 |
| 05984750 | 410 | 18.9 | 4.2 |

## Errors (0)

None.
