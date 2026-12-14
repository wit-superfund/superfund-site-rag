#!/bin/bash
#SBATCH --job-name=cerclis_scrape_all
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=2-00:00:00
#SBATCH --output=/scratch3/workspace/ergezerm_wit_edu-superfund/cerclis_2013/logs/scrape_%j.out
#SBATCH --error=/scratch3/workspace/ergezerm_wit_edu-superfund/cerclis_2013/logs/scrape_%j.err
#SBATCH --open-mode=append
#SBATCH --requeue

# Lists the SEMSPUB documents of every CERCLIS 2013 site (all statuses), see cerclis_scrape_all.py.
# Resumable: progress.csv records each finished site, so a requeued or resubmitted job continues.
# Arguments are passed through, e.g.: sbatch run_cerclis_scrape_all.slurm --limit 50
# One job at a time: SEMSPUB mixes up simultaneous requests, so don't run two of these at once.
set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper

PYTHON=/work/pi_larsonj_wit_edu/superfund/env/superfund-scraper/bin/python
SCRIPT=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/cerclis_scrape_all.py

echo "Job started:  $(date)"
echo "Node:         $(hostname)"
echo "Python:       $($PYTHON --version)"

$PYTHON $SCRIPT "$@"

echo "Job finished: $(date)"
