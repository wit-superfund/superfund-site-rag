#!/bin/bash
#SBATCH --job-name=cv2_ocr_smoke
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --constraint=sm_75  # current PyTorch/cuDNN needs compute capability 7.5+ (2080 Ti or newer)
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=00:45:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# All three engines on 3 image-only + 2 reference pages from two documents. One GPU: docTR and Docling need it.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
export PATH="$OCR_ENV/bin:$PATH"
which python ocrmypdf tesseract; python --version
nvidia-smi --query-gpu=name,memory.total --format=csv; echo "CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES"
SMOKE="$OUT/logs/ocr_smoke"
rm -rf "$SMOKE"
python "$CODE/ocr_compare.py" prepare --out "$SMOKE" --pdf_dir "$BASE_PDF_DIR" --docs 05326189,05980250     --max_scan_pages 3 --ref_pages 2
for E in tesseract doctr docling; do
    python "$CODE/ocr_compare.py" run --out "$SMOKE" --engine "$E"
done
python "$CODE/ocr_compare.py" report --out "$SMOKE" > "$SMOKE/report_stdout.txt"
head -40 "$SMOKE/OCR_RESULTS.md"
echo "smoke OK"
