#!/bin/bash
#SBATCH --job-name=cvm_copy
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=2
#SBATCH --mem=4G
#SBATCH --time=02:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Copy results to /work next to the 10-5-26 folder (work-queue scratch files stay on scratch).
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/mining/env.sh
mkdir -p "$DEST"
rsync -a --exclude 'parts/' --exclude 'queue/' --exclude 'shards/' "$OUT/multisite" "$OUT/mining_titles.csv" "$OUT/logs" "$DEST/"
du -sh "$DEST"
echo "copy OK"
