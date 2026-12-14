#!/bin/bash
#SBATCH --job-name=cv2_setup_ocr
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# OCR env: Tesseract + OCRmyPDF from conda-forge (no system/module Tesseract on Unity), Docling and docTR
# from pip. Then loads each engine once so its models are downloaded here, not inside the timed jobs.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
module load conda/latest
module list 2>&1
[ -x "$OCR_PY" ] || conda create -y -p "$OCR_ENV" -c conda-forge python=3.11 ocrmypdf tesseract
"$OCR_PY" -m pip install --upgrade pip
"$OCR_PY" -m pip install pymupdf==1.28.2 pypdf==6.19.0 matplotlib markdown numpy rapidfuzz docling python-doctr
export PATH="$OCR_ENV/bin:$PATH"
which python ocrmypdf tesseract
python --version; ocrmypdf --version; tesseract --version | head -1; tesseract --list-langs
cd "$CODE"
python - <<'PY'
import os, tempfile
import ocr_compare as o
for name in ("doctr", "docling"):
    _, meta = o.ENGINES[name](1, tempfile.gettempdir())
    print(name, "ready:", meta)
PY
