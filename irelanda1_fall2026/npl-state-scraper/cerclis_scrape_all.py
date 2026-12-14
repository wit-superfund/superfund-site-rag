"""
Scrapes SEMSPUB documents for every site in the CERCLIS 2013 archive (cerclis_2013/, 36,607 sites),
the way cumulis_scrape_all.py does for the cumulis site list:

- Every site is kept, whatever its status: CERCLIS was retired in 2013, after the NPL sites had moved
  to SEMS, so almost all of its sites are "Not on the NPL" (NFRAP, removal only, deferred to RCRA,
  removed from the proposed NPL, ...). Only 17 of them are in the cumulis site list
- Lists each site's SEMSPUB AR/SC collections by EPA ID (semspub_collections.py). CERCLIS sites have no
  Site Progress Profile, so there is no profile crawl
- Writes one row per site to progress.csv as soon as it is listed, keyed by EPA ID (843 site names are
  shared by more than one site), so a run that is cut off continues where it stopped

Outputs (in --output-dir, default <workspace>/cerclis_2013):
- sites.csv: every CERCLIS site field from the export, plus documents/collections_failed per site
- pdfs/all_links.csv, pdfs/collection_documents.csv: as in npl_state_scrape.py
- progress.csv, failed_sites.csv: sites listed so far; sites whose listing failed (retry with --retry-failed)
- pdf_key/cerclis_master.csv: every document found, one row per document id (Downloaded = 0)
- <workspace>/master csv's/cerclis_master.csv: the same, plus
  - in_other_master (npl, cumulis, both or empty), so documents the NPL/cumulis masters already have
    aren't downloaded twice
  - semspub_site_name / site_match: the site SEMSPUB files the document under, and whether that is the
    CERCLIS site. Some sites list shared regional collections (Alaska's Rasors Surplus lists Region 10's
    SC33207, 225 documents of Commencement Bay, Portland Harbor, Bunker Hill, ...), so site_match = no
    marks documents that belong to another site

Download with: npl_pdf_download.py --output-dir <output-dir> --master-name cerclis_master.csv
"""

import argparse
import re
import shutil
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd

from npl_state_scrape import LINK_COLUMNS, NPL_DIR, PDF_KEY_PATH, update_master, url_ids
from semspub_collections import METADATA_COLUMNS, format_region, list_collections, new_session
from utilities.config import CUMULIS_DIR

PROJECT_DIR = Path(__file__).resolve().parent.parent
SITES_CSV = PROJECT_DIR / "cerclis_2013" / "exports" / "sites.csv"
WORKSPACE = CUMULIS_DIR.parent
MASTER_NAME = "cerclis_master.csv"
OTHER_MASTERS = {
    "npl": [NPL_DIR / "pdf_key" / "npl_pdfs_master.csv"],
    "cumulis": [PDF_KEY_PATH, CUMULIS_DIR / "all_status" / "pdf_key" / "cumulis_all_master.csv"],
}
PROGRESS_COLUMNS = ["EPA ID", "Site Name", "documents", "failures"]

write_lock = threading.Lock()
count_lock = threading.Lock()
sites_completed = 0


def read_site_list(path: Path) -> pd.DataFrame:
    """CERCLIS export -> the column names the other scrapers use (all original fields kept)."""
    sites = pd.read_csv(path, dtype=str).fillna("")
    sites = sites.rename(columns={"EPA_ID": "EPA ID", "SITE_NAME": "Site Name", "STATE": "State"})
    sites["Region"] = sites["REGION"].map(format_region)
    sites["NPL Status"] = sites["NPL_DESC"]
    sites["Site Status"] = sites["NON_NPL_DE"].where(sites["NON_NPL_DE"] != "", sites["NPL_DESC"])
    return sites


def append_csv(df: pd.DataFrame, path: Path):
    df.to_csv(path, mode="a", index=False, header=not path.exists(), encoding="utf-8")


def list_site(row: pd.Series, links_dir: Path, progress_path: Path, total: int, pause: float):
    """Lists one site's collections, saves its links and marks it done in progress.csv."""
    global sites_completed
    try:
        with new_session() as session:
            docs, failures = list_collections(session, row["EPA ID"], row["Region"], pause=pause)
    except Exception as e:  # one bad site must not stop the run
        docs, failures = pd.DataFrame(), [f"{type(e).__name__}: {e}"[:200]]

    with write_lock:
        if not docs.empty:
            docs = docs.assign(
                **{"Site Name": row["Site Name"], "EPA ID": row["EPA ID"], "Site URL": "",
                   "State": row["State"]}
            )
            append_csv(docs[LINK_COLUMNS], links_dir / "all_links.csv")
            append_csv(docs[METADATA_COLUMNS + ["site_name"]], links_dir / "collection_documents.csv")
        append_csv(
            pd.DataFrame([[row["EPA ID"], row["Site Name"], len(docs), " ".join(failures)]],
                         columns=PROGRESS_COLUMNS),
            progress_path,
        )
    with count_lock:
        sites_completed += 1
        done = sites_completed
    print(f"[{done}/{total}] {row['EPA ID']} {row['Site Name']}: {len(docs)} documents"
          + (f" ({len(failures)} failed: {' '.join(failures)})" if failures else ""), flush=True)


def read_progress(path: Path) -> pd.DataFrame:
    """Last progress row per site (a retried site gets a new row)."""
    if not path.exists():
        return pd.DataFrame(columns=PROGRESS_COLUMNS)
    progress = pd.read_csv(path, dtype=str, on_bad_lines="skip").fillna("")
    return progress.drop_duplicates(subset=["EPA ID"], keep="last")


def other_master_ids() -> dict[str, set]:
    found = {}
    for name, paths in OTHER_MASTERS.items():
        ids = set()
        for p in paths:
            if p.exists():
                ids |= set(url_ids(pd.read_csv(p, usecols=["url"], dtype=str)["url"].fillna("")))
            else:
                print(f"  ({p} not found; not used for in_other_master)", flush=True)
        found[name] = ids
    return found


def name_key(name: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", str(name).upper())


def site_match(cerclis_name: str, semspub_name: str) -> str:
    """yes if the names agree (ignoring punctuation, or one contains the other), no if not, "" if unknown"""
    a, b = name_key(cerclis_name), name_key(semspub_name)
    if not b:
        return ""
    return "yes" if a == b or (min(len(a), len(b)) >= 6 and (a in b or b in a)) else "no"


def write_final_list(master_path: Path, final_dir: Path, metadata_path: Path):
    """Copies the CERCLIS master to the shared master csv's folder, flagging documents held elsewhere."""
    master = pd.read_csv(master_path, dtype=str).fillna("")
    master["id"] = url_ids(master["url"])
    meta = pd.read_csv(metadata_path, dtype=str, on_bad_lines="skip").fillna("")
    if "site_name" in meta.columns:
        meta["id"] = url_ids(meta["url"])
        names = meta.drop_duplicates(subset=["id", "EPA ID"]).set_index(["id", "EPA ID"])["site_name"]
        master["semspub_site_name"] = [names.get((i, e), "") for i, e in zip(master["id"], master["EPA ID"])]
    else:
        master["semspub_site_name"] = ""
    master["site_match"] = [site_match(a, b) for a, b in zip(master["Site Name"], master["semspub_site_name"])]
    others = other_master_ids()
    in_npl, in_cumulis = master["id"].isin(others["npl"]), master["id"].isin(others["cumulis"])
    master["in_other_master"] = ""
    master.loc[in_npl & ~in_cumulis, "in_other_master"] = "npl"
    master.loc[~in_npl & in_cumulis, "in_other_master"] = "cumulis"
    master.loc[in_npl & in_cumulis, "in_other_master"] = "both"
    final_dir.mkdir(parents=True, exist_ok=True)
    out = final_dir / MASTER_NAME
    tmp = out.with_name(out.name + ".tmp")
    master.to_csv(tmp, index=False)
    tmp.replace(out)
    print(f"\nFinal list: {out}", flush=True)
    print(f"  {len(master)} documents from {master['EPA ID'].nunique()} sites", flush=True)
    print(master["in_other_master"].replace("", "only in CERCLIS").value_counts().to_string(), flush=True)
    print("site_match (SEMSPUB files the document under this CERCLIS site):", flush=True)
    print(master["site_match"].replace("", "unknown").value_counts().to_string(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scrape SEMSPUB documents for every CERCLIS 2013 site.")
    parser.add_argument("--sites-csv", type=Path, default=SITES_CSV)
    parser.add_argument("--output-dir", type=Path, default=WORKSPACE / "cerclis_2013")
    parser.add_argument("--final-dir", type=Path, default=WORKSPACE / "master csv's",
                        help="where the final list (cerclis_master.csv) is copied")
    parser.add_argument("--states", nargs="+", help="Only these state codes (e.g. CT MA)")
    parser.add_argument("--limit", type=int, help="Only the first N sites still to do (for testing)")
    parser.add_argument("--retry-failed", action="store_true",
                        help="Only the sites in <output-dir>/failed_sites.csv")
    parser.add_argument("--redo", action="store_true", help="Ignore progress.csv and list every site again")
    parser.add_argument("--workers", type=int, default=4,
                        help="threads; SEMSPUB requests still go one at a time, the pauses overlap")
    parser.add_argument("--pause", type=float, default=3.0, help="seconds between a site's requests")
    parser.add_argument("--merge-only", action="store_true",
                        help="Skip scraping; rebuild the master and final list from all_links.csv")
    args = parser.parse_args()

    out = args.output_dir
    links_dir = out / "pdfs"
    links_dir.mkdir(parents=True, exist_ok=True)
    progress_path, failed_path = out / "progress.csv", out / "failed_sites.csv"

    sites = read_site_list(args.sites_csv)
    print(f"{len(sites)} CERCLIS sites", flush=True)
    print(sites["Site Status"].value_counts().to_string(), flush=True)

    if not args.merge_only:
        todo = sites
        if args.retry_failed:
            if not failed_path.exists():
                sys.exit(f"No {failed_path} to retry")
            todo = todo[todo["EPA ID"].isin(pd.read_csv(failed_path, dtype=str)["EPA ID"])]
        elif not args.redo:
            done = read_progress(progress_path)
            todo = todo[~todo["EPA ID"].isin(done.loc[done["failures"] == "", "EPA ID"])]
        if args.states:
            todo = todo[todo["State"].isin([s.upper() for s in args.states])]
        if args.limit:
            todo = todo[: args.limit]
        print(f"Listing {len(todo)} sites ({len(sites) - len(todo)} done or filtered out), "
              f"{args.workers} workers, pause {args.pause}s", flush=True)

        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futures = [ex.submit(list_site, row, links_dir, progress_path, len(todo), args.pause)
                       for _, row in todo.iterrows()]
            for f in as_completed(futures):
                f.result()

    # failed_sites.csv and sites.csv from everything listed so far (all runs)
    progress = read_progress(progress_path)
    failed = progress[progress["failures"] != ""]
    if not failed.empty:
        failed.to_csv(failed_path, index=False)
        print(f"{len(failed)} sites failed; saved to {failed_path} (rerun with --retry-failed)", flush=True)
    elif failed_path.exists():
        failed_path.unlink()
    summary = sites.merge(
        progress[["EPA ID", "documents", "failures"]].rename(columns={"failures": "collections_failed"}),
        on="EPA ID", how="left",
    ).fillna({"documents": "", "collections_failed": ""})
    summary.to_csv(out / "sites.csv", index=False)
    print(f"sites.csv: {len(summary)} sites, {(summary['documents'] != '').sum()} listed, "
          f"{(summary['documents'].replace('', '0').astype(int) > 0).sum()} with documents", flush=True)

    if not (links_dir / "all_links.csv").exists():
        sys.exit("No documents found yet; nothing to merge")
    master_path = out / "pdf_key" / MASTER_NAME
    # include_cumulis: keep every CERCLIS document here; in_other_master marks the overlap instead
    update_master(links_dir / "all_links.csv", master_path, include_cumulis=True, label="CERCLIS")
    write_final_list(master_path, args.final_dir, links_dir / "collection_documents.csv")
