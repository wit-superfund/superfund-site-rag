#!/bin/bash
#SBATCH --job-name=cv2_multisite_smoke
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=00:45:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Whole multi-site path on a few documents: baseline site with the known duplicate pairs (cleaning must
# flag 2 of the 3; the third pair's partner isn't included), plus the 3 smallest PDFs of the first new site.
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/common.sh
"$PY" --version
SMOKE="$OUT/logs/multisite_smoke"
rm -rf "$SMOKE"; mkdir -p "$SMOKE"
head -3 "$MULTI/sites.csv" > "$SMOKE/sites.csv"
IFS=$'\t' read -r S1 _ D1 < <(sed -n 1p "$MULTI/sites.tsv")
IFS=$'\t' read -r S2 _ D2 < <(sed -n 2p "$MULTI/sites.tsv")
DOCS=05140944,05207132,05924593,05216809,05965230
"$PY" "$CODE/parallel_condense.py" work --pdf_dir "$D1" --out_root "$SMOKE/$S1" --chunk_pages 20 --docs "$DOCS"
"$PY" "$CODE/parallel_condense.py" work --pdf_dir "$D2" --out_root "$SMOKE/$S2" --chunk_pages 20 --max_docs 3
CHUNK_PAGES=20 finish_site "$SMOKE" "$S1" "$D1" "$SMOKE/sites.csv" --docs "$DOCS"
CHUNK_PAGES=20 finish_site "$SMOKE" "$S2" "$D2" "$SMOKE/sites.csv" --max_docs 3
"$PY" "$CODE/multisite_report.py" --multi_root "$SMOKE" > "$SMOKE/report_stdout.txt"
cat "$SMOKE/$S1/pymupdf/clean/clean_summary.json"
grep -h "selective" "$SMOKE/$S1/SUMMARY.md" | head -3
echo "smoke OK"
