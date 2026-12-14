# Condensing comparison test, 10/5/26: PyMuPDF vs pypdf (+ PyMuPDF with table detection)

**Site:** ILD981000417, SOUTHEAST ROCKFORD GROUND WATER CONTAMINATION
**Run date:** 2026-10-05 | **Documents:** 123 of 123 PDFs | 23,460 pages | 1,803.9 MB
**Versions:** PyMuPDF 1.28.2, pypdf 6.19.0
**Compute:** parallel pipeline, SLURM array of 8 tasks x 4 CPUs (job 65284004) + merge job 65284005

**Condensers:**
- **PyMuPDF**: `page.get_text()`, the default plain-text mode.
- **pypdf**: `page.extract_text()`, the default mode.
- **PyMuPDF + tables**: PyMuPDF text blocks outside tables, plus each table detected with `page.find_tables()` written as `cell | cell | cell` rows, all in reading order.

### About this test

"Condensing" here means turning each PDF into plain text that the RAG pipeline can split into chunks, embed and search. The PDFs for this site hold the text a model needs, but also scanned images, photos, fonts and layout data that a language model cannot use directly. A condenser strips the file down to its text. A good one is fast enough to run over the whole Superfund corpus, gets the words right, keeps tables and figure references usable, and makes the data much smaller.

Each condenser was graded from 0 to 10 on four criteria: speed, accuracy, graph and dataset quality, and size reduction. The overall score is the plain average of the four, so each criterion counts for 25%. All three condensers ran on exactly the same 123 PDFs, on the same cluster nodes, with every PDF loaded into memory first so that disk speed could not favour one tool.

## Verdict

**PyMuPDF ranks first overall:** PyMuPDF 8.6, PyMuPDF + tables 6.6, pypdf 6.5 (out of 10).

**Total condensing time:** PyMuPDF 1 min 23 s, pypdf 33 min 27 s, PyMuPDF + tables 55 min 17 s. PyMuPDF was fastest.
The plain PyMuPDF and pypdf text agreed 98.6% at the token level (mean per document), so the core content is largely the same. The differences are in the details below.

| Criterion | PyMuPDF | pypdf | PyMuPDF + tables | Winner |
|---|---:|---:|---:|---|
| Speed | 10.0 | 0.4 | 0.3 | PyMuPDF |
| Accuracy | 6.9 | 6.8 | 6.8 | PyMuPDF |
| Graph & dataset quality | 7.8 | 8.9 | 9.5 | PyMuPDF + tables |
| Size reduction | 9.8 | 9.8 | 9.8 | tie (PyMuPDF, pypdf, PyMuPDF + tables) |
| **Overall** | 8.6 | 6.5 | 6.6 | PyMuPDF |

![Scorecard](charts/6_scorecard.png)

**PyMuPDF comes out on top mainly because it is so much faster.** It condensed the whole site in 1 min 23 s of CPU time, against 33 min 27 s for pypdf and 55 min 17 s for PyMuPDF + tables. On the text itself the tools are very close: accuracy scores sit within 0.1 points of each other, and plain PyMuPDF and pypdf agree on 98.6% of their words.

The real difference between them is **tables**. Plain PyMuPDF captures table contents but splits each cell onto its own line, so only 3.0% of table rows stay readable. pypdf follows the visual lines of the page and keeps 75.2% of rows together. PyMuPDF + tables rebuilds every detected table as rows, at the cost of being the slowest of the three. Speed carries a quarter of the overall score. With speed set aside, the ranking would be PyMuPDF + tables 8.7, pypdf 8.5, PyMuPDF 8.2. **The right choice therefore depends on whether table structure matters for the questions the RAG system needs to answer.**

## How the condensed output compares to the original documents

The 123 original PDFs total 1,804 MB. After condensing, the text is about 35 MB, so **only about 1.9% of the original file size is text**. The rest is mostly images plus fonts and layout data: the PDFs contain 88,875 embedded images across 17,975 of their 23,460 pages, including scanned pages, photos, maps and logos. These are all discarded by every condenser.

The most important gap is the **2,931 pages (12.5%) that have no text layer at all**. They are pictures of paper, usually older scanned reports, letters and hand-filled forms. A text condenser cannot read a picture, so these pages come out empty from all three tools. 7 documents are more than half scanned and are largely missing from the condensed dataset. No choice between these three condensers changes this. Recovering those pages needs an OCR (optical character recognition) step.

| | Original PDFs | PyMuPDF | pypdf | PyMuPDF + tables |
|---|---:|---:|---:|---:|
| Total size | 1,803.9 MB | 34.6 MB | 35.7 MB | 35.9 MB |
| Size reduction | n/a | 98.08% (52x) | 98.02% (50x) | 98.01% (50x) |
| Pages | 23,460 | 20,528 with text | 20,493 with text | 20,521 with text |
| Pages with no text layer (scanned/image-only) | 2,931 (12.5%) | lost | lost | lost |
| Embedded images | 88,875 on 17,975 pages | not kept | not kept | not kept |
| Pages with vector graphics/charts | 7,806 | labels only | labels only | labels only |
| Tables detected | 3,101 | 96.2% cells, 3.0% rows intact | 94.5% cells, 75.2% rows intact | 100.0% cells, 100.0% rows intact |

**What is lost compared to the originals:**
- **Scanned pages.** 2,931 pages have no text layer. None of the condensers does OCR, so all return nothing for these pages. 7 documents are mostly scanned (more than half their pages): 052002798, 052002861, 052002918, 05303050, 05326189, 05979074, 05980250. Recovering them needs an OCR step (e.g. Tesseract or Docling OCR).
- **Images and charts.** Pictures are dropped. For vector charts, only the text labels survive.
- **Layout.** All three output plain text. Table structure survives only to the degree shown under "rows kept on one line".

![Size](charts/3_size.png)

## Criterion 1: Speed

![Speed](charts/1_speed.png)
![Per-document time](charts/2_time_per_document.png)

All condensers were timed on the same node and the same PDF, from bytes already in memory (no disk I/O). The run order rotated per document.
Timing includes opening the PDF and extracting every page.

Plain PyMuPDF processed about **282 pages per second**, against 11.7 for pypdf and 7.1 for PyMuPDF + tables. For a typical document (22 pages), that is 0.05 s vs 0.45 s vs 1.4 s. That gap is small for one file but large for big ones. The slowest single document took 17.3 s with PyMuPDF, 8 min 48 s with pypdf and 18 min 54 s with PyMuPDF + tables.

PyMuPDF is fast because it wraps MuPDF, a PDF engine written in C. pypdf is written entirely in Python, which makes it easy to install but much slower. PyMuPDF + tables is slow for a different reason: before reading each page, it analyses the page's lines and text positions to find tables. That cost is concentrated in large, table-heavy documents; its five slowest documents account for 65.4% of its total time.

**Scaled up to the full ~1.9 TB Superfund corpus** at this site's rate, condensing would take roughly 24 CPU-hours with PyMuPDF, 587 with pypdf and 971 with PyMuPDF + tables. Spread across 100 cores, that is about 0.2 h, 6 h and 10 h. These are rough estimates from one site, because document mix varies between sites.

## Criterion 2: Accuracy

There is no hand-checked "correct" text for these documents, so accuracy cannot be measured directly. Instead, the report looks for the typical ways text extraction goes wrong: pages that should have text but come out empty, words run together because spaces were lost, words broken into single letters, and characters the tool could not decode, which show up as symbols or codes. It also checks how closely the tools agree with each other. When two independent engines produce the same words, those words are very likely right.

By these measures the three are nearly tied. All three capture text from essentially every page that has a text layer, and PyMuPDF and pypdf agree on 98.6% of their words. The clearest difference is unreadable characters. pypdf produces about 2x as many as PyMuPDF (33 vs 16 per 10,000 characters). It is concentrated in pages with unusual embedded fonts, where pypdf outputs raw font codes instead of letters and PyMuPDF usually still decodes the words (see the spot-check pages below). pypdf also runs words together more often, although both rates are very low.

Accuracy scores of about 7 out of 10 do not mean 30% of the text is wrong. The score includes a "real-looking words" check (around 79% for all tools) that also counts sample IDs, chemical abbreviations, units and lab qualifiers as non-words. The "letters split apart" rate (around 12%) is inflated the same way, by single-letter qualifiers such as U and J in lab tables. These affect all three tools equally, so **compare the scores to each other rather than reading them as absolute grades**.

**How accuracy was measured:**
1. **Coverage:** the share of pages with a text layer that produced text.
2. **Intrinsic text quality:** word-like tokens, merged words (missing spaces), letter-spaced words, and undecodable characters.
3. **Cross-agreement:** token F1 between plain PyMuPDF and pypdf, mean 98.6%. The lowest-agreeing pages are listed below for manual review.

Accuracy score = coverage × word-like × (1 − garbage) × (1 − merged) × (1 − split), times 10.

![Accuracy](charts/4_accuracy.png)

### Lowest-agreement pages (spot-check these)

The pages below are where PyMuPDF and pypdf disagreed most. They show the failure modes behind the numbers above: pypdf emitting raw font codes (`/c43/c6c...`) where PyMuPDF decoded the words, pypdf placing one letter per line, and pages where the PDF's own font data is broken so both tools produce symbols. Reading a few of these is the quickest way to judge accuracy for yourself.

**05979074**, page 259 (F1 0.001):

- PyMuPDF: `Client Name: ⏎ Report #: ⏎ 513761 ⏎ PDC Laboratories ⏎ Lab Definitions ⏎ Continuing Calibration Check Standard (CCC) / Continuing Calibration Verification (CCV) / Initial Calibration Verification  ⏎ Standard (ICV`
- pypdf: `/c43/c6c/c69/c65 /c6e/c74/c20/c4e/c61/c6d/c65/c3a /c52/c65/c70/c6f/c72/c74/c20/c23/c3a/c35/c31/c33/c37/c36/c31/c50/c44/c43/c20/c4c /c61/c62/c6f/c72/c61/c74/c6f/c72/c69/c65/c73 ⏎ /c4c/c61 /c62/c20/c44/c6`

**05979073**, page 1511 (F1 0.011):

- PyMuPDF: `3 ⏎ loose with the system. ⏎ The outlet piping if connected to a stack or vent ⏎ should be designed to prevent the introduction of ⏎ water or debris into the adsorber piping. ⏎ Discharge ⏎ piping should be sized `
- pypdf: `3 ⏎ l ⏎ o ⏎ o ⏎ s ⏎ e ⏎ w ⏎ i ⏎ t ⏎ h ⏎ t ⏎ h ⏎ e ⏎ s ⏎ y ⏎ s ⏎ t ⏎ e ⏎ m ⏎ . ⏎ T ⏎ h ⏎ e ⏎ o ⏎ u ⏎ t ⏎ l ⏎ e ⏎ t ⏎ p ⏎ i ⏎ p ⏎ i ⏎ n ⏎ g ⏎ i ⏎ f ⏎ c ⏎ o ⏎ n ⏎ n ⏎ e ⏎ c ⏎ t ⏎ e ⏎ d ⏎ t ⏎ o ⏎ a ⏎ s ⏎ t ⏎ a ⏎ c ⏎ k ⏎ o ⏎ r ⏎ v ⏎ e ⏎ n ⏎ t ⏎ s ⏎ h ⏎ o ⏎ u ⏎ l ⏎ d ⏎ b ⏎ e ⏎ d ⏎ e ⏎ s ⏎ i ⏎ g ⏎ n ⏎ e ⏎ d ⏎ t ⏎ o ⏎ p ⏎ r ⏎ e ⏎ v ⏎ e ⏎ n ⏎ t ⏎ t ⏎ h ⏎ e ⏎ i ⏎ n ⏎ t ⏎ r ⏎ o ⏎ d ⏎ u ⏎ c ⏎ t ⏎ i ⏎ o ⏎ n ⏎ `

**05984569**, page 2679 (F1 0.014):

- PyMuPDF: `<<< ⏎  ⏎ 	 ⏎  ⏎ "%(<."-:6+%"-< "&+40.< ⏎ 3,/7)' ⏎ <	< ⏎  ⏎ < ⏎  ⏎ #73,9 ⏎ <!#7)3< ⏎ 3)2#3)'<85,/* ⏎ < < <$;<< ⏎ 8331*#7)<85`
- pypdf: `/c1a/c1c/c10/c1a/c0b/c1c/c0b/c1f/c13/c18/c17/c3c/c0d/c10/c17/c0e/c12/c3c/c1d/c12/c10/c10/c1f/c3c ⏎ /c05/c02/c01/c02/c01/c04/c03/c06 ⏎ /c07/c11/c19/c09/c14/c12/c11/c0f/c07/c11/c18/c01/c0c/c1b/c16/c05/c0a/c`

## Criterion 3: Graph and dataset quality

Superfund documents are full of tables: sampling results, contaminant concentrations, cleanup standards and well logs. Many of the questions the RAG system will be asked live in those tables. When a table is condensed, two things matter: whether its numbers survive, and whether each number stays next to what it belongs to.

**All three condensers keep the numbers.** Table cell capture is 94.5% or higher for all three. **Keeping rows together is where they differ.** In a row such as `Tetrachloroethene | 60 | 740 | 540`, the chemical name and its values stay together, so a model can tell which number belongs to which chemical. Plain PyMuPDF writes each of those values on a separate line, so only 3.0% of rows survive intact, and the model sees a column of loose numbers with no link to the chemical. pypdf keeps 75.2% of rows on one line, and PyMuPDF + tables keeps all of them as clean `|`-separated rows. Note that PyMuPDF + tables uses the same table detector that defines the reference here, so its 100% is partly by design. Spot checks of its output confirm the rows are genuinely readable.

Figure and table captions ("Figure 3", "Table 2-1") were found at similar rates by all three. On dataset quality, around 40% of lines in every output are repeated headers and footers (for example running page headers and document IDs). This is a property of the documents, not the condensers. Stripping these lines before chunking would cut noise in the RAG index whichever condenser is used.

**How it was measured.** Tables were located in the original PDFs from their geometry (PyMuPDF `find_tables`, 3,101 tables).
- *Cell recall:* each table's cells were checked for in each condenser's text for that page.
- *Row integrity:* whether a whole row's cells appear on one line, in order. This is what keeps a table readable once condensed.
- *Caption recall:* the share of all "Figure N / Table N / Map N" references found by either tool that this tool found.

Caveats: cell strings come from the same PDF text layer, so PyMuPDF has a small home advantage on character decoding. **PyMuPDF + tables uses the same `find_tables` detector as this reference, so its cell recall and row integrity are near-perfect partly by construction.** Its real advantage is that tables come out as readable rows; spot-check a few files in `pymupdf_tables/text/` to confirm. Its real cost is speed.

**Dataset quality** = average of: documents processed without error, coverage, (1 − 10 × garbage), and (1 − repeated boilerplate lines).
Each condenser also produced a page-level JSONL dataset ready for chunking/RAG: PyMuPDF 20,786 pages, pypdf 20,756 pages, PyMuPDF + tables 20,786 pages.

![Graph and table preservation](charts/5_graph_tables.png)

## Criterion 4: Size reduction

All three condensers shrink the site from 1,804 MB to about 35 MB, roughly **52 times smaller**. The differences between them are under 1 MB and do not matter in practice. The reduction comes from discarding images and PDF formatting, which every condenser does equally. A smaller output is only better when nothing useful was lost, so this score should be read alongside accuracy and coverage.

## All metrics

This table lists every measurement behind the scores. Each row says what is measured and which direction is better, and the best result is in bold. The same table is saved as `metrics_comparison.csv` for use in Excel, and per-document versions are in each condenser's `metrics.csv`.

**Bold** = best value for that row. Arrows show which direction is better.

| Metric | What it measures | Better | PyMuPDF | pypdf | PyMuPDF + tables |
|---|---|:-:|---:|---:|---:|
| **Speed** | | | | | |
| Total time for all documents | CPU time to condense every PDF | ↓ lower | **1 min 23 s** | 33 min 27 s | 55 min 17 s |
| Pages per second | Throughput | ↑ higher | **282.4** | 11.7 | 7.1 |
| Typical document | Median time per PDF | ↓ lower | **0.05 s** | 0.45 s | 1.4 s |
| Slowest document | Longest single PDF | ↓ lower | **17.3 s** | 8 min 48 s | 18 min 54 s |
| Failed documents | Errors + timeouts | ↓ lower | 0 | 0 | 0 |
| **Accuracy** | | | | | |
| Pages captured | Pages with a text layer that produced text | ↑ higher | **100.0%** | 99.8% | **100.0%** |
| Real-looking words | Share of words that look like normal words | ↑ higher | **78.7%** | 78.1% | 78.0% |
| Words run together | Missing spaces (words over 25 letters), per 10,000 words | ↓ lower | **0.1 per 10,000** | 2.1 per 10,000 | **0.1 per 10,000** |
| Letters split apart | Stray single letters (e.g. 'l o o s e') | ↓ lower | **11.8%** | 12.6% | 12.3% |
| Unreadable characters | Undecodable glyphs / symbols, per 10,000 characters | ↓ lower | 16 per 10,000 | 33 per 10,000 | **14 per 10,000** |
| **Graph & dataset quality** | | | | | |
| Table cells captured | Cells of detected tables found on the right page | ↑ higher | 96.2% (252,728 of 262,804) | 94.5% (248,416 of 262,804) | **100.0% (262,804 of 262,804)** |
| Table rows kept readable | Whole row on one line, in order | ↑ higher | 3.0% (975 of 32,221) | 75.2% (24,216 of 32,221) | **100.0% (32,221 of 32,221)** |
| Figure/table captions found | Out of all captions any condenser found | ↑ higher | 97.2% (668 of 687) | 93.6% (643 of 687) | **98.4% (676 of 687)** |
| Repeated header/footer lines | Boilerplate that adds noise to RAG | ↓ lower | 39.8% | 38.9% | **38.1%** |
| Words extracted | Total words in the output |  | 4.10 million | 4.23 million | 4.13 million |
| **Size reduction** | | | | | |
| Condensed size | Total size of the text output | ↓ lower | **34.6 MB** | 35.7 MB | 35.9 MB |
| Size reduction | Compared to the original PDFs | ↑ higher | **98.1% smaller (52x)** | 98.0% smaller (50x) | 98.0% smaller (50x) |

## Recommendation

**For condensing the full corpus, use plain PyMuPDF.** It is the fastest by more than an order of magnitude, its text quality matches or beats pypdf on every measure, and it decodes difficult fonts more reliably. Its one weakness is table layout. **Where table contents matter**, for example for questions about sampling results or concentrations, PyMuPDF + tables produces clearly better output. However, it is too slow to run blindly on everything. A practical middle ground is to run plain PyMuPDF first and apply table detection only to pages that look tabular (many short numeric lines), keeping most of the table quality at a fraction of the cost. pypdf is only worth keeping as a fallback where a compiled library cannot be installed.

**The biggest improvement available is not a better text condenser, it is OCR.** 12.5% of this site's pages are scanned images that none of these tools can read.

**In short:**

- **Highest overall score:** PyMuPDF.
- **Speed matters most (bulk condensing of the full 1.9 TB corpus):** plain PyMuPDF (282 pages/s).
- **Tables matter (RAG questions about sampling results, concentrations):** PyMuPDF + tables (7 pages/s), 40x slower than plain PyMuPDF and 1.7x slower than pypdf. Its 100% table scores are partly by construction (see Criterion 3). A cheaper middle ground is to run table detection only on pages where plain PyMuPDF output looks tabular.
- **pypdf:** only as a pure-Python fallback where a compiled dependency can't be installed.

For this site, the larger quality gain would come from adding OCR for the 2,931 image-only pages rather than from switching text extractors.

## Files

| Path | Contents |
|---|---|
| `SUMMARY.html` | this report as a web page (open in any browser) |
| `SUMMARY.md` | this report (Markdown) |
| `metrics_comparison.csv` | the All metrics table above, ready for Excel |
| `pymupdf/`, `pypdf/`, `pymupdf_tables/` | each condenser's `RESULTS.md`, `metrics.csv` (readable; `metrics_raw.csv` has exact values), page dataset `.jsonl`, and `text/` (one `.txt` per PDF) |
| `original/inventory.csv` | per-PDF structure of the original documents (pages, images, tables, text layer, agreement) |
| `charts/` | comparison graphs (PNG) |
| `scripts/`, `logs/` | code, SLURM job files, and job logs to reproduce this run |
