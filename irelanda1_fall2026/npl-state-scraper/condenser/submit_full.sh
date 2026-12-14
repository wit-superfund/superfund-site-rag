#!/bin/bash
# Step 2 (after the smoke tests pass): the full multi-site run and the full OCR comparison, then the summary.
set -euo pipefail
S=/work/pi_larsonj_wit_edu/superfund/project/superfund/npl-state-scraper/condenser/slurm
OUT="/scratch3/workspace/ergezerm_wit_edu-superfund/condensing v2 10-6-26"
cd "$OUT"
J12=$(sbatch --parsable "$S/12_multisite_work.slurm")
J13=$(sbatch --parsable --dependency=afterok:$J12 --export=ALL,WORK_JOB=$J12 "$S/13_multisite_merge.slurm")
J21=$(sbatch --parsable "$S/21_ocr_prepare.slurm")
J22=$(sbatch --parsable --dependency=afterok:$J21 "$S/22_ocr_tesseract.slurm")
J23=$(sbatch --parsable --dependency=afterok:$J21 "$S/23_ocr_gpu.slurm")
J24=$(sbatch --parsable --dependency=afterok:$J22:$J23 "$S/24_ocr_report.slurm")
J30=$(sbatch --parsable --dependency=afterok:$J13:$J24 "$S/30_final_report.slurm")
echo "multisite_work=$J12 merge=$J13 ocr_prepare=$J21 tesseract=$J22 gpu=$J23 ocr_report=$J24 final=$J30"
