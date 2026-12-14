#!/bin/bash
#SBATCH --job-name=condense_par_work
#SBATCH --partition=cpu
#SBATCH --array=0-7
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# Same resources as the baseline run (8 tasks x 4 CPUs). Each task pulls work items from a shared queue.
set -euo pipefail
source scripts/common.sh
"$PY" --version
"$PY" scripts/parallel_condense.py work --pdf_dir "$PDF_DIR" --out_root "${NEW_ROOT:-$OUT/parallel_v2}" --chunk_pages 100
