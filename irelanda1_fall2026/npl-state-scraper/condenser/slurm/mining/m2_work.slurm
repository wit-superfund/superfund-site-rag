#!/bin/bash
#SBATCH --job-name=cvm_work
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=08:00:00
#SBATCH --array=0-15
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# 16 tasks x 4 CPUs claim page chunks from each site's shared queue (as in 12_multisite_work).
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/mining/env.sh
"$PY" --version
while IFS=$'\t' read -r SITE STATE PDF_DIR; do
    echo "== $SITE ($STATE)"
    "$PY" "$CODE/parallel_condense.py" work --pdf_dir "$PDF_DIR" --out_root "$MULTI/$SITE" --chunk_pages "$CHUNK_PAGES"
done < "$MULTI/sites.tsv"
