#!/bin/bash
#SBATCH --job-name=cv2_ocr_prepare
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
export PATH="$OCR_ENV/bin:$PATH"
which python ocrmypdf tesseract; python --version
python "$CODE/ocr_compare.py" prepare --out "$OCR" --pdf_dir "$BASE_PDF_DIR" --docs "$SCANNED_DOCS"     --chunk_pages 100 --ref_pages 8
