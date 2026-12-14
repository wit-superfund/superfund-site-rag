"""
Downloads the documents in the NPL master key using site_pdf_download.py from superfund-scraper.

Same behavior as the cumulis downloader, pointed at the NPL files:
- Reads/updates <output-dir>/pdf_key/npl_pdfs_master.csv (Downloaded and path columns)
- Saves files to <output-dir>/pdfs/<State>/<EPA ID>/<id>.<ext>
- Writes failures to <output-dir>/pdfs/failed/failed_downloads.csv

download_document() replaces site_pdf_download.download_pdf() to follow the SEMSPUB Coverage
Audit (Oct 7, 2026) notes for the downloader:
- Requests /src/document/<region>/<id> (never /work/, those copies only exist after a request)
- Waits up to 5 minutes for data, since EPA builds uncached files on request (30-60 s)
- Keeps any non-HTML file, named by its type (.pdf, .xls, .zip, ...); a text/html response is
  EPA's error page and is recorded as "not available online"
- Checks that the redirect ends at the requested document (see semspub_collections.py)
- Files already in the site folder are kept instead of downloaded again
Rows that fail (including connection errors during outages) stay Downloaded = 0, so running
the downloader again retries them.
"""

import argparse
import os
import sys
from pathlib import Path

SCRAPER_DIR = Path(__file__).resolve().parent.parent / "superfund-scraper"
sys.path.insert(0, str(SCRAPER_DIR))
import site_pdf_download  # noqa: E402

import pandas as pd  # noqa: E402

from npl_state_scrape import MASTER_NAME, NPL_DIR, url_ids  # noqa: E402
from semspub_collections import same_document, src_url  # noqa: E402
from site_docs import extension_for  # noqa: E402

READ_TIMEOUT = 300
CHUNK_SIZE = 1024 * 1024
NOT_ONLINE = "not available online (EPA error page)"


def download_document(session, row, output_dir="pdfs"):
    """
    ### download_document():
    Downloads one master row to <output_dir>/<State>/<EPA ID>/<id>.<ext> and returns the path.
    """
    url = src_url(row["url"])
    if not url or not url.startswith("http"):
        raise ValueError(f"Invalid URL for '{row['title']}'")

    doc_id = url_ids(pd.Series([url]))[0]
    site_dir = Path(output_dir) / str(row["State"]) / str(row["EPA ID"])
    site_dir.mkdir(parents=True, exist_ok=True)

    for existing in site_dir.glob(f"{doc_id}.*"):
        if existing.suffix != ".part" and existing.stat().st_size > 0:
            return str(existing)

    part_path = site_dir / f"{doc_id}.part"
    site_pdf_download.wait_for_download_slot()
    with session.get(
        url, headers=site_pdf_download.HEADERS, timeout=(60, READ_TIMEOUT), stream=True
    ) as response:
        response.raise_for_status()
        if not same_document(url, response.url):
            raise RuntimeError(f"SEMSPUB sent a different document ({response.url})")
        content_type = response.headers.get("Content-Type", "")
        if "text/html" in content_type.lower():
            raise ValueError(NOT_ONLINE)

        chunks = response.iter_content(chunk_size=CHUNK_SIZE)
        first = next(chunks, b"")
        ext = extension_for(content_type, first, response.headers.get("Content-Disposition", ""))
        try:
            with part_path.open("wb") as out:
                out.write(first)
                for chunk in chunks:
                    out.write(chunk)
        except BaseException:
            part_path.unlink(missing_ok=True)
            raise

    filepath = site_dir / f"{doc_id}{ext}"
    os.replace(part_path, filepath)
    return str(filepath)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download the documents in the NPL master key.")
    parser.add_argument("--output-dir", type=Path, default=NPL_DIR)
    parser.add_argument(
        "--master-name",
        default=MASTER_NAME,
        help="Master key in <output-dir>/pdf_key/ (cumulis_all_master.csv for cumulis_scrape_all.py)",
    )
    parser.add_argument(
        "--reuse-from",
        type=Path,
        help="Another master key; documents already downloaded there are marked downloaded "
        "here (pointing at that file) instead of being downloaded again",
    )
    args = parser.parse_args()

    # site_pdf_download.main() reads these module globals
    site_pdf_download.PDF_DIR = args.output_dir / "pdfs"
    site_pdf_download.PDF_KEY_PATH = args.output_dir / "pdf_key" / args.master_name

    if args.reuse_from:
        key_path = site_pdf_download.PDF_KEY_PATH
        master = pd.read_csv(key_path, dtype=str).fillna("")
        other = pd.read_csv(args.reuse_from, dtype=str).fillna("")
        other = other[(other["Downloaded"] == "1") & (other["path"] != "")]
        other_paths = dict(zip(url_ids(other["url"]), other["path"]))
        reuse = (master["Downloaded"] != "1") & url_ids(master["url"]).isin(other_paths)
        master.loc[reuse, "path"] = url_ids(master.loc[reuse, "url"]).map(other_paths)
        master.loc[reuse, "Downloaded"] = "1"
        master.to_csv(key_path, index=False)
        print(f"Reused {reuse.sum()} documents already downloaded in {args.reuse_from}", flush=True)
    site_pdf_download.download_pdf = download_document
    site_pdf_download.main()

    # The downloader reads id as a number, which drops leading zeros; restore them
    key_path = site_pdf_download.PDF_KEY_PATH
    master = pd.read_csv(key_path, dtype=str).fillna("")
    master["id"] = url_ids(master["url"])
    master.to_csv(key_path, index=False)
