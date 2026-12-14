#!/bin/bash
#SBATCH --job-name=condense_par_smoke
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# 3 documents, 50-page chunks so the 206-page one is split in 5 and must be stitched back exactly.
set -euo pipefail
source scripts/common.sh
"$PY" --version
SMOKE="$OUT/logs/parallel_smoke"
rm -rf "$SMOKE"
DOCS=05140944,05169966,05178133
"$PY" scripts/parallel_condense.py work  --pdf_dir "$PDF_DIR" --out_root "$SMOKE" --docs "$DOCS" --chunk_pages 50
"$PY" scripts/parallel_condense.py merge --pdf_dir "$PDF_DIR" --out_root "$SMOKE" --docs "$DOCS" --chunk_pages 50
"$PY" scripts/build_report.py --out_root "$SMOKE" > "$SMOKE/report_stdout.txt"
"$PY" scripts/verify_parallel.py --baseline "$OUT" --new "$SMOKE" --subset
