#!/bin/bash
#SBATCH --job-name=claude_rag_replay_l2
#SBATCH --partition=gpu-preempt,gpu,gpu-preempt-highvram
#SBATCH --gres=gpu:1
#SBATCH --constraint=vram40|vram48|vram80|vram102|vram143
#SBATCH --cpus-per-task=4
#SBATCH --mem=48G
#SBATCH --time=00:40:00
#SBATCH --output=/work/pi_larsonj_wit_edu/superfund/project/superfund/claude_rag_v3_20261112/logs/%x-%j.out
#SBATCH --error=/work/pi_larsonj_wit_edu/superfund/project/superfund/claude_rag_v3_20261112/logs/%x-%j.err
# Any >=40 GB GPU (Qwen3-8B fp32 ~32 GB); query scores are checked against L2 to 0.0015.
set -euo pipefail
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/claude_rag_v3_20261112
hostname; date
module load python/3.12.3 2>/dev/null || true
module list 2>&1 || true
source "$HOME/.venv_rag/bin/activate"
which python && python --version
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}" MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
python "$D/replay_l2_retrieval.py"
date
