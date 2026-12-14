#!/bin/bash
#SBATCH --job-name=cvm_prepare
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/mining/env.sh
"$PY" --version
"$PY" "$CODE/prepare_mining.py" --five_sites "$FIVE_SITES" --npl_csv "$NPL_CSV" --out "$OUT"
cat "$MULTI/sites.csv"
