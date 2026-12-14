"""
Lists every document SEMSPUB holds for a site, found by EPA ID, without a browser.

Uses the collection pages described in the SEMSPUB Coverage Audit (Oct 7, 2026):
- semspub.epa.gov/src/collections/<region>/AR/<EPA ID>: the site's Administrative Record collections
- semspub.epa.gov/src/collections/<region>/SC/<EPA ID>: the site's Site Collections
- semspub.epa.gov/src/cachejson/<region>/<AR|SC>/<number>: each collection's documents as JSON

This works for every site status (deleted, proposed, not NPL) and for sites whose profile
redirects to a custom web area with no Site Documents & Data page (e.g. epa.gov/butte), which
the cumulis crawl can't read. The requests are made by read_collection() and get_with_retry()
from site_docs.py in the project folder, so both tools list sites the same way.

SEMSPUB mixes up collection pages requested at the same time: in the Oct 21 Idaho test, with 4
sites listed at once, Bunker Hill was given Blackbird Mine's Site Collections and lost its own.
So sessions from new_session() send one request at a time across all threads, and index pages
whose title names a different EPA ID are retried.

Importing this module also makes requests use IPv4 only: on Oct 21, 2026 semspub.epa.gov gained
an IPv6 address that doesn't answer from Unity, and urllib3 tries it first, waiting ~130 s on
every request before falling back to IPv4 (curl and the browser aren't affected).
"""

import re
import socket
import sys
import threading
import time
from pathlib import Path

import pandas as pd
import requests
import urllib3.util.connection
from urllib.parse import parse_qs, urlsplit

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR))
from site_docs import (  # noqa: E402
    COLL_RE,
    COLLECTIONS_URL,
    DOC_URL,
    UA,
    get_with_retry,
    read_collection,
)

# IPv4 only (see the note at the top)
urllib3.util.connection.allowed_gai_family = lambda: socket.AF_INET

INDEX_EPA_ID_RE = re.compile(r"EPA ID:\s*([0-9A-Za-z]+)")
SEMSPUB_LOCK = threading.Lock()
SEMSPUB_RE = re.compile(
    r"^https?://semspub\.epa\.gov/(?:work/([0-9A-Za-z]{2})/(\d+)\.pdf|src/document/([0-9A-Za-z]{2})/(\d+))$",
    re.I,
)

# Columns of <output-dir>/collection_documents.csv (the metadata all_links.csv has no room for)
METADATA_COLUMNS = [
    "Site Name", "EPA ID", "State", "region", "doc_id", "title", "date", "author",
    "addressee", "pages", "size", "collection", "url",
]


def unwrap_safelink(url: str) -> str:
    """
    ### unwrap_safelink():
    Some EPA pages link documents through Outlook SafeLinks
    (https://gcc02.safelinks.protection.outlook.com/?url=https%3A%2F%2Fsemspub.epa.gov%2F...&data=...);
    returns the wrapped link. Seen Oct 27, 2026: the wrapper made the download's file name too long.
    """
    if "safelinks.protection.outlook.com" not in url:
        return url
    wrapped = parse_qs(urlsplit(url).query).get("url")
    return wrapped[0].strip() if wrapped else url


def src_url(url: str) -> str:
    """
    ### src_url():
    Rewrites semspub /work/<region>/<id>.pdf links to /src/document/<region>/<id>.

    /work/ files are temporary copies that only exist after the /src/document/ link has been
    requested, so downloading /work/ links directly misses most documents.

    Region 11 is written as HQ, the way the cumulis master has it (both forms give the same
    file), so the same headquarters document gets the same id in every master.
    """
    url = unwrap_safelink(str(url).strip())
    match = SEMSPUB_RE.match(url)
    if not match:
        return url
    region = (match.group(1) or match.group(3)).upper()
    doc_id = match.group(2) or match.group(4)
    return DOC_URL.format(region="HQ" if region == "11" else region, doc_id=doc_id)


def format_region(region) -> str:
    """1, "1", "01" or "R01" (the site list's format) -> "01"; "hq" -> "HQ" """
    region = str(region).strip().upper().removeprefix("R")
    return f"{int(region):02d}" if region.isdigit() else region.upper()


class SerialSession(requests.Session):
    """Session whose requests wait for each other across threads (see the note at the top)."""

    def request(self, *args, **kwargs):
        with SEMSPUB_LOCK:
            return super().request(*args, **kwargs)


def new_session() -> requests.Session:
    session = SerialSession()
    session.headers["User-Agent"] = UA
    return session


def same_document(url: str, final_url: str) -> bool:
    """
    ### same_document():
    True if a /src/document/<region>/<id> request ended at that document (normally a redirect to
    /work/<region>/<id>.<ext>). Non-SEMSPUB links aren't checked.
    """
    match = re.search(r"semspub\.epa\.gov/src/document/([0-9A-Za-z]{2})/(\d+)", url, re.I)
    if not match:
        return True
    region, doc_id = match.groups()
    # Region 11 is EPA headquarters: /src/document/11/<id> redirects to /work/HQ/<id>.pdf
    regions = "(?:11|HQ)" if region.upper() in ("11", "HQ") else region
    return bool(
        re.search(rf"/{regions}/{doc_id}(\.[A-Za-z0-9]+)?$", final_url.split("?")[0], re.I)
    )


def read_index(session: requests.Session, region: str, ctype: str, epa_id: str, tries: int = 3):
    """
    ### read_index():
    Returns the site's AR or SC collections index page, or None if it can't be read or keeps
    naming a different site.
    """
    url = COLLECTIONS_URL.format(region=region, ctype=ctype, epa_id=epa_id)
    for attempt in range(1, tries + 1):
        response = get_with_retry(session, url)
        if response is None:
            return None
        named = INDEX_EPA_ID_RE.search(response.text)
        if named and named.group(1).upper() == epa_id.upper():
            return response
        print(
            f"  {url}: page is for {named.group(1) if named else 'no site'}, "
            f"not {epa_id} (attempt {attempt})",
            flush=True,
        )
        time.sleep(10 * attempt)
    return None


def list_collections(
    session: requests.Session, epa_id: str, region, pause: float = 3.0
) -> tuple[pd.DataFrame, list[str]]:
    """
    ### list_collections():
    Returns one row per document in the site's AR and SC collections, and the collections
    (or index pages) that failed, so the site can be retried after a SEMSPUB outage.

    Each document is linked in the /src/document/ form using the region in its own link:
    collections cite documents filed under other regions (e.g. national guidance under HQ).
    """
    region = format_region(region)
    collections, failures = set(), []

    for ctype in ("AR", "SC"):
        response = read_index(session, region, ctype, epa_id)
        if response is None:
            failures.append(f"{ctype} index page")
            continue
        collections |= {
            (m.group(1).upper(), m.group(2).upper(), m.group(3))
            for m in COLL_RE.finditer(response.text)
        }
        time.sleep(pause)

    docs = {}
    for coll_region, ctype, cnum in sorted(collections):
        for row in read_collection(session, coll_region, ctype, cnum, failures):
            if row["doc_id"]:
                docs.setdefault((row["region"], row["doc_id"]), row)
        time.sleep(pause)

    rows = [
        {**row, "url": DOC_URL.format(region=doc_region, doc_id=doc_id)}
        for (doc_region, doc_id), row in docs.items()
    ]
    # site_name is the site SEMSPUB files the document under: shared regional collections (e.g.
    # Region 10's SC33207, listed for Alaska's Rasors Surplus) hold documents of many other sites
    columns = ["region", "doc_id", "title", "date", "author", "addressee", "pages", "size",
               "collection", "url", "site_name"]
    return pd.DataFrame(rows, columns=columns).fillna(""), failures
