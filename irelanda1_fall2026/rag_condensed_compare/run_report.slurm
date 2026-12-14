#!/bin/bash
#SBATCH --job-name=rag_cmp_report
#SBATCH --partition=cpu-preempt
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source "$HOME/.venv_rag/bin/activate"
which python && python --version
OUT=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare/${RESULTS:-results}  # RESULTS: output folder name
[ "${SMOKE:-0}" = 1 ] && OUT="$OUT/smoke"
python /work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare/report.py --output_dir "$OUT"
