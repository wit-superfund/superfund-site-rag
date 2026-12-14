#!/bin/bash
#SBATCH --job-name=cv2_ocr_tesseract
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=03:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# 8 cores: OCRmyPDF runs one Tesseract per page in parallel (--jobs 8). ~1,700 pages.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
export PATH="$OCR_ENV/bin:$PATH"
which python ocrmypdf tesseract; python --version
export OMP_THREAD_LIMIT=1  # one thread per Tesseract process; parallelism comes from --jobs
python "$CODE/ocr_compare.py" run --out "$OCR" --engine tesseract
