# Shared settings for the condenser comparison jobs (sourced by each .slurm file)
OUT="/scratch3/workspace/ergezerm_wit_edu-superfund/condensing comparison test 10-5-26"
PDF_DIR="/scratch3/workspace/ergezerm_wit_edu-superfund/cumulis/pdfs/IL/ILD981000417"
VENV="$OUT/.venv"
PY="$VENV/bin/python"
NSHARDS=8
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
echo "host=$(hostname) date=$(date) job=${SLURM_JOB_ID:-} task=${SLURM_ARRAY_TASK_ID:-}"
module load python/3.12.3
module list 2>&1
