# SEMSPUB catalog scrape: summary of changes (Nov 24–26, 2026)

## In short

We changed how we collect Superfund documents. The old scrapers started from lists of sites and looked up each site in SEMSPUB, EPA's document database. The new scraper starts from SEMSPUB itself and reads every collection it publishes, whether or not the site is on one of our lists.

The new scrape found **84,034 documents we didn't have** (about 400 GB), and 83,799 of them are now downloaded. `combined_master.csv` went from 402,976 to **487,009 documents**, and from 2,702 to **5,145 sites**.

## How the new scrape differs from the previous ones

| | Previous scrapers (Sept–Oct 2026) | New scraper (Nov 2026) |
|---|---|---|
| Starting point | Site lists: the NPL "by State" pages, the cumulis XLS (1,904 sites) and CERCLIS 2013 (36,607 sites) | SEMSPUB's 22 region collection lists (`/src/collections/<01–10, HQ>/<AR, SC>`) |
| How collections are found | Looked up one site at a time by EPA ID | Every collection SEMSPUB lists: **13,492** |
| Documents with no site | Missed | Included (HQ and regional collections) |
| Sites on none of our lists | Missed | Included |
| AR index PDFs | Only when linked from a cumulis page | Read from each collection's index list (`.../IDX`) |
| Custom EPA site web areas | Not checked | All 38,430 known site IDs checked |
| Browser needed | Yes, for cumulis profile pages | No |
| Checking answers belong to the right collection | Index pages only | Every answer is checked against its collection's name and document count |

The previous scrapers are unchanged and still work. The new one is an extra script, `semspub_catalog_scrape.py`.

## What was added

### 1. Documents (84,034 new; 83,799 downloaded)

New documents by region and collection type:

| Region | Administrative Record | Site collections | Total |
|---|---:|---:|---:|
| 01 | 2,745 | 2,107 | 4,852 |
| 02 | 1,774 | 1,084 | 2,858 |
| 03 | 5,409 | 2,028 | 7,437 |
| 04 | 962 | 160 | 1,122 |
| 05 | 13,338 | 7,397 | 20,735 |
| 06 | 1,438 | 19 | 1,457 |
| 07 | 9,663 | 1,147 | 10,810 |
| 08 | 421 | 126 | 547 |
| 09 | 9,640 | 265 | 9,905 |
| 10 | 1,177 | 378 | 1,555 |
| HQ | — | 22,704 | 22,704 |
| Specialty web areas | | | 52 |

Where they come from:

- **National HQ collections (22,704).** These include "OSRTI Information Management Branch" (11,651), "Guidance Documents" (2,774), Regional Decision Documents and Construction Completion documents.
- **Regional catch-all collections.** Examples are "MISCELLANEOUS" (4,321), "SUNRISE MOUNTAIN LANDFILL" (2,314, actually filed under a non-CERCLIS ID), "NOSITEID" (709) and "GENERAL SUPERFUND PROGRAM" (613).
- **Sites that were on none of our lists.** Examples are Dimock Residential Groundwater (1,794), Lindsay Light II (1,347), Northeast Church Rock Mine (990), the Navajo abandoned uranium mines (674), Tronox NE Churchrock (479), East Palestine Train Derailment (399) and Gold King Mine Release (384).
- **More documents for sites we already had.** These are collections the per-site lookups never returned, for example MEW Study Area (814), Alcoa Davenport (809), Northwestern Barrel (773) and Findett Corp. (753).
- **AR index PDFs (8,895).** Each Administrative Record has an "Index of Documents" PDF that SEMSPUB keeps out of the collection's main document list. Before this scrape we had about 4,800 of them, picked up from cumulis pages.

### 2. Specialty sites (13)

Some sites' cumulis profile (`cumulis.epa.gov/supercpad/cursites/csitinfo.cfm?id=<SEMS ID>`) redirects to a custom EPA web area instead of the standard profile page. We checked all 38,430 SEMS IDs we know of, from the NPL lists and CERCLIS 2013, and crawled each web area we found:

| Site | Web area |
|---|---|
| Silver Bow Creek/Butte Area (MT) | epa.gov/butte |
| Colorado Smelter (CO) | epa.gov/co-smelter |
| Bonita Peak Mining District (CO) | epa.gov/bpmd |
| U.S. Smelter and Lead Refinery (IN) | (redirects off cumulis) |
| Lower Neponset River (MA) | epa.gov/neponsetriver |
| New Bedford Site (MA) | epa.gov/new-bedford-harbor |
| GE – Housatonic River (MA) | epa.gov/ge-housatonic |
| Smurfit-Stone Mill (MT) | epa.gov/smurfit |
| Hudson River PCBs (NY) | www3.epa.gov/hudson |
| J. H. Baxter (OR) | epa.gov/or/jh-baxter-wood-treating-facility-cleanup-investigation |
| San Jacinto River Waste Pits (TX) | epa.gov/tx/sjrwp |
| Upper Columbia River (WA) | epa.gov/columbiariver/upper-columbia-river-study-area |
| Wyckoff Co./Eagle Harbor (WA) | epa.gov/wyckoff-eagle-harbor |

Most links on these pages point back into SEMSPUB, and every collection they link to was already on the region lists. They added **52 documents** found in no SEMSPUB collection, mostly PDFs hosted on epa.gov, plus one on noaa.gov.

### 3. Updated master CSVs

In `/scratch3/workspace/ergezerm_wit_edu-superfund/master csv's/`:

| File | Before | After |
|---|---:|---:|
| `combined_master.csv` rows | 402,976 | **487,009** |
| … downloaded | 401,446 | **485,249** |
| … sites | 2,702 | **5,145** |
| `semspub_catalog_master.csv` | — | 485,913 (new: every document the new scrape found) |

What changed in `combined_master.csv`:

- A new `source` value, `semspub_catalog`, marks the 84,033 documents found only by the new scrape. The other sources are unchanged: cumulis 299,317, both cumulis and NPL 87,807, cerclis 12,988, npl 2,864.
- A new column, `in_semspub_catalog`, is `1` for every document SEMSPUB currently lists.
- The previous versions of all master CSVs are in `master csv's/backup_20261125/`.

## How the scrapes compare

- **The new scrape covers almost all of the old one.** Only **53** SEMSPUB documents in the old combined master aren't in the new scrape. They have probably been removed from their collections since we first scraped them, and all of them were already downloaded, so nothing was lost.
- **CERCLIS overlaps a lot.** Without the CERCLIS scrape, the new scrape would have added 97,022 documents instead of 84,034. So CERCLIS had already found about 13,000 of the documents it turns up.
- **Region-list counts aren't exact.** The document counts on SEMSPUB's region lists come to 612,427, and the collection data contains 612,431 listings, counting the index PDFs. The 485,861 unique documents are lower because many documents appear in more than one collection.

## Known gaps and failures

- **235 documents could not be downloaded**, all for reasons on EPA's side:
  - 228 SEMSPUB links redirect to SEMSPUB's error page (`errorpage.jsf`) instead of the document. The October downloads had about 800 of these, and retries have never recovered any.
  - 7 return an EPA error page, including one noaa.gov link.
  - These rows have `Downloaded = 0` in `semspub_catalog/pdf_key/semspub_new_master.csv`.
- **1 index list is unavailable.** Collection `06/SC32118` (Fourth Street Abandoned Refinery, 3 documents) returns "Document Not Found" for its index list. Its documents themselves were read.
- **269 collections are empty.** SEMSPUB lists them with no documents.
- **SEMSPUB data problems the scraper works around:**
  - Collection names containing a control character (`&#26;`) don't match between the region list and the collection data.
  - One collection name contains unescaped quotes, which breaks its data (`05/SC70014`).
  - Both are handled in the code.
- **Site IDs:** the profile pages only accept 7-digit SEMS IDs, not EPA IDs. A site that is in neither the NPL lists nor CERCLIS 2013 couldn't be checked for a specialty web area.

## Where everything is

| What | Where |
|---|---|
| Scraper | `npl-state-scraper/semspub_catalog_scrape.py` (steps: `catalog`, `documents`, `indexes`, `specialty`, `compare`, `download-key`, `all`; each step picks up where it stopped) |
| SLURM job script | `npl-state-scraper/run_semspub_catalog_scrape.slurm` |
| Master builder | `npl-state-scraper/build_master_csvs.py --include-cerclis --include-semspub-catalog` |
| Scrape output | `/scratch3/workspace/ergezerm_wit_edu-superfund/semspub_catalog/`: `collections.csv`, `collection_docs.csv`, `index_docs.csv`, `specialty_sites.csv`, `specialty_links.csv`, `new_documents.csv`, `comparison_summary.txt` |
| New PDFs | `semspub_catalog/pdfs/<State>/<EPA ID>/`. Documents with no site are under `R_<region>/<collection>/`, and specialty web-area PDFs are under `R_web/` |
| Download key | `semspub_catalog/pdf_key/semspub_new_master.csv` |
| Backups | `master csv's/backup_20261125/`, plus `*.bak_20261125` copies of the changed scripts |

### Running it again

To refresh against a newer SEMSPUB, run these from `npl-state-scraper/`, in order:

```bash
sbatch run_semspub_catalog_scrape.slurm all --workers 4      # about 2.5 h; the specialty check takes ~4 h more on a fresh output folder
sbatch run_npl_pdf_download.slurm --output-dir /scratch3/workspace/ergezerm_wit_edu-superfund/semspub_catalog \
       --master-name semspub_new_master.csv \
       --reuse-from "/scratch3/workspace/ergezerm_wit_edu-superfund/master csv's/combined_master.csv"
sbatch run_build_master_csvs.slurm --include-cerclis --include-semspub-catalog
```

Quote any path containing `master csv's`: the space breaks unquoted shell arguments. For a full refresh, start a new `--output-dir`, or delete `collections.csv` and the `done_*.txt` files in the old one. Otherwise each step skips what it has already done.
