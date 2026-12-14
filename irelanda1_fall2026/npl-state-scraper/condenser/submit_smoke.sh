#!/bin/bash
# Step 1: build both environments, pick the sites, and smoke-test the multi-site and OCR paths.
# Review logs/ (in the output folder) before running submit_full.sh.
set -euo pipefail
S=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm
OUT="/scratch3/workspace/ergezerm_wit_edu-superfund/condensing v2 10-6-26"
mkdir -p "$OUT/logs"
cd "$OUT"
J0=$(sbatch --parsable "$S/00_setup_venv.slurm")
J1=$(sbatch --parsable "$S/01_setup_ocr_env.slurm")
J10=$(sbatch --parsable --dependency=afterok:$J0 "$S/10_select_sites.slurm")
J11=$(sbatch --parsable --dependency=afterok:$J10 "$S/11_multisite_smoke.slurm")
J20=$(sbatch --parsable --dependency=afterok:$J1 "$S/20_ocr_smoke.slurm")
echo "venv=$J0 ocr_env=$J1 select_sites=$J10 multisite_smoke=$J11 ocr_smoke=$J20"
