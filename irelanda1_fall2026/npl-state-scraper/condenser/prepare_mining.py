"""Site list and document titles for the mining-site run (five_sites/ downloads).

Writes <out>/multisite/sites.csv + sites.tsv (the layout select_sites.py produces) and
<out>/mining_titles.csv (EPA ID, path, title: the columns build_report.py and clean_dataset.py read
from the cumulis master CSV). Site metadata comes from the NPL list.
"""
import argparse
import csv
import os

# five_sites folder -> EPA ID; the first site is the one the RAG questions target
SITES = [
    ("ANACONDA_CO_SMELTER", "MTD093291656"),
    ("SILVER_BOW_CREEK_BUTTE_AREA", "MTD980502777"),
    ("MILLTOWN_RESERVOIR_SEDIMENTS", "MTD980717565"),
    ("BUNKER_HILL_MINING_METALLURGICAL_COMPLEX", "IDD048340921"),
    ("CALIFORNIA_GULCH", "COD980717938"),
    ("SUMMITVILLE_MINE", "COD983778432"),
    ("TAR_CREEK_OTTAWA_COUNTY", "OKD980629844"),
]
REGION = {"MT": 8, "CO": 8, "ID": 10, "OK": 6}


def era(listed):
    y = int(listed[-4:])
    return "1983-1986" if y <= 1986 else "1987-1994" if y <= 1994 else "1995-2004" if y <= 2004 else "2005+"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--five_sites", required=True)
    ap.add_argument("--npl_csv", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    npl = {}
    with open(args.npl_csv, newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            if len(row) > 6:
                npl[row[4]] = row
    multi = os.path.join(args.out, "multisite")
    os.makedirs(multi, exist_ok=True)

    sites, titles = [], []
    for folder, epa in SITES:
        pdf_dir = os.path.join(args.five_sites, folder)
        r = npl[epa]
        state, listed = r[2], r[6]
        pdfs = [p for p in os.listdir(pdf_dir) if p.lower().endswith(".pdf")]
        mb = sum(os.path.getsize(os.path.join(pdf_dir, p)) for p in pdfs) / 1e6
        sites.append({"site": epa, "state": state, "region": REGION[state], "era": era(listed),
                      "listing_date": listed, "name": r[0].upper(), "pdfs": len(pdfs), "mb": round(mb, 1),
                      "pdf_dir": pdf_dir, "role": "baseline" if not sites else "test"})
        # documents.csv: file name is <region><doc_id>.pdf
        have = {os.path.splitext(p)[0] for p in pdfs}
        n = 0
        with open(os.path.join(pdf_dir, "documents.csv"), newline="", encoding="utf-8", errors="replace") as f:
            for d in csv.DictReader(f):
                key = f"{d['region']}{d['doc_id']}"
                if key in have:
                    titles.append({"EPA ID": epa, "path": os.path.join(pdf_dir, key + ".pdf"), "title": d["title"]})
                    n += 1
        print(f"{epa} {folder}: {len(pdfs)} PDFs, {mb:,.0f} MB, {n} titles")

    with open(os.path.join(multi, "sites.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sites[0]))
        w.writeheader()
        w.writerows(sites)
    with open(os.path.join(multi, "sites.tsv"), "w") as f:
        for s in sites:
            f.write(f"{s['site']}\t{s['state']}\t{s['pdf_dir']}\n")
    with open(os.path.join(args.out, "mining_titles.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["EPA ID", "path", "title"])
        w.writeheader()
        w.writerows(titles)


if __name__ == "__main__":
    main()
