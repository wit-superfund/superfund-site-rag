#!/bin/bash
#SBATCH --job-name=rag_aj_extra
#SBATCH --partition=gpu-preempt
#SBATCH --gres=gpu:1
#SBATCH --constraint=vram102|vram143
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --array=0-2
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# 10 questions per site (Q0-Q4 shared, Q5-Q9 site-specific from rag_aj_extra_questions_10-22-26.csv), original
# PDFs vs condensed (pymupdf), gemma4-27b (31B) with the partial-answer prompt. Reuses the FAISS indexes saved by
# run_compare.slurm, so nothing is re-embedded. >80 GB GPU: the two models alone take 76.8 GB.
set -euo pipefail
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_oct19v27b
CODE=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare
FIVE=/work/pi_larsonj_wit_edu/superfund/project/superfund/five_sites
CONDENSED="/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condensing mining 10-15-26/multisite"
IDX=/scratch3/workspace/ergezerm_wit_edu-superfund/rag_oct19v27b/indexes
OUT="$D/results_extra_10-22-26"
echo "host=$(hostname) date=$(date) job=$SLURM_ARRAY_JOB_ID task=$SLURM_ARRAY_TASK_ID"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
module load python/3.12.3 2>/dev/null || true
module list 2>&1
source "$HOME/.venv_rag/bin/activate"
which python && python --version
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}" MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
IFS=$'\t' read -r SITE FOLDER NAME < <(sed -n "$(( SLURM_ARRAY_TASK_ID + 1 ))p" "$CODE/sites.tsv")
mkdir -p "$OUT"
python "$CODE/compare_rag.py" --site "$SITE" --site_name "$NAME" --sources pdf condensed \
    --pdf_dir "$FIVE/$FOLDER" --condensed_root "$CONDENSED" --condenser pymupdf \
    --questions_file "$D/questions/$SITE.txt" --embed_model e5-mistral-7b --llm_model gemma4-27b \
    --prompt partial --reuse_index --max_pages 50 --index_dir "$IDX" --output_dir "$OUT"
echo "finished $(date)"
