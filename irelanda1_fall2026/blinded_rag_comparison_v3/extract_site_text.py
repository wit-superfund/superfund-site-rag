#!/usr/bin/env python3
"""Extract per-page text (1-based pages, empty pages kept) for the review sites, one JSONL per PDF."""
import json
import pathlib
import sys

from pypdf import PdfReader

root, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
for site in sys.argv[3:]:
    (out / site).mkdir(parents=True, exist_ok=True)
    for pdf in sorted((root / site).glob("*.pdf")):
        try:
            reader = PdfReader(str(pdf))
            pages = [(i + 1, (p.extract_text() or "").strip()) for i, p in enumerate(reader.pages)]
            status = "ok"
        except Exception as exc:  # report and continue; pipeline used PyMuPDF fallback here
            pages, status = [], f"failed: {exc!r}"
        with open(out / site / f"{pdf.stem}.jsonl", "w", encoding="utf-8") as f:
            for n, text in pages:
                f.write(json.dumps({"file": pdf.name, "page": n, "text": text}) + "\n")
        print(f"{site}\t{pdf.name}\t{len(pages)} pages\t{status}", flush=True)
