#!/bin/bash
#SBATCH --job-name=blind_review_pdftext
#SBATCH --partition=cpu
#SBATCH --output=/work/pi_larsonj_wit_edu/superfund/project/superfund/blinded_rag_comparison_v3/logs/%x-%j.out
#SBATCH --error=/work/pi_larsonj_wit_edu/superfund/project/superfund/blinded_rag_comparison_v3/logs/%x-%j.err
#SBATCH --time=01:00:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G
set -euo pipefail
hostname; date
module load python/3.12.3 2>/dev/null || true
module list 2>&1 || true
source "$HOME/.venv_rag/bin/activate"
which python && python --version
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/blinded_rag_comparison_v3
python -I "$D/extract_site_text.py" \
  /work/pi_larsonj_wit_edu/superfund/project/superfund/five_sites \
  "$D/pdf_text" \
  MILLTOWN_RESERVOIR_SEDIMENTS SUMMITVILLE_MINE
date
