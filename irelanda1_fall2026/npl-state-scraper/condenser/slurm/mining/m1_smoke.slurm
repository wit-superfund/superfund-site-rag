#!/bin/bash
#SBATCH --job-name=cvm_smoke
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:45:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Whole path on the 3 smallest PDFs of the first two sites.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/mining/env.sh
"$PY" --version
SMOKE="$OUT/logs/smoke"
rm -rf "$SMOKE"; mkdir -p "$SMOKE"
head -3 "$MULTI/sites.csv" > "$SMOKE/sites.csv"
for n in 1 2; do
    IFS=$'\t' read -r S _ D < <(sed -n ${n}p "$MULTI/sites.tsv")
    "$PY" "$CODE/parallel_condense.py" work --pdf_dir "$D" --out_root "$SMOKE/$S" --chunk_pages 20 --max_docs 3
    CHUNK_PAGES=20 finish_site "$SMOKE" "$S" "$D" "$SMOKE/sites.csv" --max_docs 3
    ls "$SMOKE/$S/pymupdf_smart/clean/text"
done
"$PY" "$CODE/multisite_report.py" --multi_root "$SMOKE" > "$SMOKE/report_stdout.txt"
echo "smoke OK"
