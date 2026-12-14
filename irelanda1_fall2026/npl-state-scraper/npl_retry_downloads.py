"""
Retries the NPL downloads that timed out in npl_pdf_download.py.

Most of those are very large PDFs (hundreds of MB to several GB) that semspub serves slowly,
so the 30s read timeout and 20 workers in site_pdf_download.py drop them. This script:

- Reads <output-dir>/pdfs/failed/failed_downloads.csv and retries the timeouts and connection
  errors (SEMSPUB has had DNS outages). 404s, EPA error pages ("not available online") and plain
  http:// links are left out, they can't be fixed by retrying
- Requests /src/document/ links, keeps any non-HTML file named by its type (.pdf, .xls, .zip, ...)
- Downloads with a long read timeout and few workers, to <id>.pdf.part first,
  resuming from where it stopped if the connection drops
- Marks each finished file Downloaded = 1 in the NPL master, like the main downloader
- Writes what still failed to <output-dir>/pdfs/failed/failed_downloads_retry.csv
"""

import argparse
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import requests

from npl_pdf_download import NOT_ONLINE
from npl_state_scrape import MASTER_NAME, NPL_DIR, url_ids
from semspub_collections import same_document, src_url
from site_docs import extension_for

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
CHUNK_SIZE = 1024 * 1024

print_lock = threading.Lock()


def log(message: str):
    with print_lock:
        print(message, flush=True)


def download_resumable(url: str, filepath: Path, read_timeout: int, attempts: int) -> Path:
    """
    ### download_resumable():
    Downloads url to filepath through a .part file, resuming with a Range request after a drop.
    The saved file's extension comes from the response's content type; returns its path.
    """
    ext = filepath.suffix
    part_path = filepath.with_name(f"{filepath.name}.part")

    for attempt in range(1, attempts + 1):
        have = part_path.stat().st_size if part_path.exists() else 0
        headers = {**HEADERS, **({"Range": f"bytes={have}-"} if have else {})}
        try:
            with requests.get(
                url, headers=headers, stream=True, timeout=(60, read_timeout)
            ) as response:
                if response.status_code == 416:
                    # The .part file already has every byte
                    break
                response.raise_for_status()
                if not same_document(url, response.url):
                    raise ValueError(f"SEMSPUB sent a different document ({response.url})")
                content_type = response.headers.get("Content-Type", "")
                if "text/html" in content_type.lower():
                    raise ValueError(NOT_ONLINE)
                ext = extension_for(
                    content_type, b"", response.headers.get("Content-Disposition", "")
                )

                # 206 continues the .part file; 200 means the server sent the whole file again
                mode = "ab" if have and response.status_code == 206 else "wb"
                if mode == "wb":
                    have = 0
                total = have + int(response.headers.get("Content-Length", 0))

                with part_path.open(mode) as pdf_file:
                    for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                        pdf_file.write(chunk)

            size = part_path.stat().st_size
            if total and size < total:
                raise IOError(f"incomplete download ({size} of {total} bytes)")
            break
        except (OSError, requests.RequestException) as e:
            log(f"Attempt {attempt} failed for {url}: {e}")
            if attempt == attempts:
                raise
            time.sleep(30 * attempt)

    filepath = filepath.with_suffix(ext)
    part_path.replace(filepath)
    return filepath


def main():
    parser = argparse.ArgumentParser(description="Retry NPL downloads that timed out.")
    parser.add_argument("--output-dir", type=Path, default=NPL_DIR)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument("--read-timeout", type=int, default=300)
    parser.add_argument("--attempts", type=int, default=5)
    parser.add_argument("--limit", type=int, help="Only retry the first N files (for testing)")
    args = parser.parse_args()

    pdf_dir = args.output_dir / "pdfs"
    failed_path = pdf_dir / "failed" / "failed_downloads.csv"
    retry_failed_path = pdf_dir / "failed" / "failed_downloads_retry.csv"
    master_path = args.output_dir / "pdf_key" / MASTER_NAME

    failed = pd.read_csv(failed_path, dtype=str).fillna("")
    retry = failed[
        failed["error"].str.contains(
            "timed out|connection|resolve|temporar|max retries", case=False
        )
        & ~failed["error"].str.contains(NOT_ONLINE, regex=False)
        & failed["URL"].str.startswith("https://")
    ].drop_duplicates(subset=["URL"])

    master = pd.read_csv(master_path, dtype=str).fillna("")
    todo = master[master["url"].isin(retry["URL"]) & (master["Downloaded"] != "1")]
    if args.limit:
        todo = todo[: args.limit]
    log(f"Retrying {len(todo)} downloads ({len(failed) - len(retry)} failures not retryable)")

    def worker(idx, row):
        doc_id = url_ids(pd.Series([row["url"]]))[0]
        filepath = pdf_dir / row["State"] / row["EPA ID"] / f"{doc_id}.pdf"
        filepath.parent.mkdir(parents=True, exist_ok=True)
        log(f"Starting {filepath.name} ({row['url']})")
        start = time.monotonic()
        filepath = download_resumable(
            src_url(row["url"]), filepath, args.read_timeout, args.attempts
        )
        size_mb = filepath.stat().st_size / 1e6
        log(f"Downloaded {filepath.name}: {size_mb:.0f} MB in {time.monotonic() - start:.0f}s")
        return filepath

    still_failed = []
    done = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(worker, idx, row): (idx, row) for idx, row in todo.iterrows()}
        for future in as_completed(futures):
            idx, row = futures[future]
            try:
                filepath = future.result()
            except Exception as e:
                log(f"Skipping {row['url']}: {e}")
                still_failed.append(
                    {"Title": row["title"], "URL": row["url"], "EPA ID": row["EPA ID"], "error": str(e)}
                )
                continue

            master.at[idx, "Downloaded"] = "1"
            master.at[idx, "path"] = str(filepath)
            done += 1
            log(f"# Retried downloads finished: {done} of {len(todo)}")

            # Save after every file so a cancelled job keeps its progress
            temp_path = master_path.with_name(f"{master_path.name}.tmp")
            master.to_csv(temp_path, index=False)
            temp_path.replace(master_path)

    pd.DataFrame(still_failed, columns=["Title", "URL", "EPA ID", "error"]).to_csv(
        retry_failed_path, index=False
    )
    log(f"\nDownloaded {done} of {len(todo)}; {len(still_failed)} still failed ({retry_failed_path})")


if __name__ == "__main__":
    main()
