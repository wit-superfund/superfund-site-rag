"""
Copy of scrape_site() from superfund-scraper/cumulis_scrape.py with fixes for sites that failed there
(that folder isn't writable from here, so the fixes live in this copy):

- A hub page that fails is skipped instead of discarding every link already found for the site
- Hub pages without a document table (e.g. site summaries) are read as is instead of timing out
- Slow pages (large Administrative Records) get 120s to load instead of 30s
- Returns the hub pages that failed so the caller can record the site as partially scraped
"""

import random
from pathlib import Path
from urllib.parse import urljoin

import pandas as pd
from bs4 import BeautifulSoup
from playwright.sync_api import Page
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError


def goto_with_retry(page: Page, url: str, retries: int = 3, wait: int = 5000):
    for attempt in range(1, retries + 1):
        try:
            # Large Administrative Record pages can take minutes to finish loading
            page.goto(url, wait_until="domcontentloaded", timeout=120000)
            try:
                page.wait_for_load_state("networkidle", timeout=30000)
            except PlaywrightTimeoutError:
                pass  # The page content is there; background requests can keep going
            return
        except Exception as e:
            print(f"Attempt {attempt} failed for {url}: {e}", flush=True)
            if attempt == retries:
                raise
            page.wait_for_timeout(wait * attempt)


def scrape_site(
    page: Page,
    site_link: str,
    site_name: str,
    site_epa_id: str,
    site_state: str,
    site_url: str,
    output_dir: Path,
    sites_visited: int,
    csv_lock,
) -> list[str]:
    """
    ### scrape_site():

    Navigates to EPA Superfund Site URL's, collects information in Pandas DataFrame, and write from
    DataFrame to `all_links.csv`. Returns the hub pages that could not be scraped.
    """

    def find_links(
        soup: BeautifulSoup, test_url: str, docdata_url_found: bool = False
    ) -> str | None:
        """
        ### find_links():
        Parses a Beautiful Soup object to extract URL's from specific EPA Superfund Sites
        """
        url = None
        found = docdata_url_found
        for link in soup.find_all("a", href=True):
            text = link.get_text(strip=True)
            full_url = urljoin(test_url, link.get("href"))

            # Find URL for Site Documents & Data
            if (found == False) and ("second.docdata" in full_url):
                url = full_url
                found = True

            # Populates list for sites commonly associated with storing document links
            elif docdata_url_found and (
                ("second.scs" in full_url) or ("second.ars" in full_url)
            ):
                hub_pages.append(full_url)

            # Populates list for sites that have a URL that is commonly used for storing documents
            if "semspub" in full_url:
                all_links.append({"title": text, "url": full_url})

        return url

    all_links = []
    hub_pages = []
    failed_hubs = []

    site_url = "https://" + site_link
    cumulis_url = "https://cumulis.epa.gov/supercpad/SiteProfiles/"

    # STEP 1: Load URL
    page.wait_for_timeout(random.randint(3000, 7000))
    goto_with_retry(page, site_url)

    soup = BeautifulSoup(page.content(), "html.parser")

    print("\n--- COLLECTING ALL LINKS FROM MAIN PAGE ---", flush=True)
    print(f"------ {site_url} ------\n", flush=True)

    # STEP 2: Collect ALL links from main page
    docdata_url = find_links(soup, cumulis_url)

    if not docdata_url:
        return failed_hubs

    # STEP 3: Visit DocData Page
    print(f"\nVisiting docdata page:\n{docdata_url}\n", flush=True)
    page.wait_for_timeout(random.randint(3000, 7000))
    goto_with_retry(page, docdata_url)

    doc_soup = BeautifulSoup(page.content(), "html.parser")

    # STEP 4: Store hub pages
    find_links(doc_soup, docdata_url, docdata_url_found=True)

    # STEP 5: Collect URL's to downloadable documents
    # A hub page that fails is skipped so the links from the other hub pages are still saved
    for hub_url in hub_pages:
        print(f"\nVisiting hub page: {hub_url}\n", flush=True)

        page.wait_for_timeout(random.randint(3000, 7000))
        try:
            goto_with_retry(page, hub_url)
        except Exception as e:
            print(f"Skipping hub page {hub_url}: {e}", flush=True)
            failed_hubs.append(hub_url)
            continue

        # Selects "All" to show all entries in the Table (site summary hub pages have no table)
        page_length = page.locator('select[name="doc-datatable_length"]')
        try:
            page_length.wait_for(timeout=30000)
            page_length.select_option(value="-1")
        except PlaywrightTimeoutError:
            print(f"No document table on {hub_url}, reading the page as is", flush=True)

        hub_soup = BeautifulSoup(page.content(), "html.parser")

        find_links(hub_soup, hub_url, docdata_url_found=False)

    # STEP 6: Remove duplicates
    seen = set()
    deduped = []
    for item in all_links:
        if item["url"] not in seen:
            seen.add(item["url"])
            deduped.append(item)

    if not deduped:
        print(f"No documents found for {site_name}. Skipping save.", flush=True)
        return failed_hubs

    # STEP 7: Save to CSV
    filename = output_dir / "all_links.csv"

    new_data_df = pd.DataFrame(deduped)

    new_data_df["Site Name"] = site_name
    new_data_df["EPA ID"] = site_epa_id
    new_data_df["State"] = site_state
    new_data_df["Site URL"] = site_url
    new_data_df["Site Visited"] = sites_visited

    column_order = ["Site Name", "EPA ID", "Site URL", "State", "title", "url"]
    new_data_df = new_data_df[column_order]

    with csv_lock:
        new_data_df.to_csv(
            filename,
            mode="a",
            index=False,
            header=not filename.exists(),
            encoding="utf-8",
        )

    print(f"Successfully appended {len(deduped)} links for {site_name}", flush=True)
    return failed_hubs
