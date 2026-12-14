"""
Scrapes SEMSPUB from its root: every collection EPA publishes, region by region, instead of
looking collections up one site at a time by EPA ID (npl_state_scrape.py, cumulis_scrape_all.py,
cerclis_scrape_all.py). Those can only find sites that are on one of our site lists; this finds
every collection, including regional/HQ collections that aren't filed under any one site.

SEMSPUB's collection lists (one page each, not paginated):
  https://semspub.epa.gov/src/collections/<01..10|HQ>/AR   Administrative Record collections
  https://semspub.epa.gov/src/collections/<01..10|HQ>/SC   Site (special) collections
Each row gives the collection number, description, EPA ID, site name, OU and document count.
Each collection's documents are read from https://semspub.epa.gov/src/cachejson/<region>/<AR|SC>/<n>.

Steps (subcommands; `all` runs them in order, each one resumes where it stopped):
  catalog    -> <out>/collections.csv        every collection in every region list
  documents  -> <out>/collection_docs.csv    one row per (collection, document)
                <out>/failed_collections.csv collections that couldn't be read or verified
  specialty  -> <out>/specialty_sites.csv    sites whose cumulis profile
                (cumulis.epa.gov/supercpad/cursites/csitinfo.cfm?id=<SEMS ID>) redirects to a
                custom web area (e.g. 0800416 -> www.epa.gov/butte)
                <out>/specialty_links.csv    document links found by crawling those web areas
  compare    -> <out>/semspub_catalog_master.csv  unique documents, master format, with
                in_combined_master; <out>/new_documents.csv (not in the combined master);
                <out>/comparison_summary.txt

Cross-talk check: SEMSPUB has answered one site's collection page with another's when requests
overlap (memory note, Oct 21). Each cachejson answer carries meta.total_data and
meta.collection_name, so every answer is checked against its catalog row (name must match, the
row count must match total_data) and retried if it doesn't.
"""

import argparse
import csv
import html
import json
import re
import sys
import threading
import time
from collections import deque
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import pandas as pd
import requests

from semspub_collections import src_url  # also forces IPv4 for semspub.epa.gov (see there)
from site_docs import CACHEJSON_URL, DOC_RE, UA, clean

WORKSPACE = Path("/scratch3/workspace/ergezerm_wit_edu-superfund")
OUT_DIR = WORKSPACE / "semspub_catalog"
COMBINED_MASTER = WORKSPACE / "master csv's" / "combined_master.csv"
NPL_SITES = WORKSPACE / "npl_state" / "npl_sites.csv"
CERCLIS_SITES = Path("/work/pi_larsonj_wit_edu/superfund/project/superfund/cerclis_2013/exports/sites.csv")

REGIONS = [f"{r:02d}" for r in range(1, 11)] + ["HQ"]
LIST_URL = "https://semspub.epa.gov/src/collections/{region}/{ctype}"
PROFILE_URL = "https://cumulis.epa.gov/supercpad/cursites/csitinfo.cfm?id={sems_id}"

CATALOG_COLUMNS = ["region", "ctype", "cnum", "collection", "description", "state", "epa_id",
                   "site_name", "ou_id", "ou_name", "doc_count"]
DOC_COLUMNS = ["region", "doc_id", "url", "title", "date", "author", "addressee", "pages",
               "size", "doc_site_name", "collection", "coll_region", "epa_id", "site_name",
               "state"]
MASTER_COLUMNS = ["url", "Site Name", "EPA ID", "Site URL", "State", "title", "Downloaded",
                  "path", "id"]

write_lock = threading.Lock()


def log(msg):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {msg}", flush=True)


def new_session():
    s = requests.Session()
    s.headers["User-Agent"] = UA
    return s


def get(session, url, tries=4, timeout=300, **kw):
    for attempt in range(1, tries + 1):
        try:
            r = session.get(url, timeout=timeout, **kw)
            if r.status_code < 400 or r.status_code == 404:
                return r
            reason = f"HTTP {r.status_code}"
        except requests.RequestException as e:
            reason = type(e).__name__
        log(f"  {url}: {reason} (attempt {attempt})")
        time.sleep(15 * attempt)
    return None


def doc_key(url: str) -> str:
    """Same id as the masters: <region><document number> of the /src/document/ link; other
    links (non-SEMSPUB PDFs) are keyed by the URL itself."""
    url = src_url(url)
    m = re.search(r"semspub\.epa\.gov/src/document/([0-9A-Za-z]{2})/(\d+)", url, re.I)
    return f"{m[1].upper()}{m[2]}" if m else url


def append_rows(path: Path, rows: list[dict], columns: list[str]):
    with write_lock:
        new = not path.exists()
        with open(path, "a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, columns, extrasaction="ignore")
            if new:
                w.writeheader()
            w.writerows(rows)


# ------------------------------------------------------------------------------- catalog

def parse_list(text: str, region: str, ctype: str) -> list[dict]:
    rows = []
    for tr in re.findall(r'<tr class="(?:altrow|empty)">(.*?)</tr>', text, re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        link_i = next((i for i, c in enumerate(cells) if "/src/collection/" in c), None)
        if link_i is None:
            continue
        m = re.search(r"/src/collection/([0-9A-Za-z]{2})/([A-Za-z]{2})(\d+)", cells[link_i])
        vals = [clean(c) for c in cells]
        after = vals[link_i + 1:]
        # Regional lists: state, number, link, EPA ID, site, OU ID, OU name, count
        # HQ lists:              number, link,                OU ID, OU name, count
        epa_id, site = (after[0], after[1]) if len(after) >= 5 else ("", "")
        rows.append({
            "region": m[1].upper(), "ctype": m[2].upper(), "cnum": m[3],
            "collection": f"{m[1].upper()}/{m[2].upper()}{m[3]}",
            "description": vals[link_i],
            "state": vals[link_i - 2] if link_i >= 2 else "",
            "epa_id": epa_id, "site_name": site,
            "ou_id": after[-3], "ou_name": after[-2], "doc_count": after[-1],
        })
    return rows


def build_catalog(out: Path, regions: list[str]):
    session = new_session()
    rows = []
    for region in regions:
        for ctype in ("AR", "SC"):
            url = LIST_URL.format(region=region, ctype=ctype)
            r = get(session, url)
            if r is None:
                sys.exit(f"Couldn't read {url}; rerun later")
            found = parse_list(r.text, region, ctype)
            n_links = len(set(re.findall(r"/src/collection/[0-9A-Za-z]{2}/[A-Za-z]{2}\d+", r.text)))
            if n_links != len(found):
                sys.exit(f"{url}: parsed {len(found)} rows but page links {n_links} collections")
            docs = sum(int(x["doc_count"] or 0) for x in found)
            log(f"{region}/{ctype}: {len(found):6} collections, {docs:8} documents listed")
            rows += found
            time.sleep(2)
    cat = pd.DataFrame(rows, columns=CATALOG_COLUMNS).drop_duplicates("collection")
    cat.to_csv(out / "collections.csv", index=False)
    log(f"Catalog: {len(cat)} collections, {pd.to_numeric(cat['doc_count']).sum()} document "
        f"listings -> {out / 'collections.csv'}")


# ----------------------------------------------------------------------------- documents

def read_collection(session, c: dict, tries: int = 4, suffix: str = ""):
    """Returns (rows, error). Retries until the answer is verifiably this collection's.
    suffix "/IDX" reads the collection's Index of Documents instead (see scrape_documents)."""
    url = CACHEJSON_URL.format(region=c["region"], ctype=c["ctype"], cnum=c["cnum"]) + suffix
    error = "no answer"
    for attempt in range(1, tries + 1):
        r = get(session, url)
        if r is not None and r.status_code == 200:
            try:
                try:
                    js = r.json()
                except ValueError:
                    # SEMSPUB doesn't escape quotes in meta.collection_name (05/SC70014:
                    # "AVENUE "E" GROUND WATER ..."); re-quote that one field
                    fixed = re.sub(r'"collection_name":"(.*)"\}\s*\}\s*$',
                                   lambda m: '"collection_name":' + json.dumps(m[1]) + "}}",
                                   r.text.strip(), flags=re.S)
                    js = json.loads(fixed)
                data, meta = js.get("data") or [], js.get("meta") or {}
                name = clean(str(meta.get("collection_name", "")))
                total = int(meta.get("total_data", len(data)))
                # Compare letters/digits only: catalog names can hold control-character
                # entities (&#26;) that the JSON leaves out
                def norm(x):
                    return re.sub(r"[^0-9a-z]", "", html.unescape(x).lower())
                if name and norm(name) != norm(c["description"]):
                    error = f"answer was for collection '{name}'"
                elif total != len(data):
                    error = f"{len(data)} rows but total_data {total}"
                else:
                    return data, None
            except ValueError:
                error = "not JSON"
        elif r is not None:
            error = f"HTTP {r.status_code}"
        log(f"  {c['collection']}: {error} (attempt {attempt})")
        time.sleep(20 * attempt)
    return None, error


def doc_rows(data: list, c: dict) -> list[dict]:
    rows = []
    for d in data:
        raw = (d.get("docTitle") or "").replace("\\/", "/")
        link = DOC_RE.search(raw)
        region = link[1].upper() if link else c["region"]
        doc_id = link[2] if link else str(d.get("docId") or "").strip()
        if not doc_id:
            continue
        url = src_url(f"https://semspub.epa.gov/src/document/{region}/{doc_id}")
        rows.append({
            "region": "HQ" if region == "11" else region, "doc_id": doc_id, "url": url,
            "title": clean(re.sub(r"<span class=.?fileinfo.*?</span>", "", raw, flags=re.S | re.I)),
            "date": d.get("docDate", ""),
            "author": clean(" ".join(filter(None, [d.get("author"), d.get("authorOrg")]))),
            "addressee": clean(" ".join(filter(None, [d.get("addressee"), d.get("addresseeOrg")]))),
            "pages": d.get("pageCount", ""), "size": d.get("contentSize", ""),
            "doc_site_name": d.get("siteName", ""), "collection": c["collection"],
            "coll_region": c["region"], "epa_id": c["epa_id"], "site_name": c["site_name"],
            "state": c["state"],
        })
    return rows


def scrape_documents(out: Path, workers: int, limit: int | None, pause: float,
                     indexes: bool = False):
    """
    Reads every collection's documents into collection_docs.csv, or with indexes=True every
    collection's Index of Documents (/src/cachejson/<region>/<type>/<n>/IDX, the PDF index EPA
    highlights at the top of an AR page) into index_docs.csv. The plain cachejson leaves the
    index PDFs out, which is why the region lists' document counts run 1-2 higher.
    """
    kind = "indexes" if indexes else "collections"
    suffix = "/IDX" if indexes else ""
    docs_path = out / ("index_docs.csv" if indexes else "collection_docs.csv")
    cat = pd.read_csv(out / "collections.csv", dtype=str).fillna("")
    done_path = out / f"done_{kind}.txt"
    done = set(done_path.read_text().split()) if done_path.exists() else set()
    todo = [c for c in cat.to_dict("records") if c["collection"] not in done]
    if limit:
        todo = todo[:limit]
    log(f"{kind.title()}: {len(cat)} collections in catalog, {len(done)} done earlier, {len(todo)} to read "
        f"with {workers} workers")
    local = threading.local()
    failed, count = [], [0]

    def work(c):
        if not hasattr(local, "s"):
            local.s = new_session()
        data, error = read_collection(local.s, c, suffix=suffix)
        time.sleep(pause)
        if data is None:
            return c, error
        rows = doc_rows(data, c)
        append_rows(docs_path, rows, DOC_COLUMNS)
        with write_lock:
            with open(done_path, "a") as f:
                f.write(c["collection"] + "\n")
            count[0] += 1
            if count[0] % 200 == 0:
                log(f"{count[0]}/{len(todo)} {kind} read")
        return c, None

    with ThreadPoolExecutor(workers) as ex:
        for fut in as_completed([ex.submit(work, c) for c in todo]):
            c, error = fut.result()
            if error:
                failed.append({**c, "error": error})
    fpath = out / f"failed_{kind}.csv"
    if failed:
        pd.DataFrame(failed).to_csv(fpath, index=False)
        log(f"{len(failed)} {kind} failed -> {fpath} (rerun the step to retry them)")
    elif fpath.exists() and not limit:
        fpath.unlink()
    log(f"Done: {count[0]} {kind} read this run")


# ----------------------------------------------------------------------------- specialty

def site_ids(out: Path) -> pd.DataFrame:
    """Every SEMS ID we know with its EPA ID: NPL lists + CERCLIS 2013 (the catalog only has
    EPA IDs, and csitinfo.cfm only takes SEMS IDs)."""
    frames = []
    if NPL_SITES.exists():
        n = pd.read_csv(NPL_SITES, dtype=str).fillna("")
        frames.append(n.rename(columns={"SEMS ID": "sems_id", "EPA ID": "epa_id",
                                        "Site Name": "site_name"})[["sems_id", "epa_id", "site_name"]])
    if CERCLIS_SITES.exists():
        c = pd.read_csv(CERCLIS_SITES, dtype=str, usecols=["SITE_ID", "EPA_ID", "SITE_NAME"]).fillna("")
        frames.append(c.rename(columns={"SITE_ID": "sems_id", "EPA_ID": "epa_id",
                                        "SITE_NAME": "site_name"}))
    ids = pd.concat(frames)
    ids = ids[ids["sems_id"].str.fullmatch(r"\d{7}")].drop_duplicates("sems_id")
    return ids


def crawl_web_area(session, start: str, max_pages: int, pause: float):
    """Breadth-first crawl of a custom web area (pages under the redirect's path) collecting
    SEMSPUB document links, other PDF links and SEMSPUB collection links."""
    parts = urlsplit(start)
    prefix = parts.path.rstrip("/")
    if prefix.count("/") < 1 or prefix in ("", "/superfund"):
        max_pages = 1  # not a site-specific area; only read the landing page
    host = parts.netloc
    seen, queue, links = set(), deque([start.split("?")[0].split("#")[0]]), {}
    while queue and len(seen) < max_pages:
        url = queue.popleft()
        if url in seen:
            continue
        seen.add(url)
        r = get(session, url, tries=2, timeout=30)
        time.sleep(pause)
        if r is None or r.status_code != 200 or "html" not in r.headers.get("content-type", ""):
            continue
        for href, text in re.findall(r'<a\s[^>]*href="([^"#]+)"[^>]*>(.*?)</a>', r.text, re.S | re.I):
            full = urljoin(url, html.unescape(href)).strip()
            p = urlsplit(full)
            title = clean(text)
            if DOC_RE.search(full) or re.search(r"semspub\.epa\.gov/src/collection/", full, re.I):
                links.setdefault(src_url(full), (title, url))
            elif p.path.lower().endswith(".pdf"):
                links.setdefault(full, (title, url))
            elif p.netloc == host and (p.path.rstrip("/") == prefix or p.path.startswith(prefix + "/")):
                queue.append(f"{p.scheme}://{p.netloc}{p.path}")
    return links, len(seen)


def check_specialty(out: Path, workers: int, limit: int | None, max_pages: int, pause: float,
                    only: list[str] | None):
    ids = site_ids(out)
    if only:
        ids = ids[ids["sems_id"].isin(only) | ids["epa_id"].isin(only)]
    checked_path = out / "profiles_checked.csv"
    done = set(pd.read_csv(checked_path, dtype=str)["sems_id"]) if checked_path.exists() else set()
    # Sites with SEMSPUB collections first, then NPL-list sites, then the other CERCLIS sites
    cat_ids = set(pd.read_csv(out / "collections.csv", dtype=str)["epa_id"].dropna())
    npl_ids = set(pd.read_csv(NPL_SITES, dtype=str)["SEMS ID"].dropna()) if NPL_SITES.exists() else set()
    ids = ids.assign(_p=~ids["epa_id"].isin(cat_ids) * 2 + ~ids["sems_id"].isin(npl_ids))
    ids = ids.sort_values("_p", kind="stable").drop(columns="_p")
    todo = ids[~ids["sems_id"].isin(done)].to_dict("records")
    if limit:
        todo = todo[:limit]
    log(f"Profiles: {len(ids)} known SEMS IDs, {len(done)} checked earlier, {len(todo)} to check")
    local = threading.local()
    count = [0]

    def work(site):
        if not hasattr(local, "s"):
            local.s = new_session()
        url = PROFILE_URL.format(sems_id=site["sems_id"])
        r = get(local.s, url, tries=3, timeout=120, allow_redirects=False, stream=True)
        status, target = ("error", "") if r is None else (str(r.status_code), r.headers.get("location", ""))
        if r is not None:
            r.close()
        time.sleep(pause)
        target = urljoin(url, target) if target else ""
        special = status.startswith("3") and "cumulis.epa.gov" not in urlsplit(target).netloc
        row = {**site, "status": status, "redirect": target, "specialty": "yes" if special else "no"}
        if special:
            links, pages = crawl_web_area(local.s, target, max_pages, pause)
            append_rows(out / "specialty_sites.csv", [{**row, "pages_crawled": pages,
                        "links_found": len(links)}],
                        ["sems_id", "epa_id", "site_name", "redirect", "pages_crawled", "links_found"])
            append_rows(out / "specialty_links.csv", [
                {"sems_id": site["sems_id"], "epa_id": site["epa_id"], "site_name": site["site_name"],
                 "web_area": target, "found_on": src, "title": t, "url": u}
                for u, (t, src) in links.items()],
                ["sems_id", "epa_id", "site_name", "web_area", "found_on", "title", "url"])
            log(f"  specialty: {site['sems_id']} {site['site_name']} -> {target} "
                f"({pages} pages, {len(links)} links)")
        append_rows(checked_path, [row], ["sems_id", "epa_id", "site_name", "status", "redirect", "specialty"])
        with write_lock:
            count[0] += 1
            if count[0] % 1000 == 0:
                log(f"{count[0]}/{len(todo)} profiles checked")

    with ThreadPoolExecutor(workers) as ex:
        for fut in as_completed([ex.submit(work, s) for s in todo]):
            fut.result()
    log(f"Done: {count[0]} profiles checked this run")


# ------------------------------------------------------------------------------- compare

def sizes_gb(df: pd.DataFrame) -> float:
    """Sum of SEMSPUB's contentSize strings ("13.95 MB", "393.73 KB") in GB"""
    m = df["size"].str.extract(r"([\d.,]+)\s*([KMGT]?B)", expand=True)
    unit = m[1].map({"B": 1, "KB": 1e3, "MB": 1e6, "GB": 1e9, "TB": 1e12})
    return float((pd.to_numeric(m[0].str.replace(",", ""), errors="coerce") * unit).sum() / 1e9)


def compare(out: Path):
    cat = pd.read_csv(out / "collections.csv", dtype=str).fillna("")
    docs = pd.read_csv(out / "collection_docs.csv", dtype=str).fillna("").assign(is_index="0")
    idx_path = out / "index_docs.csv"
    if idx_path.exists():
        idx = pd.read_csv(idx_path, dtype=str).fillna("").assign(is_index="1")
        docs = pd.concat([docs, idx], ignore_index=True)
    docs = docs.drop_duplicates(["collection", "region", "doc_id"])
    docs["id"] = docs["region"] + docs["doc_id"]

    # Specialty web-area links: SEMSPUB documents not in any collection, and other PDFs
    spec_path = out / "specialty_links.csv"
    spec = pd.read_csv(spec_path, dtype=str).fillna("") if spec_path.exists() else pd.DataFrame(
        columns=["sems_id", "epa_id", "site_name", "web_area", "found_on", "title", "url"])
    spec = spec[~spec["url"].str.contains("/src/collection/", case=False)].copy()
    spec["id"] = spec["url"].map(doc_key)

    master = pd.read_csv(COMBINED_MASTER, dtype=str, usecols=["url", "source", "Downloaded"]).fillna("")
    master["id"] = master["url"].map(doc_key)
    master_ids = set(master["id"])
    non_cerclis_ids = set(master.loc[master["source"] != "cerclis", "id"])

    # One row per document: the first collection that lists it, preferring site collections
    # (those carry the site's EPA ID) over HQ ones
    first = (docs.assign(_hq=docs["coll_region"] == "HQ", _noid=docs["epa_id"] == "")
             .sort_values(["_hq", "_noid"]).drop_duplicates("id"))
    n_colls = docs.groupby("id")["collection"].nunique()
    uniq = pd.DataFrame({
        "url": first["url"], "Site Name": first["site_name"].where(first["site_name"] != "", first["doc_site_name"]),
        "EPA ID": first["epa_id"], "Site URL": "", "State": first["state"], "title": first["title"],
        "Downloaded": "0", "path": "", "id": first["id"], "collection": first["collection"],
        "collections_listing": first["id"].map(n_colls), "date": first["date"],
        "pages": first["pages"], "size": first["size"],
        "found_via": first["is_index"].map({"1": "semspub_index", "0": "semspub_collection"}),
    })
    extra = spec[~spec["id"].isin(uniq["id"])].drop_duplicates("id")
    uniq = pd.concat([uniq, pd.DataFrame({
        "url": extra["url"], "Site Name": extra["site_name"], "EPA ID": extra["epa_id"],
        "Site URL": extra["web_area"], "State": "", "title": extra["title"], "Downloaded": "0",
        "path": "", "id": extra["id"], "collection": "", "collections_listing": 0, "date": "",
        "pages": "", "size": "", "found_via": "specialty_web_area"})], ignore_index=True)
    uniq["in_combined_master"] = uniq["id"].isin(master_ids).map({True: "1", False: "0"})
    uniq.to_csv(out / "semspub_catalog_master.csv", index=False)
    new = uniq[uniq["in_combined_master"] == "0"]
    new.to_csv(out / "new_documents.csv", index=False)

    sem = uniq[uniq["found_via"].str.startswith("semspub_")]
    master_sem = master[master["id"].str.match(r"^[0-9A-Z]{2}\d+$")]
    only_master = master_sem[~master_sem["id"].isin(set(uniq["id"]))]
    fails = out / "failed_collections.csv"
    n_failed = len(pd.read_csv(fails)) if fails.exists() else 0
    spec_sites = out / "specialty_sites.csv"
    n_spec = len(pd.read_csv(spec_sites)) if spec_sites.exists() else 0

    # Collections linked from specialty web areas that the region lists don't have
    spec_all = pd.read_csv(spec_path, dtype=str).fillna("") if spec_path.exists() else spec
    linked = spec_all["url"].str.extract(r"/src/collection/([0-9A-Za-z]{2})/([A-Za-z]{2}\d+)", expand=True).dropna()
    linked = set((linked[0].str.upper() + "/" + linked[1].str.upper()).replace(r"^11/", "HQ/", regex=True))
    missing_colls = sorted(linked - set(cat["collection"]))
    read = cat[cat["collection"].isin(set(docs["collection"]))]
    listed = pd.to_numeric(read["doc_count"], errors="coerce").fillna(0).sum()

    lines = [
        f"SEMSPUB catalog scrape vs current combined master ({datetime.now():%Y-%m-%d %H:%M})",
        "",
        f"Collections in SEMSPUB region lists:     {len(cat):>9,}",
        f"  read: {docs['collection'].nunique():,}   failed: {n_failed:,}",
        f"Document listings (collection, doc):     {len(docs):>9,}  (region lists' counts for "
        f"those collections: {int(listed):,}; the counts run 1-2 higher than the JSON)",
        f"Unique SEMSPUB documents (catalog):      {len(sem):>9,}",
        f"  of which only in an Index of Documents: {(sem['found_via'] == 'semspub_index').sum():>8,}",
        f"Specialty sites (csitinfo -> web area):  {n_spec:>9,}",
        f"  extra docs found only on those pages:  {len(extra):>9,}",
        f"Total unique documents (new scrape):     {len(uniq):>9,}",
        f"Collections linked from web areas but missing from region lists: {len(missing_colls)} "
        f"{' '.join(missing_colls[:20])}",
        "",
        f"Current combined_master.csv rows:        {len(master):>9,}  (unique ids {len(master_ids):,})",
        f"  of which SEMSPUB documents:            {master_sem['id'].nunique():>9,}",
        "",
        f"New scrape documents NOT in combined:    {len(new):>9,}",
        f"  ... also not in combined w/o CERCLIS:  {(~uniq['id'].isin(non_cerclis_ids)).sum():>9,}",
        f"Combined SEMSPUB docs NOT in new scrape: {only_master['id'].nunique():>9,}",
        f"Net gain (new scrape - combined):        {len(uniq) - len(master_ids):>+9,}",
        f"Size of the new documents (catalog sizes): {sizes_gb(new):,.1f} GB "
        f"({(new['size'] == '').sum():,} with no size)",
        "",
        "New documents by collection region / type:",
    ]
    nr = new.assign(ct=new["collection"].str.extract(r"/([A-Z]{2})\d+$", expand=False).fillna("web"),
                    rg=new["collection"].str[:2].replace("", "--"))
    lines += ["  " + l for l in nr.groupby(["rg", "ct"]).size().unstack(fill_value=0).to_string().splitlines()]
    lines += ["", "Top 25 sites by new documents (EPA ID, site):"]
    top = new.assign(k=new["EPA ID"].where(new["EPA ID"] != "", "(no site: HQ/regional)") + "  " + new["Site Name"])
    lines += [f"  {v:7,}  {k}" for k, v in top["k"].value_counts().head(25).items()]
    text = "\n".join(lines) + "\n"
    (out / "comparison_summary.txt").write_text(text)
    print(text, flush=True)


def download_key(out: Path):
    """
    Writes <out>/pdf_key/semspub_new_master.csv: the documents not in the combined master, in
    the master format npl_pdf_download.py reads (--output-dir <out> --master-name
    semspub_new_master.csv). Files go to <out>/pdfs/<State>/<EPA ID>/; documents of HQ and
    regional collections with no site go under <region>/<collection>/ instead. A rerun keeps the
    Downloaded/path status of rows already in the key.
    """
    new = pd.read_csv(out / "new_documents.csv", dtype=str).fillna("")
    coll = new["collection"].str.replace("/", "_")
    region = new["collection"].str[:2].where(new["collection"] != "", "web")
    new["State"] = new["State"].where(new["State"] != "", "R_" + region)
    new["EPA ID"] = new["EPA ID"].where(new["EPA ID"] != "", coll.where(coll != "", "no_site"))
    key_path = out / "pdf_key" / "semspub_new_master.csv"
    key_path.parent.mkdir(parents=True, exist_ok=True)
    if key_path.exists():
        # Matched by URL: npl_pdf_download.py rewrites the id column in its own format
        old = pd.read_csv(key_path, dtype=str).fillna("").drop_duplicates("url").set_index("url")
        done = new["url"].map(old["Downloaded"]).fillna("0")
        new["path"] = new["url"].map(old["path"]).fillna("")
        new["Downloaded"] = done
    new[MASTER_COLUMNS + ["found_via", "collection", "size"]].to_csv(key_path, index=False)
    log(f"Download key: {len(new)} documents ({(new['Downloaded'] == '1').sum()} downloaded) -> {key_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("step", choices=["catalog", "documents", "indexes", "specialty", "compare",
                                     "download-key", "all"])
    ap.add_argument("--output-dir", type=Path, default=OUT_DIR)
    ap.add_argument("--regions", nargs="+", default=REGIONS, help="e.g. 01 HQ (default: all)")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, help="Only this many collections / profiles (testing)")
    ap.add_argument("--pause", type=float, default=1.0, help="Seconds each worker waits per request")
    ap.add_argument("--max-pages", type=int, default=150, help="Pages crawled per specialty web area")
    ap.add_argument("--sites", nargs="+", help="specialty: only these SEMS or EPA IDs (testing)")
    args = ap.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    regions = [r.upper().zfill(2) if r.isdigit() else r.upper() for r in args.regions]

    if args.step in ("catalog", "all") and (args.step == "catalog" or not (args.output_dir / "collections.csv").exists()):
        build_catalog(args.output_dir, regions)
    if args.step in ("documents", "all"):
        scrape_documents(args.output_dir, args.workers, args.limit, args.pause)
    if args.step in ("indexes", "all"):
        scrape_documents(args.output_dir, args.workers, args.limit, args.pause, indexes=True)
    if args.step in ("specialty", "all"):
        check_specialty(args.output_dir, args.workers, args.limit, args.max_pages, args.pause, args.sites)
    if args.step in ("compare", "all"):
        compare(args.output_dir)
    if args.step in ("download-key", "all"):
        download_key(args.output_dir)
