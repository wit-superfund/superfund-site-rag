"""Copy the run_extra.slurm answers for Q5-Q9 into rag_aj_extra_questions_10-22-26.csv (pdf_/condensed_ answer and
sources columns), leaving the grade, better and notes columns for hand grading. Safe to re-run."""
import csv
import os

D = os.path.dirname(os.path.abspath(__file__))
KEY = os.path.join(D, "rag_aj_extra_questions_10-22-26.csv")
RES = os.path.join(D, "results_extra_10-22-26")

with open(KEY, newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
    fields = list(rows[0])
answers = {}
for name in os.listdir(RES):
    if name.startswith("answers_") and name.endswith(".csv"):
        with open(os.path.join(RES, name), newline="", encoding="utf-8") as f:
            for a in csv.DictReader(f):
                answers[(a["site_key"], a["question_id"], a["source"])] = a
filled = 0
for r in rows:
    for src in ("pdf", "condensed"):
        a = answers.get((r["site_key"], r["question_id"], src))
        if a:
            r[f"{src}_answer"], r[f"{src}_sources"] = a["answer"], a["retrieved_sources"]
            filled += 1
with open(KEY, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)
print(f"filled {filled} of {2 * len(rows)} answer cells in {KEY}")
