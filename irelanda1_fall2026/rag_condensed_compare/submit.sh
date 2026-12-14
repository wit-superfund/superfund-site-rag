#!/bin/bash
# ./submit.sh smoke   Milltown, 3 pages per doc, both sources (check logs/ and output/.../smoke/COMPARISON.md)
# ./submit.sh full    Anaconda, Butte, Milltown x original PDFs / condensed, then the report
# CONDENSER=pymupdf RESULTS=results_pymupdf ./submit.sh full   another condenser, separate results folder
set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/rag_condensed_compare
if [ "${1:-}" = smoke ]; then
    J=$(sbatch --parsable --array=2 --time=01:00:00 --export=ALL,SMOKE=1 run_compare.slurm)
    R=$(sbatch --parsable --dependency=afterok:$J --export=ALL,SMOKE=1 run_report.slurm)
else
    J=$(sbatch --parsable run_compare.slurm)
    R=$(sbatch --parsable --dependency=afterok:$J run_report.slurm)
fi
echo "compare=$J report=$R"
