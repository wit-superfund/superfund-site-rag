#!/bin/bash
#SBATCH --job-name=cumulis_scrape_all
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=4G
#SBATCH --time=2-00:00:00
#SBATCH --output=/scratch3/workspace/ergezerm_wit_edu-superfund/cumulis/all_status/logs/scrape_%j.out
#SBATCH --error=/scratch3/workspace/ergezerm_wit_edu-superfund/cumulis/all_status/logs/scrape_%j.err
#SBATCH --open-mode=append

# Scrapes every site in the site list (all NPL statuses), see cumulis_scrape_all.py.
# Arguments are passed through, e.g.: sbatch run_cumulis_scrape_all.slurm --limit 5
set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper

PYTHON=/work/pi_larsonj_wit_edu/superfund/env/superfund-scraper/bin/python
SCRIPT=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/cumulis_scrape_all.py
export PLAYWRIGHT_BROWSERS_PATH=/work/pi_larsonj_wit_edu/superfund/env/playwright-browsers

echo "Job started:  $(date)"
echo "Node:         $(hostname)"
echo "Python:       $($PYTHON --version)"

$PYTHON $SCRIPT "$@"

echo "Job finished: $(date)"
