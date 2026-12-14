#!/bin/bash
#SBATCH --job-name=cvm_reclean
#SBATCH --partition=cpu-preempt
#SBATCH --requeue
#SBATCH --cpus-per-task=2
#SBATCH --mem=64G
#SBATCH --time=04:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
# Re-run only the clean step with the 10-16-26 defaults (headers/footers kept, duplicates need
# Jaccard >= 0.98 and lengths within 5%), then the cross-site report, then copy the clean folders to /work.
# text/ and pages.jsonl are not touched. 64G: duplicate detection holds a whole site's shingle sets.
# Submit from the output folder: cd "$OUT" && sbatch .../m5_reclean.slurm
set -euo pipefail
source /work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm/mining/env.sh
"$PY" --version
OLD="$OUT/reclean_10-16-26/old_summaries"
mkdir -p "$OLD"
while IFS=$'\t' read -r SITE STATE PDF_DIR; do
    for m in pymupdf pymupdf_smart pymupdf_tables pypdf; do
        d="$MULTI/$SITE/$m"
        [ -f "$d/clean/clean_summary.json" ] && cp -n "$d/clean/clean_summary.json" "$OLD/${SITE}_$m.json"
        "$PY" "$CODE/clean_dataset.py" --site_out "$MULTI/$SITE" --model "$m" --site "$SITE" \
            --master_csv "$MASTER_CSV" > "$d/clean_stdout.txt"
        "$PY" -c "import json,sys; d=json.load(open(sys.argv[1])); print(sys.argv[2], sys.argv[3], 'dropped', d['docs_dropped'], 'docs', d['pages_dropped'], 'pages; lines removed', d['lines_removed'])" \
            "$d/clean/clean_summary.json" "$SITE" "$m"
    done
done < "$MULTI/sites.tsv"
"$PY" "$CODE/multisite_report.py" --multi_root "$MULTI" --slurm_info "**Re-clean:** job $SLURM_JOB_ID (10-16-26 clean defaults)" \
    > "$MULTI/report_stdout.txt"
# mirror each regenerated clean/ folder (--delete limited to clean/, so /work matches scratch), then the reports
while IFS=$'\t' read -r SITE STATE PDF_DIR; do
    for m in pymupdf pymupdf_smart pymupdf_tables pypdf; do
        mkdir -p "$DEST/multisite/$SITE/$m"
        rsync -a --delete "$MULTI/$SITE/$m/clean/" "$DEST/multisite/$SITE/$m/clean/"
        cp "$MULTI/$SITE/$m/clean_stdout.txt" "$DEST/multisite/$SITE/$m/"
    done
done < "$MULTI/sites.tsv"
rsync -a --exclude "*/" "$MULTI/" "$DEST/multisite/"   # MULTISITE.md/.html, csvs, report_stdout
rsync -a "$MULTI/charts" "$DEST/multisite/"
rsync -a "$OUT/reclean_10-16-26" "$DEST/"
echo "reclean OK"
