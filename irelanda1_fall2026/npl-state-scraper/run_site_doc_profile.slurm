#!/bin/bash
#SBATCH --job-name=site_doc_profile
#SBATCH --partition=cpu-preempt
#SBATCH --cpus-per-task=1
#SBATCH --mem=8G
#SBATCH --time=01:00:00
#SBATCH --output=/scratch3/workspace/ergezerm_wit_edu-superfund/site_doc_profiles/logs/%x-%j.out
#SBATCH --error=/scratch3/workspace/ergezerm_wit_edu-superfund/site_doc_profiles/logs/%x-%j.err
# Usage: sbatch run_site_doc_profile.slurm --out <dir> [--sites ID,ID] [--states MT,ID] [--limit N]
set -euo pipefail
cd /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper
PYTHON=/work/pi_larsonj_wit_edu/superfund/env/superfund-scraper/bin/python
echo "Job started: $(date)"; echo "Node: $(hostname)"; echo "Python: $(which $PYTHON) $($PYTHON --version)"
$PYTHON site_doc_profile.py "$@"
echo "Job finished: $(date)"
