#!/bin/bash
# step 1: ./submit_mining.sh smoke   step 2 (after checking the smoke log): ./submit_mining.sh full
set -euo pipefail
S=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/mining
OUT="/scratch3/workspace/ergezerm_wit_edu-superfund/condensing mining 10-15-26"
mkdir -p "$OUT/logs"; cd "$OUT"
if [ "${1:-}" = smoke ]; then
    J0=$(sbatch --parsable "$S/m0_prepare.slurm")
    J1=$(sbatch --parsable --dependency=afterok:$J0 "$S/m1_smoke.slurm")
    echo "prepare=$J0 smoke=$J1"
else
    J2=$(sbatch --parsable "$S/m2_work.slurm")
    J3=$(sbatch --parsable --dependency=afterok:$J2 --export=ALL,WORK_JOB=$J2 "$S/m3_merge.slurm")
    J4=$(sbatch --parsable --dependency=afterok:$J3 "$S/m4_copy.slurm")
    echo "work=$J2 merge=$J3 copy=$J4"
fi
