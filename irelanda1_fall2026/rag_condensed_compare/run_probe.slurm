#!/bin/bash
#SBATCH --job-name=rag_probe
#SBATCH --partition=gpu-preempt
#SBATCH --gres=gpu:1
#SBATCH --constraint=vram80|vram102|vram143
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Anaconda: same retrieved chunks, re-asked with current vs partial-answer prompt, 3 source orders,
# gemma4-12b then gemma4-27b (31B). Uses the indexes saved by the pymupdf_smart run (copied 17:52).
set -euo pipefail
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare
IDX=/scratch3/workspace/ergezerm_wit_edu-superfund/rag_condensed_compare/indexes
echo "host=$(hostname) date=$(date) job=$SLURM_JOB_ID"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
module load python/3.12.3 2>/dev/null || true
module list 2>&1
source "$HOME/.venv_rag/bin/activate"
which python && python --version
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}" HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
python "$D/probe_answers.py" --site_name "Anaconda Co. Smelter" \
    --indexes "pdf=$IDX/MTD093291656_pdf-pypdf_e5-mistral-7b" "condensed_smart=$IDX/MTD093291656_condensed-pymupdf_smart_e5-mistral-7b" \
    --questions_file "$D/questions_mining.txt" --llm_models gemma4-12b gemma4-27b \
    --output "$D/results_probe/probe_anaconda.csv"
echo "finished $(date)"
