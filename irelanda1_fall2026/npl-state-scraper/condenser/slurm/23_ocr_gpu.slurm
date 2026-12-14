#!/bin/bash
#SBATCH --job-name=cv2_ocr_gpu
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --constraint=sm_75  # current PyTorch/cuDNN needs compute capability 7.5+ (2080 Ti or newer)
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=05:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# docTR and Docling in the same job so both are timed on the same GPU. 1 GPU is all either uses.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
export PATH="$OCR_ENV/bin:$PATH"
which python ocrmypdf tesseract; python --version
nvidia-smi --query-gpu=name,memory.total --format=csv; echo "CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES"
python "$CODE/ocr_compare.py" run --out "$OCR" --engine doctr
python "$CODE/ocr_compare.py" run --out "$OCR" --engine docling
