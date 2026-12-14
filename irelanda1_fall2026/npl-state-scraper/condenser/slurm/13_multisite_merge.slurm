#!/bin/bash
#SBATCH --job-name=cv2_multisite_merge
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# 32G: duplicate detection holds a whole site's shingle sets in memory.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
"$PY" --version
export SLURM_INFO="**Compute:** parallel pipeline, SLURM array of 8 tasks x 4 CPUs (job ${WORK_JOB:-?}) + merge job $SLURM_JOB_ID"
while IFS=$'\t' read -r SITE STATE PDF_DIR; do
    finish_site "$MULTI" "$SITE" "$PDF_DIR" "$MULTI/sites.csv"
done < "$MULTI/sites.tsv"
"$PY" "$CODE/multisite_report.py" --multi_root "$MULTI" --slurm_info "$SLURM_INFO" > "$MULTI/report_stdout.txt"
echo "merge OK"
