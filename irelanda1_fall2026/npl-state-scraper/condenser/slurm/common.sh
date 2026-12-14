# Shared settings for the condenser v2 jobs (sourced by each .slurm file)
CODE=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser
WS=/scratch3/workspace/ergezerm_wit_edu-superfund
OUT="${CV_OUT:-$WS/condensing v2 10-6-26}"  # CV_OUT: another run's output folder (e.g. the mining run)
MULTI="$OUT/multisite"
OCR="$OUT/ocr"
BASE_PDF_DIR="$WS/cumulis/pdfs/IL/ILD981000417"
MASTER_CSV="${CV_MASTER_CSV:-$WS/cumulis/pdf_key/cumulis_pdfs_master.csv}"
NPL_CSV="$WS/npl_state/npl_sites.csv"
VENV="$WS/condensing v2 10-6-26/.venv"
PY="$VENV/bin/python"
OCR_ENV="$OUT/envs/ocr"
OCR_PY="$OCR_ENV/bin/python"
# baseline site: the 7 mostly-scanned documents, and the duplicate pairs found by hand
# (05216809 and 05965230 are two different rescission letters, not copies, so they are not listed)
SCANNED_DOCS=05980250,05979074,052002918,05326189,052002798,052002861,05303050
KNOWN_DUPS=05176762:05216805,05207132:05924593
CHUNK_PAGES=100
# keep model downloads and package caches on scratch, not $HOME
export HF_HOME="$OUT/envs/cache/hf" DOCTR_CACHE_DIR="$OUT/envs/cache/doctr" EASYOCR_MODULE_PATH="$OUT/envs/cache/easyocr"
export TORCH_HOME="$OUT/envs/cache/torch" PIP_CACHE_DIR="$OUT/envs/cache/pip" CONDA_PKGS_DIRS="$OUT/envs/cache/conda_pkgs"
export OMP_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
export MKL_NUM_THREADS="${SLURM_CPUS_PER_TASK:-1}"
echo "host=$(hostname) date=$(date) job=${SLURM_JOB_ID:-} task=${SLURM_ARRAY_TASK_ID:-}"
module load python/3.12.3
module list 2>&1

site_name() {  # site_name <sites.csv> <EPA ID>
    "$PY" -c "import csv,sys; print(next(r['name'] for r in csv.DictReader(open(sys.argv[1])) if r['site'] == sys.argv[2]))" "$1" "$2"
}

versions() {
    "$PY" -c "import json,pymupdf,pypdf; print(json.dumps({'pymupdf': pymupdf.__version__, 'pypdf': pypdf.__version__}))"
}

# merge one site's parts, then its report and the cleaned datasets
finish_site() {  # finish_site <root> <site> <pdf_dir> <sites.csv> [extra parallel_condense args...]
    local root="$1" site="$2" pdf_dir="$3" csv="$4"; shift 4
    local expect=""
    [ "$site" = "ILD981000417" ] && expect="$KNOWN_DUPS"
    "$PY" "$CODE/parallel_condense.py" merge --pdf_dir "$pdf_dir" --out_root "$root/$site" --chunk_pages "$CHUNK_PAGES" "$@"
    "$PY" "$CODE/build_report.py" --out_root "$root/$site" --pdf_dir "$pdf_dir" --site "$site" \
        --site_name "$(site_name "$csv" "$site")" --master_csv "$MASTER_CSV" --versions "$(versions)" \
        --title "${CV_TITLE:-Condensing v2 10-6-26}, $site" --slurm_info "${SLURM_INFO:-}" > "$root/$site/report_stdout.txt"
    for m in pymupdf pymupdf_smart pymupdf_tables pypdf; do
        "$PY" "$CODE/clean_dataset.py" --site_out "$root/$site" --model "$m" --site "$site" \
            --master_csv "$MASTER_CSV" --expect_pairs "$expect" > "$root/$site/$m/clean_stdout.txt"
    done
    echo "finished $site"
}
