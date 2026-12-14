"""
Version of superfund-scraper/cumulis_scrape.py that scrapes every site in the site list, not only
Final NPL sites (that folder isn't writable from here, so the changes live in this copy):

- Keeps every NPL Status in csvs/cqry582026184741.xls (Final, Deleted, Proposed, Not NPL,
  Removed, Pre-proposal), or only the ones given with --statuses. The original kept only the
  1,343 Final NPL sites and skipped the other 561
- Lists each site's SEMSPUB AR/SC collections by EPA ID (semspub_collections.py). This finds
  documents for sites whose profile is a custom web area (e.g. Silver Bow Creek/Butte ->
  epa.gov/butte), which have no Site Documents & Data page for the crawl to follow
- Crawls the site profiles with the fixed scrape_site() from site_scrape.py
- Merges the links into pdf_key/cumulis_all_master.csv, leaving out documents already in the
  cumulis master, so the new documents can be downloaded with
  `npl_pdf_download.py --output-dir <output-dir> --master-name cumulis_all_master.csv`

Outputs (in --output-dir, default <cumulis dir>/all_status):
- sites.csv: the sites scraped, with their NPL Status
- pdfs/all_links.csv, pdfs/collection_documents.csv, failed_sites.csv: as in npl_state_scrape.py

After a run is cut off (time limit, node failure), --resume <earlier logs> scrapes only the
sites those logs don't show as finished; update_master() drops the duplicate links.
"""

import argparse
import re
import sys
from pathlib import Path

import pandas as pd

from npl_state_scrape import SCRAPER_DIR, scrape_sites, update_master
from semspub_collections import format_region
from utilities.config import CUMULIS_DIR

XLS_PATH = SCRAPER_DIR / "csvs" / "cqry582026184741.xls"
MASTER_NAME = "cumulis_all_master.csv"


def finished_sites(sites: pd.DataFrame, logs: list[Path]) -> set[str]:
    """
    ### finished_sites():
    Reads the logs of earlier runs and returns the EPA IDs of the sites they scraped completely:
    every SEMSPUB collection listed and, if the site has a profile, the profile crawl saved with
    no failed hub pages. Sites that failed, were cut off or have a site name shared with another
    site are left out so they get scraped again.
    """
    profiles_done, collections_ok, collections_bad, failed_hub_ids = set(), set(), set(), set()
    for log in logs:
        for line in log.read_text(errors="replace").splitlines():
            if m := re.match(
                r"Successfully appended \d+ links for (.+)$|No documents found for (.+)\. Skipping save",
                line,
            ):
                profiles_done.add(m[1] or m[2])
            elif m := re.match(
                r"Successfully appended \d+ SEMSPUB collection documents for (.+?)"
                r"( \(\d+ failed: .*\))?$",
                line,
            ):
                (collections_bad if m[2] else collections_ok).add(m[1])
            elif m := re.match(r"SEMSPUB collections failed for (.+?): ", line):
                collections_bad.add(m[1])
            elif m := re.match(r"Skipping hub page \S*[?&]id=(\d+)", line):
                failed_hub_ids.add(m[1])

    unique_names = ~sites["Site Name"].duplicated(keep=False)
    profile_ids = sites["Site Progress Profile"].str.extract(r"[?&]id=(\d+)", expand=False)
    done = (
        unique_names
        & sites["Site Name"].isin(collections_ok - collections_bad)
        & ((sites["Site Progress Profile"] == "") | sites["Site Name"].isin(profiles_done))
        & ~profile_ids.isin(failed_hub_ids)
    )
    return set(sites.loc[done, "EPA ID"])


def read_site_list(xls_path: Path) -> pd.DataFrame:
    """
    ### read_site_list():
    Reads the EPA site list and renames its columns to the ones scrape_sites() uses.
    """
    # df[2] is the index where the site information is stored
    df = pd.read_html(xls_path)[2]
    sites = df[
        ["Site Name", "EPA ID", "State", "Region", "NPL Status", "Superfund Site Profile Page URL"]
    ].copy()
    sites = sites.dropna(subset=["EPA ID"]).fillna("")
    sites["Region"] = sites["Region"].map(format_region)
    url = sites.pop("Superfund Site Profile Page URL").astype(str).str.strip()
    sites["Site Progress Profile"] = url.where(url == "", "https://" + url.str.removeprefix("https://"))
    return sites


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Scrape documents for every site in the EPA site list (all NPL statuses)."
    )
    parser.add_argument(
        "--statuses",
        nargs="+",
        help='Only scrape these NPL statuses, e.g. "Deleted NPL" "Proposed NPL" (default: all)',
    )
    parser.add_argument("--states", nargs="+", help="Only scrape these state codes (e.g. CT MA)")
    parser.add_argument("--limit", type=int, help="Only scrape the first N sites (for testing)")
    parser.add_argument(
        "--no-profiles",
        action="store_true",
        help="Skip crawling the site profiles (cumulis pages, needs a browser)",
    )
    parser.add_argument(
        "--no-collections",
        action="store_true",
        help="Skip listing each site's SEMSPUB AR/SC collections",
    )
    parser.add_argument(
        "--retry-failed",
        action="store_true",
        help="Only scrape the sites in <output-dir>/failed_sites.csv from the last run",
    )
    parser.add_argument(
        "--resume",
        nargs="+",
        type=Path,
        metavar="LOG",
        help="Skip the sites these earlier run logs show as fully scraped (their links are "
        "already in pdfs/all_links.csv)",
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--xls", type=Path, default=XLS_PATH)
    parser.add_argument("--output-dir", type=Path, default=CUMULIS_DIR / "all_status")
    args = parser.parse_args()

    output_dir = args.output_dir
    links_dir = output_dir / "pdfs"
    links_dir.mkdir(parents=True, exist_ok=True)
    failed_path = output_dir / "failed_sites.csv"

    sites = read_site_list(args.xls)
    print("NPL Status of the sites in the list:", flush=True)
    print(sites["NPL Status"].value_counts().to_string(), flush=True)

    if args.retry_failed:
        if not failed_path.exists():
            sys.exit(f"No {failed_path} to retry")
        sites = sites[sites["EPA ID"].isin(pd.read_csv(failed_path, dtype=str)["EPA ID"])]
        print(f"Retrying {len(sites)} failed sites from {failed_path}", flush=True)
    if args.statuses:
        sites = sites[sites["NPL Status"].isin(args.statuses)]
    if args.states:
        sites = sites[sites["State"].isin([s.upper() for s in args.states])]
    if args.limit:
        sites = sites[: args.limit]
    if args.resume:
        done = finished_sites(sites, args.resume)
        sites = sites[~sites["EPA ID"].isin(done)]
        print(f"Resuming: skipping {len(done)} sites already scraped", flush=True)

    if not (args.statuses or args.states or args.limit or args.retry_failed or args.resume):
        sites.to_csv(output_dir / "sites.csv", index=False)
    print(f"Scraping {len(sites)} sites", flush=True)

    # The site list only has profile links, so there are no state table links to save
    no_links = pd.DataFrame(columns=["Site Name", "EPA ID", "Site URL", "State", "title", "url"])
    scrape_sites(
        sites,
        no_links,
        links_dir,
        failed_path,
        args.workers,
        profiles=not args.no_profiles,
        collections=not args.no_collections,
        retry_failed=args.retry_failed,
    )

    update_master(
        links_dir / "all_links.csv", output_dir / "pdf_key" / MASTER_NAME, label="cumulis-all"
    )
