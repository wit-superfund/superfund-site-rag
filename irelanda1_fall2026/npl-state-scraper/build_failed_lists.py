"""
Collects what failed in the NPL, cumulis and CERCLIS scrapes into <workspace>/master csv's:

- failed_sites.csv: sites whose scrape didn't complete (npl_state/failed_sites.csv,
  cumulis/all_status/failed_sites.csv, and cerclis_2013/progress.csv rows with failures)
- failed_downloads.csv: documents that wouldn't download (each scrape's
  pdfs/failed/failed_downloads.csv)

Both get a scrape column (npl, cumulis or cerclis).
"""

import argparse
from pathlib import Path

import pandas as pd

from npl_state_scrape import NPL_DIR, url_ids
from utilities.config import CUMULIS_DIR

WORKSPACE = CUMULIS_DIR.parent
SCRAPE_DIRS = {
    "npl": NPL_DIR,
    "cumulis": CUMULIS_DIR / "all_status",
    "cerclis": WORKSPACE / "cerclis_2013",
}


def read_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str).fillna("") if path.exists() else pd.DataFrame()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Collect the failed sites and downloads.")
    parser.add_argument("--output-dir", type=Path, default=WORKSPACE / "master csv's")
    args = parser.parse_args()

    sites = []
    for scrape, scrape_dir in SCRAPE_DIRS.items():
        failed = read_csv(scrape_dir / "failed_sites.csv")
        if scrape == "cerclis":
            progress = read_csv(scrape_dir / "progress.csv")
            if not progress.empty:
                failed = progress[progress["failures"] != ""].rename(columns={"failures": "error"})
        if not failed.empty:
            sites.append(failed[["Site Name", "EPA ID", "error"]].assign(scrape=scrape))
    sites = pd.concat(sites, ignore_index=True) if sites else pd.DataFrame(
        columns=["Site Name", "EPA ID", "error", "scrape"]
    )
    sites.to_csv(args.output_dir / "failed_sites.csv", index=False)

    downloads = []
    for scrape, scrape_dir in SCRAPE_DIRS.items():
        failed = read_csv(scrape_dir / "pdfs" / "failed" / "failed_downloads.csv")
        if not failed.empty:
            downloads.append(failed.assign(scrape=scrape, id=url_ids(failed["URL"])))
    downloads = pd.concat(downloads, ignore_index=True)
    downloads.to_csv(args.output_dir / "failed_downloads.csv", index=False)

    print(f"failed_sites.csv: {len(sites)} rows", flush=True)
    print(sites["scrape"].value_counts().to_string(), flush=True)
    print(
        f"failed_downloads.csv: {len(downloads)} rows, {downloads['id'].nunique()} documents",
        flush=True,
    )
    print(downloads["scrape"].value_counts().to_string(), flush=True)
