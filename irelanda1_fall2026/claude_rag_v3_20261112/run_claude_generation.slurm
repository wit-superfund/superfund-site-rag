#!/bin/bash
#SBATCH --job-name=claude_rag_generate
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=2G
#SBATCH --time=02:00:00
#SBATCH --output=/work/pi_larsonj_wit_edu/superfund/project/superfund/claude_rag_v3_20261112/logs/%x-%j.out
#SBATCH --error=/work/pi_larsonj_wit_edu/superfund/project/superfund/claude_rag_v3_20261112/logs/%x-%j.err
# CPU only: generation is an HTTPS API call. Extra args pass through (e.g. --runs 1 --max_questions 1).
set -euo pipefail
D=/work/pi_larsonj_wit_edu/superfund/project/superfund/claude_rag_v3_20261112
KEY_FILE="${ANTHROPIC_KEY_FILE:-$HOME/.config/anthropic/api_key}"
hostname; date
module load python/3.12.3 2>/dev/null || true
module list 2>&1 || true
source "$HOME/.venv_claude_rag/bin/activate"
which python && python --version
if [ -z "${ANTHROPIC_API_KEY:-}" ]; then
    [ -r "$KEY_FILE" ] || { echo "No ANTHROPIC_API_KEY and no readable $KEY_FILE" >&2; exit 2; }
    ANTHROPIC_API_KEY="$(tr -d '[:space:]' < "$KEY_FILE")"
    export ANTHROPIC_API_KEY
fi
python "$D/run_claude_generation.py" "$@"
date
