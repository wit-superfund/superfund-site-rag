"""
Collects the master keys into one folder (default <workspace>/master csv's):

- npl_pdfs_master.csv: copy of npl_state/pdf_key/npl_pdfs_master.csv
- cumulis_full_master.csv: the original cumulis master (cumulis/pdf_key/cumulis_pdfs_master.csv)
  merged with the all-status scrape (cumulis/all_status/pdf_key/cumulis_all_master.csv)
- combined_master.csv: cumulis_full_master.csv + npl_pdfs_master.csv, with a source column
  (cumulis, npl or both). With --include-cerclis, also the CERCLIS final list
  (<output-dir>/cerclis_master.csv from cerclis_scrape_all.py): documents found only there get
  source = cerclis, in_cerclis marks every document CERCLIS lists, and cerclis_site_match says
  whether SEMSPUB files it under that CERCLIS site (no = a shared regional collection's document)
  With --include-semspub-catalog, also the documents semspub_catalog_scrape.py found that no other
  master had (<workspace>/semspub_catalog/pdf_key/semspub_new_master.csv, source =
  semspub_catalog); in_semspub_catalog marks every document SEMSPUB's region collection lists
  (or a specialty site's web area) hold, and semspub_catalog_master.csv is copied here

Each output keeps one row per document id; a downloaded row is kept over one that isn't.
"""

import argparse
import shutil
from pathlib import Path

import pandas as pd

from npl_state_scrape import NPL_DIR, PDF_KEY_PATH, dedupe_by_id
from utilities.config import CUMULIS_DIR

ALL_STATUS_MASTER = CUMULIS_DIR / "all_status" / "pdf_key" / "cumulis_all_master.csv"
NPL_MASTER = NPL_DIR / "pdf_key" / "npl_pdfs_master.csv"
SEMSPUB_DIR = CUMULIS_DIR.parent / "semspub_catalog"
SEMSPUB_NEW = SEMSPUB_DIR / "pdf_key" / "semspub_new_master.csv"
SEMSPUB_ALL = SEMSPUB_DIR / "semspub_catalog_master.csv"
COLUMNS = ["url", "Site Name", "EPA ID", "Site URL", "State", "title", "Downloaded", "path", "id"]


def read_master(path: Path) -> pd.DataFrame:
    master = pd.read_csv(path, dtype=str).fillna("")
    return dedupe_by_id(master)[COLUMNS]


def summary(name: str, master: pd.DataFrame):
    downloaded = (master["Downloaded"] == "1").sum()
    print(
        f"{name:28} {len(master):>8} rows  {downloaded:>8} downloaded  "
        f"{master['EPA ID'].nunique():>5} sites",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect the NPL and cumulis master keys.")
    parser.add_argument("--output-dir", type=Path, default=CUMULIS_DIR.parent / "master csv's")
    parser.add_argument("--include-cerclis", action="store_true",
                        help="add <output-dir>/cerclis_master.csv to combined_master.csv")
    parser.add_argument("--include-semspub-catalog", action="store_true",
                        help="add the semspub_catalog_scrape.py documents to combined_master.csv")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    shutil.copy2(NPL_MASTER, args.output_dir / "npl_pdfs_master.csv")
    npl = read_master(NPL_MASTER)
    summary("npl_pdfs_master.csv", npl)

    cumulis = dedupe_by_id(
        pd.concat([read_master(PDF_KEY_PATH), read_master(ALL_STATUS_MASTER)], ignore_index=True)
    )[COLUMNS]
    cumulis.to_csv(args.output_dir / "cumulis_full_master.csv", index=False)
    summary("cumulis_full_master.csv", cumulis)

    parts = [cumulis, npl]
    if args.include_cerclis:
        cerclis_all = pd.read_csv(args.output_dir / "cerclis_master.csv", dtype=str).fillna("")
        cerclis = dedupe_by_id(cerclis_all)
        summary("cerclis_master.csv", cerclis[COLUMNS])
        parts.append(cerclis[COLUMNS])
    if args.include_semspub_catalog:
        semspub_new = read_master(SEMSPUB_NEW)
        summary("semspub_new_master.csv", semspub_new)
        parts.append(semspub_new)
    combined = dedupe_by_id(pd.concat(parts, ignore_index=True))[COLUMNS]
    in_cumulis = combined["id"].isin(cumulis["id"])
    in_npl = combined["id"].isin(npl["id"])
    combined["source"] = "both"
    combined.loc[in_cumulis & ~in_npl, "source"] = "cumulis"
    combined.loc[~in_cumulis & in_npl, "source"] = "npl"
    if args.include_cerclis:
        combined.loc[~in_cumulis & ~in_npl, "source"] = "cerclis"
        combined["in_cerclis"] = combined["id"].isin(cerclis["id"]).map({True: "1", False: "0"})
        combined["cerclis_site_match"] = combined["id"].map(cerclis.set_index("id")["site_match"]).fillna("")
    if args.include_semspub_catalog:
        others = set(cumulis["id"]) | set(npl["id"])
        if args.include_cerclis:
            others |= set(cerclis["id"])
        combined.loc[~combined["id"].isin(others), "source"] = "semspub_catalog"
        catalog = pd.read_csv(SEMSPUB_ALL, dtype=str, usecols=["url"]).fillna("")
        from npl_state_scrape import url_ids
        combined["in_semspub_catalog"] = combined["id"].isin(set(url_ids(catalog["url"]))).map(
            {True: "1", False: "0"})
        shutil.copy2(SEMSPUB_ALL, args.output_dir / "semspub_catalog_master.csv")
    combined.to_csv(args.output_dir / "combined_master.csv", index=False)
    summary("combined_master.csv", combined)
    print(combined["source"].value_counts().to_string(), flush=True)
