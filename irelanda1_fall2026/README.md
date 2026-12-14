# Fall 2026 pipeline work (Sep–Dec 2026)

Source code, SLURM job scripts, and written reports from September–December 2026.
Datasets, PDFs, indexes and model outputs are **not** in git. They stay on the
cluster; their locations are listed in the data manifest below.

Code was copied from `/work/pi_larsonj_wit_edu/superfund/project/superfund/`;
relative paths are preserved. Editor backups (`*.bak_YYYYMMDD`) were left out.

## Contents

| Folder | What it is |
|---|---|
| `npl-state-scraper/` | Scrapers and downloaders: NPL state sites (`npl_state_scrape.py`, `npl_pdf_download.py`, `npl_retry_downloads.py`), CERCLIS 2013 (`cerclis_scrape_all.py`), CUMULIS (`cumulis_scrape_all.py`), SEMSPub catalog (`semspub_catalog_scrape.py`, `semspub_collections.py`), master CSV builders, and `site_doc_profile.py` (per-site document profiles). |
| `npl-state-scraper/condenser/` | PDF text condensing / extraction comparison (pypdf, PyMuPDF, PyMuPDF tables, OCR), parallel condense, reports, and the `slurm/` and `slurm/mining/` job chains. |
| `npl-state-scraper/condensing comparison test 10-5-26/` | First condensing comparison: scripts and summary/verification reports. |
| `npl-state-scraper/condensing mining 10-15-26/` | Mining-site condensing run: status and per-site summary reports. |
| `rag_condensed_compare/` | RAG over condensed vs. original text (Oct 15–22): code, questions, `COMPARISON.md` results. |
| `rag_oct19v27b/` | RAG comparison run of Oct 19–22 with per-site probes and questions. |
| `blinded_rag_comparison_v3/` | Blinded evaluation packet, claim verification, and evaluation reports (Nov 5–10). |
| `claude_rag_v3_20261112/` | Claude-as-generator replay over L2 retrieval, plus analysis and report (Nov 12). The API key is read from a key file at runtime and is not stored here. |
| `run_demo_irelanda1.slurm` | Demo job script (Sep 20). |

## Data manifest (not in git)

Root: `/scratch3/workspace/ergezerm_wit_edu-superfund/`. Sizes measured 2026-12-14.

| Directory | Size | Files | Produced by |
|---|---|---|---|
| `npl_state/` | 196 GB | 10,430 | `npl_state_scrape.py`, `npl_pdf_download.py`, `npl_retry_downloads.py` |
| `npl_state_test{,2,3,4}/` | ~1 GB | 122 | smoke tests of the NPL scraper |
| `cerclis_2013/` | 34 GB | 12,294 | `cerclis_scrape_all.py` |
| `cerclis_2013_test/` | 2.3 MB | 12 | smoke test |
| `semspub_catalog/` | 388 GB | 83,834 | `semspub_catalog_scrape.py` (see `SEMSPUB_CATALOG_SCRAPE_SUMMARY.md`) |
| `semspub_catalog_test/` | 36 MB | 69 | smoke test |
| `master csv's/` | 154 MB | 13 | `build_master_csvs.py`, `build_failed_lists.py` |
| `condensing v2 10-6-26/` | 12 GB | 94,722 | `condenser/` (multisite + OCR runs, incl. envs/venv) |
| `condensing mining 10-15-26/` | 3.8 GB | 44,573 | `condenser/slurm/mining/` |
| `rag_condensed_compare/` | 1.6 GB | 30 | FAISS indexes for `rag_condensed_compare/` |
| `rag_oct19v27b/` | 889 MB | 12 | FAISS indexes for `rag_oct19v27b/` |
| `site_doc_profiles/` | 89 MB | 5,415 | `site_doc_profile.py` (`all_sites_12-09-26/INDEX.md` is the entry point) |

There are also more outputs under `/work/.../npl-state-scraper/condensing comparison test 10-5-26/`
(about 6.7 GB of extracted text and JSON parts).
