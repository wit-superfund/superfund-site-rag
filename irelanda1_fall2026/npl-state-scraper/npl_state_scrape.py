"""
Scrapes the EPA NPL "by State" pages (final, deleted and proposed sites) and every document
SEMSPUB holds for each site.

https://www.epa.gov/superfund/national-priorities-list-npl-sites-state
https://www.epa.gov/superfund/deleted-national-priorities-list-npl-sites-state
https://www.epa.gov/superfund/proposed-national-priorities-list-npl-sites-state

The state tables on those pages are rendered client-side from XML files (nplfin.xml,
npldel.xml, nplprop.xml), so this script reads the XML directly instead of rendering the page.
For each site it collects:

- The sublinks in the "Additional Information" column, following each page's XSL: Site Listing
  Narrative, Federal Register Notice (listing, deletion or proposal), Notice of Intent to Delete,
  Notice of Data Availability, plus the proposed/final rule notices the site also has
- Every document in the site's SEMSPUB Administrative Record and Site Collections, listed by
  EPA ID (semspub_collections.py). This also covers sites whose profile is a custom web area
- The Site Progress Profile (cumulis page, crawled with `scrape_site()` from site_scrape.py)

Outputs follow the same layout as the cumulis scraper (in --output-dir):
- npl_sites.csv: one row per site and list, with every column from the state tables
- pdfs/all_links.csv: every link scraped, appended each run (same columns as cumulis_scrape.py)
- pdfs/collection_documents.csv: date, author, pages, size and collection of each listed document
- pdf_key/npl_pdfs_master.csv: deduplicated links in the cumulis master format
  (url, Site Name, EPA ID, Site URL, State, title, Downloaded, path, id), used by npl_pdf_download.py
- failed_sites.csv: sites whose collections or progress profile could not be scraped
"""

import argparse
import re
import sys
import threading
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
import requests
from playwright.sync_api import sync_playwright

# Reuse the cumulis scraper for the Site Progress Profile pages
SCRAPER_DIR = Path(__file__).resolve().parent.parent / "superfund-scraper"
sys.path.insert(0, str(SCRAPER_DIR))
from cumulis_scrape import csv_lock  # noqa: E402
from site_scrape import scrape_site  # noqa: E402
from utilities.config import CUMULIS_DIR, PDF_KEY_PATH  # noqa: E402

from semspub_collections import (  # noqa: E402
    METADATA_COLUMNS,
    list_collections,
    new_session,
    src_url,
)

NPL_DIR = CUMULIS_DIR.parent / "npl_state"
MASTER_NAME = "npl_pdfs_master.csv"
MASTER_COLUMNS = [
    "url", "Site Name", "EPA ID", "Site URL", "State", "title", "Downloaded", "path", "id",
]
LINK_COLUMNS = ["Site Name", "EPA ID", "Site URL", "State", "title", "url"]

# list name: (NPL Status, page, site XML)
NPL_LISTS = {
    "final": (
        "Final NPL",
        "https://www.epa.gov/superfund/national-priorities-list-npl-sites-state",
        "nplfin.xml",
    ),
    "deleted": (
        "Deleted NPL",
        "https://www.epa.gov/superfund/deleted-national-priorities-list-npl-sites-state",
        "npldel.xml",
    ),
    "proposed": (
        "Proposed NPL",
        "https://www.epa.gov/superfund/proposed-national-priorities-list-npl-sites-state",
        "nplprop.xml",
    ),
}
# Fallback if the XML paths can't be found in the page source
DEFAULT_XML_DIR = "https://www.epa.gov/system/files/other-files/2023-08/"
STATES_XML = "nplstates.xml"

SEMS_URL = "https://semspub.epa.gov/src/document/"
FR_URL = "https://www.govinfo.gov/content/pkg/FR-"
FR_PKG_URL = "https://www.govinfo.gov/content/pkg/"
CUMULIS_URL = "https://cumulis.epa.gov/supercpad/cursites/csitinfo.cfm?id="

# Every link column the state tables can have, in the order they're saved
LINK_TYPES = [
    "Site Listing Narrative",
    "Federal Register Notice",
    "Proposed Rule Notice",
    "Final Rule Notice",
    "Notice of Intent to Delete",
    "Notice of Data Availability",
]

HEADERS = {"User-Agent": "Mozilla/5.0"}

counter_lock = threading.Lock()
sites_completed = 0


def find_xml_url(session: requests.Session, page_url: str, xml_name: str) -> str:
    """
    ### find_xml_url():
    Reads an NPL by State page and returns the URL of the XML file it loads.
    """
    html = session.get(page_url, timeout=60).text
    found = re.search(rf"Ajax\.object\('([^']*{re.escape(xml_name)})'", html)
    return urljoin(page_url, found.group(1)) if found else DEFAULT_XML_DIR + xml_name


def format_date(date: str) -> str:
    """20180912 -> 09/12/2018"""
    return f"{date[4:6]}/{date[6:8]}/{date[:4]}" if date else ""


def fr_url(date: str, file: str) -> str:
    """Federal Register PDF on govinfo, built from the notice date and file name"""
    return f"{FR_URL}{date[:4]}-{date[4:6]}-{date[6:8]}/pdf/{file}"


def parse_sites(xml: bytes, state_names: dict, status: str) -> pd.DataFrame:
    """
    ### parse_sites():
    Builds one row per site, following the same rules as each page's XSL
    (nplfinstatesxsl.xml, npldelstatesxsl.xml, nplpropstatesxsl.xml).
    """
    rows = []
    for s in ET.fromstring(xml).iter("S"):
        sems_id = s.get("R", "")
        region = sems_id[:2]
        proposed_date = s.get("P", "")
        final_date = s.get("F", "")
        notice_date = s.get("I", "")
        deleted_date = s.get("D", "")

        # Site Listing Narrative
        narrative = s.get("LNP", "")
        if narrative and not narrative.startswith(SEMS_URL):
            narrative = f"{SEMS_URL}{region}/{narrative}"

        # Proposed rule (the only notice on the proposed page; also kept for final/deleted sites)
        if s.get("FRP"):
            proposed_rule = s.get("FRP")
        elif proposed_date[:4] > "1994" and s.get("PF"):
            proposed_rule = fr_url(proposed_date, s.get("PF"))
        else:
            proposed_rule = ""

        # Final rule (listing). On the deleted page R2 is the deletion notice, not the listing
        if s.get("FRF"):
            final_rule = s.get("FRF")
        elif status != "Deleted NPL" and s.get("R2"):
            final_rule = f"{SEMS_URL}{region}/{s.get('R2')}"
        elif final_date[:4] > "1994" and s.get("FF"):
            final_rule = fr_url(final_date, s.get("FF"))
        else:
            final_rule = ""

        notice_of_intent = ""
        if status == "Deleted NPL":
            # Deletion notice
            if s.get("R2"):
                fed_reg = f"{SEMS_URL}{region}/{s.get('R2')}"
            elif s.get("FRD"):
                fed_reg = s.get("FRD")
            elif deleted_date[:4] > "1994" and s.get("DF"):
                fed_reg = FR_PKG_URL + s.get("DF")
            else:
                fed_reg = ""

            if notice_date[:4] <= "1994":
                notice_of_intent = s.get("NOID", "")
            elif s.get("IF"):
                notice_of_intent = FR_PKG_URL + s.get("IF")
        elif status == "Proposed NPL":
            fed_reg, proposed_rule = proposed_rule, ""
        else:
            fed_reg, final_rule = final_rule, ""

        rows.append(
            {
                "Site Name": (s.findtext("D1") or "").strip(),
                "City": s.get("L", ""),
                "State": s.get("A", ""),
                "State Name": state_names.get(s.get("A"), ""),
                "EPA ID": s.get("E", ""),
                "SEMS ID": sems_id,
                "Region": region,
                "NPL Status": status,
                "Proposed Date": format_date(proposed_date),
                "Listing Date": format_date(final_date),
                "Deletion Date": format_date(deleted_date),
                "Partial Deletion": "Yes" if s.get("M") == "Y" else "No",
                "Site Score": s.get("O", ""),
                "Federal Facility": "Yes" if s.get("H") is not None else "No",
                "Latitude": s.get("J", ""),
                "Longitude": s.get("K", ""),
                "Site Listing Narrative": narrative,
                "Site Progress Profile": f"{CUMULIS_URL}{sems_id}" if sems_id else "",
                "Federal Register Notice": fed_reg,
                "Proposed Rule Notice": proposed_rule,
                "Final Rule Notice": final_rule,
                "Notice of Intent to Delete": notice_of_intent,
                "Notice of Data Availability": s.get("V", ""),
            }
        )

    return pd.DataFrame(rows)


def direct_links(sites: pd.DataFrame) -> pd.DataFrame:
    """
    ### direct_links():
    Converts the document sublinks from the state tables into all_links.csv rows.
    """
    links = sites.melt(
        id_vars=["Site Name", "EPA ID", "Site Progress Profile", "State"],
        value_vars=[c for c in LINK_TYPES if c in sites.columns],
        var_name="title",
        value_name="url",
    )
    links = links[links["url"].fillna("") != ""].rename(
        columns={"Site Progress Profile": "Site URL"}
    )
    links["url"] = links["url"].map(src_url)
    return links.drop_duplicates(subset=["EPA ID", "url"])[LINK_COLUMNS]


def append_site_links(site_links: pd.DataFrame, links_path: Path, site_name: str):
    """
    ### append_site_links():
    Appends one site's state table links to all_links.csv, printed like the cumulis scraper.
    """
    if site_links.empty:
        print(f"No state table links found for {site_name}.", flush=True)
        return

    with csv_lock:
        site_links.to_csv(
            links_path,
            mode="a",
            index=False,
            header=not links_path.exists(),
            encoding="utf-8",
        )

    print(
        f"Successfully appended {len(site_links)} state table links for {site_name}",
        flush=True,
    )


def save_collection_links(row: pd.Series, output_dir: Path) -> list[str]:
    """
    ### save_collection_links():
    Lists every document in the site's SEMSPUB collections, appends them to all_links.csv and
    their metadata to collection_documents.csv. Returns the collections that failed.
    """
    with new_session() as session:
        docs, failures = list_collections(session, row["EPA ID"], row["Region"])

    if not docs.empty:
        docs = docs.assign(
            **{
                "Site Name": row["Site Name"],
                "EPA ID": row["EPA ID"],
                "Site URL": row["Site Progress Profile"],
                "State": row["State"],
            }
        )
        links_path = output_dir / "all_links.csv"
        metadata_path = output_dir / "collection_documents.csv"
        with csv_lock:
            docs[LINK_COLUMNS].to_csv(
                links_path, mode="a", index=False, header=not links_path.exists(),
                encoding="utf-8",
            )
            docs[METADATA_COLUMNS].to_csv(
                metadata_path, mode="a", index=False, header=not metadata_path.exists(),
                encoding="utf-8",
            )

    print(
        f"Successfully appended {len(docs)} SEMSPUB collection documents for {row['Site Name']}"
        + (f" ({len(failures)} failed: {' '.join(failures)})" if failures else ""),
        flush=True,
    )
    return [f"SEMSPUB collection(s) failed: {' '.join(failures)}"] if failures else []


def url_ids(urls: pd.Series) -> pd.Series:
    """Same id as the cumulis master: <region><document number>, e.g. 01/75001185 -> 0175001185"""
    parts = urls.str.split("/")
    return (parts.str[-2] + parts.str[-1]).str.replace(r"\.pdf$", "", regex=True)


def dedupe_by_id(master: pd.DataFrame) -> pd.DataFrame:
    """
    ### dedupe_by_id():
    Keeps one row per document id. The same document can be linked as .../work/05/711455.pdf
    and .../src/document/05/711455, so URLs alone don't catch duplicates.
    Rows that are already downloaded are kept over ones that aren't.
    """
    master = master.assign(id=url_ids(master["url"]))
    keep = (
        master.assign(_downloaded=master["Downloaded"].astype(str) == "1")
        .sort_values("_downloaded", ascending=False, kind="stable")
        .drop_duplicates(subset=["id"], keep="first")
        .index
    )
    return master.loc[master.index.isin(keep)]


def update_master(
    links_path: Path,
    master_path: Path,
    include_cumulis: bool = False,
    label: str = "NPL",
):
    """
    ### update_master():
    Merges all_links.csv into the master key, keeping one row per document id.

    - Documents already in the master keep their Downloaded/path status
    - Documents already in the cumulis master are skipped (they're downloaded there), unless include_cumulis
    - New documents are added with Downloaded = 0
    - Links not downloaded yet are switched from /work/ to /src/document/ (see src_url())
    """
    # Rows can be garbled when appends to all_links.csv get spliced together (seen once on
    # scratch3 after a node failure); drop them instead of failing the whole merge
    links = pd.read_csv(links_path, dtype=str, on_bad_lines="skip").fillna("")
    valid = links["EPA ID"].str.fullmatch(r"[A-Z]{2}[A-Z0-9]\d{9}|[A-Z]{2}SFN\d{7}") & links[
        "url"
    ].str.fullmatch(r"https?://\S+")
    if not valid.all():
        print(f"Dropped {(~valid).sum()} malformed rows from {links_path.name}", flush=True)
    links = links[valid].copy()
    links["url"] = links["url"].map(src_url)
    links["id"] = url_ids(links["url"])
    links = links.drop_duplicates(subset=["id"], keep="first")

    if master_path.exists():
        master = pd.read_csv(master_path, dtype=str).fillna("")
    else:
        master = pd.DataFrame(columns=MASTER_COLUMNS)
    master = dedupe_by_id(master)
    not_downloaded = master["Downloaded"].astype(str) != "1"
    master.loc[not_downloaded, "url"] = master.loc[not_downloaded, "url"].map(src_url)

    new = links[~links["id"].isin(master["id"])]
    found = len(new)

    skipped = new.iloc[0:0]
    if not include_cumulis and PDF_KEY_PATH.exists():
        cumulis_ids = url_ids(pd.read_csv(PDF_KEY_PATH, usecols=["url"], dtype=str)["url"])
        skipped = new[new["id"].isin(cumulis_ids)]
        new = new[~new["id"].isin(cumulis_ids)]
    in_cumulis = found - len(new)

    new = new.assign(Downloaded="0", path="")

    # Save which links this run added/skipped so they can be compared against the master
    changes_dir = master_path.parent / "changes"
    changes_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    added_path = changes_dir / f"added_{stamp}.csv"
    skipped_path = changes_dir / f"skipped_in_cumulis_{stamp}.csv"
    new[MASTER_COLUMNS].to_csv(added_path, index=False)
    skipped.to_csv(skipped_path, index=False)

    master = pd.concat([master, new[MASTER_COLUMNS]], ignore_index=True)

    master_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = master_path.with_name(f"{master_path.name}.tmp")
    master.to_csv(temp_path, index=False)
    temp_path.replace(master_path)

    print(f"\n--- UPDATED {master_path} ---", flush=True)
    print(f"Unique documents scraped:      {len(links)}", flush=True)
    print(f"Already in {label} master:".ljust(31) + str(len(links) - found), flush=True)
    print(f"Skipped (in cumulis master):   {in_cumulis}", flush=True)
    print(f"New links added:               {len(new)}", flush=True)
    print(f"Total links in {label} master:".ljust(31) + str(len(master)), flush=True)
    print(f"Added links saved to:          {added_path}", flush=True)
    print(f"Skipped links saved to:        {skipped_path}", flush=True)


def scrape_worker(
    row: pd.Series,
    sites_visited: int,
    output_dir: Path,
    site_links: pd.DataFrame,
    profiles: bool = True,
    collections: bool = True,
):
    """
    Saves one site's state table links, then lists its SEMSPUB collections and crawls its
    Site Progress Profile. Each thread gets its own session and browser.
    """
    global sites_completed

    append_site_links(site_links, output_dir / "all_links.csv", row["Site Name"])

    errors = []
    if collections:
        try:
            errors += save_collection_links(row, output_dir)
        except Exception as e:
            print(f"SEMSPUB collections failed for {row['Site Name']}: {e}", flush=True)
            errors.append(f"SEMSPUB collections: {e}")

    if profiles and row["Site Progress Profile"]:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            page = browser.new_page()
            try:
                # scrape_site() adds the "https://" prefix itself
                profile = row["Site Progress Profile"].removeprefix("https://")
                failed_hubs = scrape_site(
                    page,
                    profile,
                    row["Site Name"],
                    row["EPA ID"],
                    row["State"],
                    profile,
                    output_dir,
                    sites_visited,
                    csv_lock,
                )
                if failed_hubs:
                    # The other hub pages were saved; record the site so it can be retried
                    errors.append(
                        f"{len(failed_hubs)} hub page(s) failed: {' '.join(failed_hubs)}"
                    )
            except Exception as e:
                print(f"Skipping profile of {row['Site Name']}: {e}", flush=True)
                errors.append(str(e))
            finally:
                browser.close()

    with counter_lock:
        sites_completed += 1
        print(f"Sites completed: {sites_completed}", flush=True)

    if errors:
        return {
            "Site Name": row["Site Name"],
            "EPA ID": row["EPA ID"],
            "error": "; ".join(errors),
        }
    return None


def scrape_sites(
    sites: pd.DataFrame,
    links: pd.DataFrame,
    links_dir: Path,
    failed_path: Path,
    workers: int,
    profiles: bool,
    collections: bool,
    retry_failed: bool,
):
    """
    ### scrape_sites():
    Runs scrape_worker() for each site (once per EPA ID, with the state table links of every
    list the site is on) and writes the sites that failed to failed_path.
    """
    crawl = sites.drop_duplicates(subset=["EPA ID"])
    rows = [(i + 1, row) for i, (_, row) in enumerate(crawl.iterrows())]

    failed_sites = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        futures = [
            executor.submit(
                scrape_worker,
                row,
                idx,
                links_dir,
                links[links["EPA ID"] == row["EPA ID"]],
                profiles,
                collections,
            )
            for idx, row in rows
        ]
        for future in as_completed(futures):
            result = future.result()
            if result:
                failed_sites.append(result)

    if failed_sites:
        pd.DataFrame(failed_sites).to_csv(failed_path, index=False)
        print(f"{len(failed_sites)} sites failed; saved to {failed_path}", flush=True)
    elif retry_failed and failed_path.exists():
        failed_path.unlink()
        print(f"Every failed site was scraped; removed {failed_path.name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Scrape EPA NPL Sites by State (final, deleted, proposed) and their documents."
    )
    parser.add_argument(
        "--lists",
        nargs="+",
        choices=list(NPL_LISTS),
        default=list(NPL_LISTS),
        help="Which NPL lists to scrape (default: all three)",
    )
    parser.add_argument(
        "--states", nargs="+", help="Only scrape these state codes (e.g. CT MA)"
    )
    parser.add_argument(
        "--limit", type=int, help="Only scrape the first N sites (for testing)"
    )
    parser.add_argument(
        "--no-profiles",
        action="store_true",
        help="Skip crawling the Site Progress Profiles (cumulis pages, needs a browser)",
    )
    parser.add_argument(
        "--no-collections",
        action="store_true",
        help="Skip listing each site's SEMSPUB AR/SC collections",
    )
    parser.add_argument(
        "--include-cumulis",
        action="store_true",
        help="Keep links that are already in the cumulis master in the NPL master",
    )
    parser.add_argument(
        "--retry-failed",
        action="store_true",
        help="Only scrape the sites in <output-dir>/failed_sites.csv from the last run",
    )
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--output-dir", type=Path, default=NPL_DIR)
    args = parser.parse_args()

    output_dir = args.output_dir
    links_dir = output_dir / "pdfs"
    links_dir.mkdir(parents=True, exist_ok=True)
    links_path = links_dir / "all_links.csv"
    master_path = output_dir / "pdf_key" / MASTER_NAME

    # STEP 1: Download the XML behind each state table
    session = requests.Session()
    session.headers.update(HEADERS)
    states_url = find_xml_url(session, NPL_LISTS["final"][1], STATES_XML)
    states_xml = session.get(states_url, timeout=60).content
    state_names = {t.get("C"): t.text for t in ET.fromstring(states_xml).iter("T")}
    print(f"State data: {states_url}", flush=True)

    # STEP 2: Build the site table
    tables = []
    for name in args.lists:
        status, page_url, xml_name = NPL_LISTS[name]
        xml_url = find_xml_url(session, page_url, xml_name)
        table = parse_sites(session.get(xml_url, timeout=60).content, state_names, status)
        print(f"{status + ':':14}{len(table):5} sites from {xml_url}", flush=True)
        tables.append(table)
    sites = pd.concat(tables).sort_values(["State", "Site Name"], ignore_index=True)

    failed_path = output_dir / "failed_sites.csv"
    filtered = bool(
        args.states or args.limit or args.retry_failed or len(args.lists) < len(NPL_LISTS)
    )
    if args.retry_failed:
        if not failed_path.exists():
            sys.exit(f"No {failed_path} to retry")
        retry_ids = pd.read_csv(failed_path, dtype=str)["EPA ID"]
        sites = sites[sites["EPA ID"].isin(retry_ids)]
        print(f"Retrying {sites['EPA ID'].nunique()} failed sites from {failed_path}", flush=True)
    if args.states:
        sites = sites[sites["State"].isin([s.upper() for s in args.states])]
    if args.limit:
        sites = sites[sites["EPA ID"].isin(sites["EPA ID"].drop_duplicates()[: args.limit])]

    # Partial runs don't overwrite the full site list
    if not filtered:
        sites.to_csv(output_dir / "npl_sites.csv", index=False)
        print(f"Saved {len(sites)} sites to {output_dir / 'npl_sites.csv'}", flush=True)

    # STEP 3: Save each site's state table links, list its SEMSPUB collections and crawl its
    # Site Progress Profile
    scrape_sites(
        sites,
        direct_links(sites),
        links_dir,
        failed_path,
        args.workers,
        profiles=not args.no_profiles,
        collections=not args.no_collections,
        retry_failed=args.retry_failed,
    )

    # STEP 4: Remove duplicates and update the master key
    update_master(links_path, master_path, include_cumulis=args.include_cumulis)
