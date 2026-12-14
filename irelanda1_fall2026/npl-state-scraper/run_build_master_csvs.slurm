#!/bin/bash
#SBATCH --job-name=build_master_csvs
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch3/workspace/ergezerm_wit_edu-superfund/npl_state/logs/build_master_csvs_%j.out
#SBATCH --error=/scratch3/workspace/ergezerm_wit_edu-superfund/npl_state/logs/build_master_csvs_%j.err

set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper

PYTHON=/work/pi_larsonj_wit_edu/superfund/env/superfund-scraper/bin/python

echo "Job started:  $(date)"
echo "Node:         $(hostname)"
echo "Python:       $($PYTHON --version)"

$PYTHON build_master_csvs.py "$@"

echo "Job finished: $(date)"
