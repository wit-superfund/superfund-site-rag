#!/bin/bash
#SBATCH --job-name=rag_cmp
#SBATCH --partition=gpu-preempt
#SBATCH --gres=gpu:1
#SBATCH --constraint=vram80|vram102|vram143
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=08:00:00
#SBATCH --array=0-2
#SBATCH --output=logs/%x-%A_%a.out
#SBATCH --error=logs/%x-%A_%a.err
# One task per site (line i+1 of sites.tsv); each runs original PDFs then condensed text on the same GPU.
# 80 GB-class GPU: gemma4-12b + e5-mistral-7b spill out of a 46 GB L40S. SMOKE=1: 3 pages/doc, --array=2 (Milltown).
set -euo pipefail
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare
FIVE=/work/pi_larsonj_wit_edu/superfund/project/superfund/five_sites
CONDENSED="/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condensing mining 10-15-26/multisite"
SCR=/scratch3/workspace/ergezerm_wit_edu-superfund/rag_condensed_compare
OUT=/work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare/${RESULTS:-results}  # RESULTS: output folder name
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
IFS=$'\t' read -r SITE FOLDER NAME < <(sed -n "$(( SLURM_ARRAY_TASK_ID + 1 ))p" "$D/sites.tsv")
mkdir -p "$SCR/indexes" "$OUT"
python "$D/compare_rag.py" --site "$SITE" --site_name "$NAME" --sources pdf condensed \
    --pdf_dir "$FIVE/$FOLDER" --condensed_root "$CONDENSED" --condenser "${CONDENSER:-pymupdf_smart}" \
    --questions_file "$D/questions_mining.txt" --embed_model e5-mistral-7b --llm_model gemma4-12b \
    --max_pages "$MAXP" --index_dir "$SCR/indexes" --output_dir "$OUT"
echo "finished $(date)"
