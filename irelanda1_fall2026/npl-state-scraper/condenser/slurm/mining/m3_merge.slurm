#!/bin/bash
#SBATCH --job-name=cvm_merge
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=64G
#SBATCH --time=06:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# 64G: duplicate detection holds a whole site's shingle sets in memory (Silver Bow Creek is 13 GB of PDFs).
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/mining/env.sh
"$PY" --version
export SLURM_INFO="**Compute:** SLURM array of 16 tasks x 4 CPUs (job ${WORK_JOB:-?}) + merge job $SLURM_JOB_ID"
while IFS=$'\t' read -r SITE STATE PDF_DIR; do
    finish_site "$MULTI" "$SITE" "$PDF_DIR" "$MULTI/sites.csv"
done < "$MULTI/sites.tsv"
"$PY" "$CODE/multisite_report.py" --multi_root "$MULTI" --slurm_info "$SLURM_INFO" > "$MULTI/report_stdout.txt"
echo "merge OK"
