"""
Combine the v2 reports into one SUMMARY.md / SUMMARY.html at the output root:
multisite/MULTISITE.md (time estimates, selective tables, scanned share, cleaning) and ocr/OCR_RESULTS.md.
"""
import argparse
import os
import re

from build_report import write_html


def section(path, subdir):
    """A report's body with its title dropped, headings pushed down one level and image paths re-rooted."""
    if not os.path.exists(path):
        return f"*Not available yet: `{subdir}/{os.path.basename(path)}` has not been written.*\n"
    with open(path) as f:
        text = f.read()
    text = re.sub(r"\A# .*\n", "", text)
    text = re.sub(r"^(#+) ", r"#\1 ", text, flags=re.M)
    return re.sub(r"\]\((charts|samples)/", rf"]({subdir}/\1/", text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    md = "\n".join([
        "# Condensing v2, 10-6-26",
        "",
        "Follow-up to the 10-5-26 condensing comparison, covering its four open items:",
        "",
        "1. **OCR on scanned pages:** Tesseract (OCRmyPDF), Docling's OCR and a GPU OCR model (docTR) on the 7 mostly-scanned documents.",
        "2. **Selective table detection:** table detection only on pages that can contain a table.",
        "3. **Other sites:** the same comparison on sites from different states and listing eras, to check the corpus time estimates.",
        "4. **Duplicates and boilerplate:** duplicate documents removed and running headers/footers stripped.",
        "",
        "Per-site reports are in `multisite/<EPA ID>/SUMMARY.html`; cleaned text is in `multisite/<EPA ID>/<condenser>/clean/text/`.",
        "",
        "## Multi-site results (items 2, 3, 4)",
        "",
        section(os.path.join(args.out, "multisite", "MULTISITE.md"), "multisite"),
        "## OCR results (item 1)",
        "",
        section(os.path.join(args.out, "ocr", "OCR_RESULTS.md"), "ocr"),
    ])
    with open(os.path.join(args.out, "SUMMARY.md"), "w") as f:
        f.write(md)
    write_html(args.out, md, "SUMMARY.html", "Condensing v2 10-6-26")
    print(md)


if __name__ == "__main__":
    main()
