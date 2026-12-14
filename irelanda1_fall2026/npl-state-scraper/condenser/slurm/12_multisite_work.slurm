#!/bin/bash
#SBATCH --job-name=cv2_multisite_work
#SBATCH --partition=cpu
#SBATCH --array=0-7
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=04:00:00
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# Same shape as the 10-5-26 parallel run (8 tasks x 4 CPUs). Every task walks the sites in order and claims
# work items from each site's shared queue, so tasks that finish one site move on to the next.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
"$PY" --version
while IFS=$'\t' read -r SITE STATE PDF_DIR; do
    echo "== $SITE ($STATE)"
    "$PY" "$CODE/parallel_condense.py" work --pdf_dir "$PDF_DIR" --out_root "$MULTI/$SITE" --chunk_pages "$CHUNK_PAGES"
done < "$MULTI/sites.tsv"
