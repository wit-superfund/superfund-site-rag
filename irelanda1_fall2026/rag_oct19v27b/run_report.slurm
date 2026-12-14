#!/bin/bash
#SBATCH --job-name=rag_oct19v27b_report
#SBATCH --partition=cpu-preempt
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# COMPARISON.md + grading_sheet.csv from the answers/timing CSVs in results/.
set -euo pipefail
echo "host=$(hostname) date=$(date) job=$SLURM_JOB_ID"
source "$HOME/.venv_rag/bin/activate"
which python && python --version
OUT=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_oct19v27b/${RESULTS:-results}  # RESULTS: results folder name
[ "${SMOKE:-0}" = 1 ] && OUT="$OUT/smoke"
python /work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare/report.py --output_dir "$OUT"
