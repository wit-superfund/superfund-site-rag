#!/bin/bash
#SBATCH --job-name=rag_oct19v27b
#SBATCH --partition=gpu-preempt
#SBATCH --gres=gpu:1
#SBATCH --constraint=vram102|vram143
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=10:00:00
#SBATCH --array=0-2
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# Original PDFs (pypdf at index time) vs condensed text (pymupdf, clean/text after the 10-16-26 re-clean),
# answered by gemma4-27b (= google/gemma-4-31B-it in benchmark_rag.LLM_MODELS). One task per site
# (line i+1 of ../rag_condensed_compare/sites.tsv). Same embeddings, chunking, top-k, prompt and 50-page cap
# as rag_condensed_compare/rag_oct19 (gemma4-12b), so the two runs differ only in the LLM (and condenser).
# >80 GB GPU: 31B in bf16 (59 GB) + e5-mistral-7b (14 GB) do not fit an 80 GB card with activations.
# SMOKE=1: Milltown only (--array=2), 3 pages per doc, results in results/smoke.
set -euo pipefail
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_oct19v27b
CODE=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare
FIVE=/work/pi_larsonj_wit_edu/superfund/project/superfund/five_sites
CONDENSED="/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condensing mining 10-15-26/multisite"
SCR=/scratch3/workspace/ergezerm_wit_edu-superfund/rag_oct19v27b   # FAISS indexes (separate from rag_oct19's)
OUT="$D/results"
MAXP=50
if [ "${SMOKE:-0}" = 1 ]; then OUT="$OUT/smoke"; MAXP=3; fi
echo "host=$(hostname) date=$(date) job=$SLURM_ARRAY_JOB_ID task=$SLURM_ARRAY_TASK_ID"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
module load python/3.12.3 2>/dev/null || true
module list 2>&1
source "$HOME/.venv_rag/bin/activate"
which python && python --version
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}" MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
IFS=$'\t' read -r SITE FOLDER NAME < <(sed -n "$(( SLURM_ARRAY_TASK_ID + 1 ))p" "$CODE/sites.tsv")
mkdir -p "$SCR/indexes" "$OUT"
python "$CODE/compare_rag.py" --site "$SITE" --site_name "$NAME" --sources pdf condensed \
    --pdf_dir "$FIVE/$FOLDER" --condensed_root "$CONDENSED" --condenser pymupdf \
    --questions_file "$CODE/questions_mining.txt" --embed_model e5-mistral-7b --llm_model gemma4-27b \
    --max_pages "$MAXP" --index_dir "$SCR/indexes" --output_dir "$OUT"
echo "finished $(date)"
