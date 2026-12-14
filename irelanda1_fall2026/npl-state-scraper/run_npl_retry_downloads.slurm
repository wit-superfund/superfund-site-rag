#!/bin/bash
#SBATCH --job-name=npl_retry_downloads
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=12:00:00
#SBATCH --output=/scratch3/workspace/ergezerm_wit_edu-superfund/npl_state/logs/retry_download_%j.out
#SBATCH --error=/scratch3/workspace/ergezerm_wit_edu-superfund/npl_state/logs/retry_download_%j.err

set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper

PYTHON=/work/pi_larsonj_wit_edu/superfund/env/superfund-scraper/bin/python
SCRIPT=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/npl_retry_downloads.py

echo "Job started:  $(date)"
echo "Node:         $(hostname)"
echo "Python:       $($PYTHON --version)"

$PYTHON $SCRIPT "$@"

echo "Job finished: $(date)"
