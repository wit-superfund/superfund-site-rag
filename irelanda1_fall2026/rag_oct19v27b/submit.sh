#!/bin/bash
# ./submit.sh smoke   Milltown, 3 pages per doc, both sources (check logs/ and results/smoke/COMPARISON.md)
# ./submit.sh full    Anaconda, Butte, Milltown x original PDFs / condensed (pymupdf), gemma4-27b, then the report
set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/rag_oct19v27b
mkdir -p logs results
if [ "${1:-}" = smoke ]; then
    J=$(sbatch --parsable --array=2 --time=01:00:00 --export=ALL,SMOKE=1 run_compare.slurm)
    R=$(sbatch --parsable --dependency=afterok:$J --export=ALL,SMOKE=1 run_report.slurm)
elif [ "${1:-}" = full ]; then
    J=$(sbatch --parsable run_compare.slurm)
    R=$(sbatch --parsable --dependency=afterok:$J run_report.slurm)
else
    echo "usage: $0 smoke|full"; exit 1
fi
echo "compare=$J report=$R"
