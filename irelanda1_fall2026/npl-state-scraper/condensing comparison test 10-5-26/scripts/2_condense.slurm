#!/bin/bash
#SBATCH --job-name=condense_compare
#SBATCH --partition=cpu
#SBATCH --array=0-7
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=03:00:00
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# 8 array tasks spread across nodes; each condenses a size-balanced shard of the 123 PDFs with both tools.
set -euo pipefail
source scripts/common.sh
"$PY" --version
"$PY" scripts/condense_compare.py --pdf_dir "$PDF_DIR" --out_root "$OUT" \
    --shard "$SLURM_ARRAY_TASK_ID" --nshards "$NSHARDS" --workers "$SLURM_CPUS_PER_TASK"
