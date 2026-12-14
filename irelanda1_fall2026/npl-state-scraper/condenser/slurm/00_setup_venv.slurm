#!/bin/bash
#SBATCH --job-name=cv2_setup_venv
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Condenser venv. Same PyMuPDF/pypdf versions as the 10-5-26 run so times and output are comparable.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
[ -x "$PY" ] || python3 -m venv "$VENV"
"$PY" -m pip install --upgrade pip
"$PY" -m pip install pymupdf==1.28.2 pypdf==6.19.0 matplotlib markdown numpy
"$PY" --version
"$PY" -c "import pymupdf, pypdf, numpy; print('pymupdf', pymupdf.__version__, '| pypdf', pypdf.__version__, '| numpy', numpy.__version__)"
