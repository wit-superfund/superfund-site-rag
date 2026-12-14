#!/bin/bash
#SBATCH --job-name=semspub_catalog
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=2-00:00:00
#SBATCH --output=/scratch3/workspace/ergezerm_wit_edu-superfund/semspub_catalog/logs/%x_%j.out
#SBATCH --error=/scratch3/workspace/ergezerm_wit_edu-superfund/semspub_catalog/logs/%x_%j.err
#SBATCH --open-mode=append

# Scrapes SEMSPUB from its region collection lists, see semspub_catalog_scrape.py.
# Arguments are passed through, e.g.: sbatch run_semspub_catalog_scrape.slurm all
# Every step resumes, so a rerun after a time limit / node failure continues where it stopped.
set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper

PYTHON=/work/pi_larsonj_wit_edu/superfund/env/superfund-scraper/bin/python

echo "Job started:  $(date)"
echo "Node:         $(hostname)"
echo "Python:       $(command -v $PYTHON) $($PYTHON --version)"

$PYTHON semspub_catalog_scrape.py "$@"

echo "Job finished: $(date)"
