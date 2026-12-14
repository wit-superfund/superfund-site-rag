#!/bin/bash
#SBATCH --job-name=condense_smoke
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source scripts/common.sh
which python3; "$PY" --version
SMOKE="$OUT/logs/smoke_test"
"$PY" scripts/condense_compare.py --pdf_dir "$PDF_DIR" --out_root "$SMOKE" \
    --shard 1 --nshards "$NSHARDS" --limit 2 --workers 2
"$PY" scripts/build_report.py --out_root "$SMOKE" > "$SMOKE/report_stdout.txt"
echo "smoke OK"; ls "$SMOKE"
