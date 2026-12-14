# Condenser (v2)

PDF → text condensers for the Superfund corpus, plus the tests that compare them.
v1 (the 10-5-26 comparison) and its results remain in
`/scratch3/workspace/ergezerm_wit_edu-superfund/condensing comparison test 10-5-26/`.
v2 writes to `.../condensing v2 10-6-26/`.

## What v2 adds

| Item | Where |
|---|---|
| OCR on image-only pages: Tesseract (OCRmyPDF) vs Docling (EasyOCR) vs docTR (GPU) on the 7 mostly-scanned baseline documents | `ocr_compare.py`, `slurm/2*_ocr_*.slurm` |
| Selective table detection (`pymupdf_smart`): `find_tables()` only on pages with text and ruling lines | `condense_compare.py` (`looks_tabular`, `condense_pymupdf_smart`) |
| Same comparison on the baseline plus 8 sites from different states, EPA regions and listing eras | `select_sites.py`, `multisite_report.py`, `slurm/1*_multisite_*.slurm` |
| Duplicate documents removed and running headers/footers stripped | `clean_dataset.py` |

## Run

```bash
./submit_smoke.sh   # envs + site selection + smoke tests; check logs/ in the output folder
./submit_full.sh    # full multi-site run + full OCR comparison + SUMMARY.md/.html
```

Everything runs through SLURM. The OCR GPU job asks for 1 GPU.

## Files

| File | Role |
|---|---|
| `condense_compare.py` | condensers, quality and table metrics (also the original one-shard-per-task runner) |
| `parallel_condense.py` | page-chunked work queue across array tasks (`work`), then stitching (`merge`) |
| `build_report.py` | one site's SUMMARY.md/.html, metrics CSVs, charts |
| `clean_dataset.py` | header/footer stripping + duplicate detection → `<condenser>/clean/` |
| `select_sites.py` | picks the test sites → `multisite/sites.csv` |
| `multisite_report.py` | cross-site report → `multisite/MULTISITE.md/.html` |
| `ocr_compare.py` | OCR `prepare` / `run --engine` / `report` → `ocr/OCR_RESULTS.md/.html` |
| `final_summary.py` | combined `SUMMARY.md/.html` |
| `verify_parallel.py` | v1 check that the parallel output matches the original runner (3 condensers) |
| `slurm/common.sh` | paths, environments, shared shell functions |
