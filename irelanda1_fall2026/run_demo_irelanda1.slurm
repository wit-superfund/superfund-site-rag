#!/bin/bash
#SBATCH --job-name=rag_demo
#SBATCH --partition=gpu-preempt
#SBATCH --gres=gpu:1
#SBATCH --constraint="a100|l40s"
#SBATCH --cpus-per-task=4
#SBATCH --mem=64G
#SBATCH --time=4:00:00
#SBATCH --output=logs/demo_%j.out
#SBATCH --error=logs/demo_%j.err

set -e
mkdir -p logs

WORK_DIR="/work/pi_larsonj_wit_edu/superfund/project/superfund"
cd "$WORK_DIR"

echo "Job started: $(date)"
echo "Node: $SLURMD_NODENAME"
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader

source "$HOME/.venv_rag/bin/activate"

# Fast demo defaults
export RAG_DEMO_LLM="gemma3-12b"
export RAG_DEMO_MAX_NEW_TOKENS=256
export RAG_DEMO_TOP_K=4
export RAG_DEMO_INDEXED_ONLY=1
export RAG_DEMO_EMBED_BATCH=4

# Install gradio if needed
pip install -q gradio

echo ""
echo "=========================================="
echo "Starting demo... watch for public URL below"
echo "=========================================="
echo ""

python demo.py

echo "Job finished: $(date)"
