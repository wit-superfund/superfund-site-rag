#!/bin/bash
#SBATCH --job-name=cv2_final_report
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Re-run the cross-site report with the OCR rates, then the combined SUMMARY.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
"$PY" --version
"$PY" "$CODE/multisite_report.py" --multi_root "$MULTI" --ocr_summary "$OCR/ocr_summary.json"     --slurm_info "**Compute:** see logs/ for the SLURM jobs" > "$MULTI/report_stdout.txt"
"$PY" "$CODE/final_summary.py" --out "$OUT"
echo "final OK"
