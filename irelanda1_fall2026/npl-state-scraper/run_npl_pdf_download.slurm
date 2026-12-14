#!/bin/bash
#SBATCH --job-name=npl_pdf_download
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=2-00:00:00
#SBATCH --output=/scratch3/workspace/ergezerm_wit_edu-superfund/npl_state/logs/download_%j.out
#SBATCH --error=/scratch3/workspace/ergezerm_wit_edu-superfund/npl_state/logs/download_%j.err

set -e
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper

PYTHON=/work/pi_larsonj_wit_edu/superfund/env/superfund-scraper/bin/python
SCRIPT=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/npl_pdf_download.py

echo "Job started:  $(date)"
echo "Node:         $SLURMD_NODENAME"
echo "Python:       $($PYTHON --version)"

$PYTHON $SCRIPT "$@"

echo "Job finished: $(date)"
