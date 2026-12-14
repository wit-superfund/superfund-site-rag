#!/bin/bash
# Submit the whole chain; each step runs only if the previous one succeeded.
set -euo pipefail
cd "/scratch3/workspace/ergezerm_wit_edu-superfund/condensing comparison test 10-5-26"
J0=$(sbatch --parsable scripts/0_setup_venv.slurm)
J1=$(sbatch --parsable --dependency=afterok:$J0 scripts/1_smoke_test.slurm)
J2=$(sbatch --parsable --dependency=afterok:$J1 scripts/2_condense.slurm)
J3=$(sbatch --parsable --dependency=afterok:$J2 --export=ALL,CONDENSE_JOB=$J2 scripts/3_report.slurm)
echo "setup=$J0 smoke=$J1 condense=$J2 report=$J3"
