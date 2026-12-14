#!/bin/bash
#SBATCH --job-name=cv2_select_sites
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
"$PY" --version
"$PY" "$CODE/select_sites.py" --master_csv "$MASTER_CSV" --npl_csv "$NPL_CSV" --pdf_root "$WS/cumulis/pdfs" --out "$MULTI"
