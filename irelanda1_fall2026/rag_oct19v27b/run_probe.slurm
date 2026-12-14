#!/bin/bash
#SBATCH --job-name=rag_oct19v27b_probe
#SBATCH --partition=gpu-preempt
#SBATCH --gres=gpu:1
#SBATCH --constraint=vram80|vram102|vram143
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=03:00:00
#SBATCH --array=0-2
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# Strict (current) vs partial-answer prompt, gemma4-12b and gemma4-27b (31B), on the saved rag_oct19v27b
# indexes (original PDFs/pypdf and condensed/pymupdf). Same top-6 chunks per question; each also asked in
# original, reversed and shuffled source order. One task per site (line i+1 of ../rag_condensed_compare/sites.tsv).
# 80 GB is enough here: the embedding model is freed before the LLMs load, one LLM at a time.
set -euo pipefail
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_oct19v27b
CODE=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare
IDX=/scratch3/workspace/ergezerm_wit_edu-superfund/rag_oct19v27b/indexes
echo "host=$(hostname) date=$(date) job=$SLURM_ARRAY_JOB_ID task=$SLURM_ARRAY_TASK_ID"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
module load python/3.12.3 2>/dev/null || true
module list 2>&1
source "$HOME/.venv_rag/bin/activate"
which python && python --version
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}" MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
IFS=$'\t' read -r SITE FOLDER NAME < <(sed -n "$(( SLURM_ARRAY_TASK_ID + 1 ))p" "$CODE/sites.tsv")
mkdir -p "$D/probe"
python "$CODE/probe_answers.py" --site_name "$NAME" \
    --indexes "pdf=$IDX/${SITE}_pdf-pypdf_e5-mistral-7b" "condensed=$IDX/${SITE}_condensed-pymupdf_e5-mistral-7b" \
    --questions_file "$CODE/questions_mining.txt" --llm_models gemma4-12b gemma4-27b \
    --output "$D/probe/probe_${SITE}.csv"
echo "finished $(date)"
