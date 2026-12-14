# pypdf results (6.19.0)

Condensed 123 PDFs (23,460 pages, 1,803.9 MB) into 35.7 MB of text in 1,880.4 s.

## Scores (0-10)

| Speed | Accuracy | Graph & dataset | Size reduction | Overall |
|---:|---:|---:|---:|---:|
| 0.4 | 6.8 | 8.9 | 9.8 | **6.5** |

## Contents of this folder

- `text/`: one condensed `.txt` per PDF, with `<!-- Page N -->` markers
- `ILD981000417_pypdf_pages.jsonl`: page-level dataset, 20,756 non-empty pages (JSON lines: site, doc, title, page, text)
- `metrics.csv`: per-document metrics

## Slowest documents

| Doc | Pages | PDF MB | Seconds |
|---|---:|---:|---:|
| 05979073 | 2978 | 264.1 | 467.0 |
| 05984570 | 2867 | 62.0 | 253.1 |
| 05984569 | 3087 | 116.3 | 178.3 |
| 05981398 | 350 | 24.1 | 114.9 |
| 05984750 | 410 | 18.9 | 111.6 |

## Errors (0)

None.
