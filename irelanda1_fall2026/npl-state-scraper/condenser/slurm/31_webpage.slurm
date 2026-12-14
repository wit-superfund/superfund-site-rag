#!/bin/bash
#SBATCH --job-name=cv2_webpage
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=1
#SBATCH --mem=4G
#SBATCH --time=00:20:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Summary web page: inlines the results into webpage_template.html and renders the sample document's pages.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
"$PY" --version
rm -rf "$OUT/webpage"
mkdir -p "$OUT/webpage"
"$PY" "$CODE/build_webpage.py" --out_root "$OUT" --pdf_dir "$BASE_PDF_DIR" --doc 05980250 \
    --template "$CODE/webpage_template.html" --dest "$OUT/webpage"
ls -la "$OUT/webpage" | head
