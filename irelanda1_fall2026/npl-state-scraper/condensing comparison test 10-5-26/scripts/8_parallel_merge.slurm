#!/bin/bash
#SBATCH --job-name=condense_par_merge
#SBATCH --partition=cpu
#SBATCH --cpus-per-task=8
#SBATCH --mem=16G
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x-%j.out
#SBATCH --error=logs/%x-%j.err
set -euo pipefail
source scripts/common.sh
NEW="${NEW_ROOT:-$OUT/parallel_v2}"
T0=$(date +%s)
"$PY" scripts/parallel_condense.py merge --pdf_dir "$PDF_DIR" --out_root "$NEW" --chunk_pages 100
VERS=$("$PY" -c "import json,pymupdf,pypdf;print(json.dumps({'pymupdf':pymupdf.__version__,'pypdf':pypdf.__version__}))")
"$PY" scripts/build_report.py --out_root "$NEW" --pdf_dir "$PDF_DIR" --versions "$VERS" \
    --slurm_info "**Compute:** parallel pipeline, SLURM array of 8 tasks x 4 CPUs (job ${WORK_JOB:-?}) + merge job ${SLURM_JOB_ID}" > "$NEW/report_stdout.txt"
T1=$(date +%s)
# wall-clock: work array (first start -> last end) vs the baseline array 65278461
"$PY" - "$WORK_JOB" "$((T1 - T0))" > "$NEW/timing.md" <<'PY'
import subprocess, sys
from datetime import datetime
def span(job):
    out = subprocess.run(["sacct", "-j", job, "-X", "-n", "-P", "--format=Start,End"], capture_output=True, text=True).stdout
    rows = [l.split("|") for l in out.split() if "|" in l]
    t = lambda s: datetime.fromisoformat(s)
    return (max(t(e) for _, e in rows) - min(t(s) for s, _ in rows)).total_seconds()
def fmt(s): return f"{int(s // 60)} min {int(s % 60)} s"
base, work, merge = span("65278461"), span(sys.argv[1]), float(sys.argv[2])
print("## Wall-clock time (same 32 cores)\n")
print("| | Baseline | Parallel v2 |\n|---|---:|---:|")
print(f"| Condensing (SLURM array) | {fmt(base)} | {fmt(work)} |")
print(f"| Merge + report | ~10 s (report only) | {fmt(merge)} |")
print(f"| **Total** | **{fmt(base + 10)}** | **{fmt(work + merge)}** |")
print(f"\n**Speedup: {(base + 10) / (work + merge):.1f}x** with the same 8 tasks x 4 CPUs.")
PY
cat "$NEW/timing.md"
"$PY" scripts/verify_parallel.py --baseline "$OUT" --new "$NEW" --timing "$NEW/timing.md"
