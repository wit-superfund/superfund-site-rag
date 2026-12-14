#!/bin/bash
#SBATCH --job-name=condense_report
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=00:30:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source scripts/common.sh
"$PY" -c "import markdown" 2>/dev/null || "$PY" -m pip install -q markdown
VERS=$("$PY" -c "import json,pymupdf,pypdf;print(json.dumps({'pymupdf':pymupdf.__version__,'pypdf':pypdf.__version__}))")
INFO="**Compute:** SLURM array of $NSHARDS tasks x 4 CPUs on partition cpu (job ${CONDENSE_JOB:-?})"
"$PY" scripts/build_report.py --out_root "$OUT" --pdf_dir "$PDF_DIR" --versions "$VERS" --slurm_info "$INFO" > logs/report_stdout.txt
echo "report OK"; ls -la "$OUT"
