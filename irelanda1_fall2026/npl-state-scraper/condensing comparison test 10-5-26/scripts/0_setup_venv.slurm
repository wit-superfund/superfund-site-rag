#!/bin/bash
#SBATCH --job-name=condense_setup_venv
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source scripts/common.sh
[ -x "$PY" ] || python3 -m venv "$VENV"
"$PY" -m pip install --upgrade pip
"$PY" -m pip install pymupdf pypdf matplotlib markdown
"$PY" --version
"$PY" -c "import pymupdf, pypdf, matplotlib; print('pymupdf', pymupdf.__version__, '| pypdf', pypdf.__version__, '| matplotlib', matplotlib.__version__)"
