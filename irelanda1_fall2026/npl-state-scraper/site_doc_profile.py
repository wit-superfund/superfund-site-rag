#!/usr/bin/env python3
"""
site_doc_profile.py - per-site breakdown of what each site's documents are.

For every site (EPA ID) in combined_master.csv this classifies each document
by its title into a document type (ROD, Five-Year Review, RI/FS, letters,
public comments, sampling data, ...), joins in date/page counts from
semspub_catalog_master.csv, and writes one Markdown summary per site plus an
index and CSVs.

Main entry points (importable):
    classify_title(title, found_via="") -> category name
    analyze_site(docs)                  -> profile dict for one site
    render_site_md(profile)             -> Markdown string for one site

Usage (run through SLURM, see run_site_doc_profile.slurm):
    python site_doc_profile.py --out <dir>                    # all sites
    python site_doc_profile.py --out <dir> --sites MTD093291656,IDD048340921
    python site_doc_profile.py --out <dir> --states MT,ID --limit 20

Outputs in --out:
    sites/<STATE>/<EPA ID>.md     one summary per site
    INDEX.md                      all sites + overall type distribution
    site_doc_type_counts.csv      one row per site, one column per type
    document_types.csv            one row per document with its type
Standard library only.
"""

import argparse
import csv
import os
import re
import statistics
import sys
from collections import Counter, defaultdict
from datetime import datetime

csv.field_size_limit(sys.maxsize)

WORKSPACE = "/scratch3/workspace/ergezerm_wit_edu-superfund"
DEFAULT_MASTER = os.path.join(WORKSPACE, "master csv's", "combined_master.csv")
DEFAULT_CATALOG = os.path.join(WORKSPACE, "master csv's", "semspub_catalog_master.csv")

# --------------------------------------------------------------------------
# Document type rules. Order matters: the first matching rule wins.
# Acronyms are wrapped in (?-i:...) so they only match in upper case
# (e.g. "ROD" but not "rod"). Bare state-like acronyms (PA, RI, RD, RA) are
# avoided because titles are often all caps and include state names/roads.
# --------------------------------------------------------------------------
GROUPS = {
    "Decision documents": [
        "Record of Decision", "ROD Amendment", "Explanation of Significant Differences",
        "Proposed Plan", "Five-Year Review", "Action Memo / Removal",
    ],
    "Investigation & study": [
        "Remedial Investigation / Feasibility Study", "Risk Assessment",
        "Health (ATSDR / public health)", "Site Assessment & NPL Listing",
        "Work Plans / QA / Sampling Plans", "Sampling & Lab Data",
    ],
    "Cleanup implementation": [
        "Remedial Design / Remedial Action", "O&M / Monitoring / Progress Reports",
    ],
    "Enforcement & legal": ["Enforcement / Legal / Agreements"],
    "Community & public": [
        "Public Comments", "Responsiveness Summary", "Community Involvement / Notices",
    ],
    "Correspondence": ["Correspondence (letters, memos, email)"],
    "Administrative & reference": [
        "Administrative Record Index", "Maps / Figures / Photos", "Data Files / Electronic Media",
        "Guidance / Policy", "Financial / Contracts",
    ],
    "Other": ["Other Technical Report", "Unclassified"],
}
CATEGORY_GROUP = {c: g for g, cats in GROUPS.items() for c in cats}
CATEGORIES = [c for cats in GROUPS.values() for c in cats]

# Title starts with a document form -> that form wins over its subject
# ("Letter regarding the Record of Decision" is a letter, not a ROD).
LEADING_RULES = [
    ("Community Involvement / Notices", r"^\W*(\S+\s+){0,6}?fact\s*sheet\b"),
    ("Community Involvement / Notices",
     r"^\W*(display\s+ads?|newspaper|press\s+release|news\s+release|frequently\s+asked|faqs?\b)"),
    ("Proposed Plan", r"^\W*(final\s+|draft\s+|amended\s+|revised\s+)?proposed\s+(remedial\s+action\s+|cleanup\s+)?plan"),
    ("Public Comments", r"^\W*(public\s+)?comments?\b"),
    ("Correspondence (letters, memos, email)",
     r"^\W*(letter|memo(randum)?|e-?mails?|correspondence|fax|telefax|transmittal|"
     r"note\s+to\s+(the\s+)?file|record\s+of\s+(communication|conversation)|"
     r"telephone|phone\s+(call|log|conversation)|re:)\b"),
]

CONTENT_RULES = [
    ("Administrative Record Index",
     r"(administrative\s+record|site\s+file|document)\s+(file\s+)?index|"
     r"^\W*index\b|\bindex\s+(to|of|for)\s+(the\s+)?(administrative|site|documents)|(?-i:\bAR\b)\s+index"),
    ("Responsiveness Summary",
     r"responsiveness\s+summar|responses?\s+to\s+(public\s+|the\s+)?comments"),
    ("Public Comments", r"\b(public\s+)?comments?\s+(on|regarding|re|concerning|from|submitted)\b|"
                        r"\bcomment\s+letter|\bpublic\s+comments?\b"),
    ("Five-Year Review", r"\b(five|5)[\s-]*year\s+review|(?-i:\bFYR\b)"),
    ("ROD Amendment",
     r"record\s+of\s+decisi?on\s+amendment|(?-i:\bROD\b)\s+amendment|amended\s+record\s+of\s+decision|"
     r"amendment\s+(no\.?\s*\d+\s+)?to\s+the\s+record\s+of\s+decision"),
    ("Record of Decision", r"record\s+of\s+decisi?on|(?-i:\bROD\b)"),
    ("Explanation of Significant Differences",
     r"explanation\s+of\s+significant\s+differences?|(?-i:\bESD\b)"),
    ("Proposed Plan", r"proposed\s+(remedial\s+action\s+|cleanup\s+)?plan"),
    ("Action Memo / Removal",
     r"action\s+memo|removal\s+(action|site\s+evaluation|assessment)|(?-i:\bEE/CA\b)|"
     r"engineering\s+evaluation\s*/?\s*cost\s+analysis|time[\s-]critical|(?-i:\bPOLREP)|"
     r"pollution\s+report|emergency\s+response"),
    ("Health (ATSDR / public health)",
     r"(?-i:\bATSDR\b)|health\s+(assessment|consultation|study|survey|statistics)|"
     r"public\s+health|exposure\s+investigation|cancer|blood\s+lead|biomonitoring|morbidity|mortality|"
     r"health\s+effects|epidemiolog|toxprofiles|toxicological\s+profile"),
    ("Risk Assessment",
     r"risk\s+assessment|(?-i:\b(HHRA|BHHRA|SLERA|BERA)\b)|ecological\s+risk|human\s+health\s+risk|"
     r"toxicolog|risk\s+evaluation|toxicity\s+values?|toxvalue|screening\s+levels?|"
     r"remediation\s+goals?|cleanup\s+levels?|(?-i:\bPRGs?\b)"),
    ("Remedial Investigation / Feasibility Study",
     r"remedial\s+investigation|feasibility\s+stud|(?-i:\bRI\s*/\s*FS\b)|(?-i:\bRI\b)\s+report|"
     r"(?-i:\bFS\b)\s+report|focused\s+feasibility|(?-i:\bFFS\b)"),
    ("Site Assessment & NPL Listing",
     r"preliminary\s+assessment|site\s+inspection|site\s+investigation|(?-i:\bPA\s*/\s*SI\b)|"
     r"(?-i:\b(SI|ESI)\b)\s+(report|sampling|data|narrative)|(?-i:\bHRS\b)|hazard\s+ranking|"
     r"(final|proposed|propose|listing\s+on|addition\s+to|deletion\s+from|delete\s+.*from)\s+(the\s+)?"
     r"(national\s+priorities\s+list|(?-i:\bNPL\b))|(?-i:\bNPL\b)\s+(site\s+)?(listing|deletion|partial\s+deletion|"
     r"proposal|rule|update|narrative|package|characterization)|"
     r"federal\s+register|documentation\s+record|notice\s+of\s+(intent\s+to\s+)?delet|"
     r"partial\s+deletion|site\s+reassessment|integrated\s+assessment|site\s+listing"),
    ("Remedial Design / Remedial Action",
     r"remedial\s+design|remedial\s+action|(?-i:\bRD\s*/\s*RA\b)|construction|completion\s+report|"
     r"close[\s-]?out|treatability|pilot\s+(study|test)|design\s+(report|analysis|criteria)|"
     r"basis\s+of\s+design|specifications|(\d+|pre|intermediate|pre-final|final)\s*%?\s*design|"
     r"institutional\s+control|ready\s+for\s+(anticipated|reuse)|completion\s+form|excavation|"
     r"repository|cap\s+(design|construction)"),
    ("O&M / Monitoring / Progress Reports",
     r"operation(s)?\s+(and|&)\s+maintenance|(?-i:\bO\s*&\s*M\b)|monitoring\s+(report|data|results|program)|"
     r"long[\s-]term\s+monitoring|(?-i:\bLTM\b)|(annual|quarterly|semi[\s-]?annual|monthly|weekly)\s+"
     r"(report|summary|monitoring|progress|status)|progress\s+report|status\s+report|operations\s+report|inspection|"
     r"(annual|quarterly)\s+(groundwater|ground\s+water|sampling|data)"),
    ("Work Plans / QA / Sampling Plans",
     r"work\s*plan|sampling\s+((and|&)\s+analysis\s+)?plan|sampling\s+protocol|quality\s+management\s+plan|"
     r"(?-i:\bQMP\b)|field\s+sampling\s+plan|(?-i:\b(SAP|FSP|QAPP|HASP|SOW)\b)|"
     r"quality\s+assurance|health\s+and\s+safety\s+plan|scope\s+of\s+work|statement\s+of\s+work"),
    ("Sampling & Lab Data",
     r"analytical|anaylt|laborator|lab\s+(data|results|report)|sampl(e|ing)\s+(data|results|event|summary|locations)|"
     r"data\s+(package|validation|summary|report|review|evaluation)|validation|chain\s+of\s+custody|"
     r"boring\s+logs?|well\s+logs?|soil\s+gas|test\s+(results|data)|\bresults\s+of\b|"
     r"(?-i:\b(CLP|TCLP|XRF)\b)"),
    ("Enforcement / Legal / Agreements",
     r"consent\s+decree|administrative\s+(order|settlement)|(?-i:\b(AOC|UAO|ASAOC|PRP|PRPs|FFA|IAG)\b)|"
     r"unilateral|settlement|special\s+notice|general\s+notice|potentially\s+responsible|"
     r"104\s*\(e\)|information\s+request|complaint|court|lawsuit|litigation|\bv\.\s|\bvs\.?\s|"
     r"stipulat|judgment|bankruptcy|cost\s+recovery|de\s+minimis|agreement|\border\b|docket|lien|"
     r"subpoena|enforcement|section\s+106|prospective\s+purchaser|comfort\s+letter|"
     r"request\s+for\s+information|consent\s+for\s+access|access\s+(agreement|request|to\s+property)|"
     r"(?-i:\bDOJ\b)|department\s+of\s+justice|title\s+records|easement|deed|attorney|\bpermit\b|water\s+rights"),
    ("Community Involvement / Notices",
     r"fact\s*sheet|community\s+(involvement|relations|interview|advisory)|public\s+(meeting|notice|hearing|"
     r"availability)|newspaper|press\s+release|news\s+release|transcript|meeting\s+(minutes|summary|notes)|"
     r"(?-i:\b(CIP|TAG|CAG)\b)|technical\s+assistance\s+grant|mailing\s+list|open\s+house|flyer|newsletter|"
     r"advertisement|\bads?\b|\bnotice\b|announcement|\bupdate\b|presentation|\bnews\b|clipping|article|"
     r"pamphlet|brochure|outreach|q\s*&\s*as?\b|questions\s+and\s+answers|frequently\s+asked|meeting\s+schedule|agenda|video|\bvhs\b|poster|"
     r"town\s+meeting|community\s+meeting|workshop"),
    ("Correspondence (letters, memos, email)",
     r"\bletters?\b|correspondence|memorand|\bmemo\b|e-?mails?\b|\bfax\b|transmittal|"
     r"telephone|record\s+of\s+communication|note\s+to\s+file"),
    ("Data Files / Electronic Media",
     r"\bdatabase\b|spreadsheet|\bexcel\b|\bgis\b|shape\s*files?|\bshp\b|\bzip\b|\bcd[\s-]?rom\b|"
     r"^\W*(cd|dvd)\b|\bon\s+(cd|dvd)\b|\bdatasets?\b|electronic\s+data|(?-i:\bEDD\b)|backup\s+file"),
    ("Maps / Figures / Photos",
     r"\bmaps?\b|\bfigures?\b|photo|aerial|drawings?\b|\bplates?\b|diagram|site\s+plan|\bsheets?\s+\d|"
     r"cross[\s-]section|\bimages?\b"),
    ("Guidance / Policy",
     r"guidance|directive|(?-i:\bOSWER\b)|policy|handbook|manual|fact\s+book|technical\s+bulletin|"
     r"\bprimer\b|framework|calculator|methods?\s+for\s+(measuring|determining|analysis)|"
     r"^\W*publication\b|recommendations\s+for|technical\s+(fact\s+sheet|guide)"),
    ("Financial / Contracts",
     r"invoice|\bcosts?\b|budget|contract|funding|cooperative\s+agreement|\bgrant\b|payment|financial|"
     r"interagency|(?-i:\bIAG\b)|accounting|special\s+account|pay\s+period|timesheet|travel|"
     r"severity\s+authorization|sight\s+draft|purchase"),
    ("Other Technical Report",
     r"\breport\b|\bstudy\b|investigation|evaluation|assessment|technical\s+memo|(?-i:\bTM\b)|"
     r"survey|analysis|characterization|inventory|summary|plan\b|environmental\s+impact\s+statement|"
     r"compilation|(?-i:\b(EIS|EA)\b)"),
]

_LEADING = [(c, re.compile(p, re.I)) for c, p in LEADING_RULES]
_CONTENT = [(c, re.compile(p, re.I)) for c, p in CONTENT_RULES]

DECISION_TYPES = [
    "Record of Decision", "ROD Amendment", "Explanation of Significant Differences",
    "Proposed Plan", "Five-Year Review", "Action Memo / Removal",
]


def classify_title(title, found_via=""):
    """Return the document type for one document title."""
    if "index" in (found_via or "").lower():
        return "Administrative Record Index"
    t = " ".join((title or "").split())
    if not t:
        return "Unclassified"
    for cat, rx in _LEADING:
        if rx.search(t):
            return cat
    for cat, rx in _CONTENT:
        if rx.search(t):
            return cat
    return "Unclassified"


# --------------------------------------------------------------------------
# Field parsing
# --------------------------------------------------------------------------
def parse_date(s):
    s = (s or "").strip()
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%m/%d/%y", "%Y"):
        try:
            d = datetime.strptime(s, fmt)
            if 1900 <= d.year <= 2100:
                return d
        except ValueError:
            pass
    return None


def parse_int(s):
    try:
        return int(str(s).replace(",", "").strip())
    except (ValueError, TypeError):
        return None


_SIZE_UNITS = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3}


def parse_size(s):
    m = re.match(r"\s*([\d.,]+)\s*([KMG]?B)\s*$", s or "", re.I)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", "")) * _SIZE_UNITS[m.group(2).upper()]
    except ValueError:
        return None


def fmt_bytes(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:,.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024


def pct(n, d):
    return f"{100.0 * n / d:.1f}%" if d else "-"


def md_escape(s, maxlen=140):
    s = " ".join((s or "").split()).replace("|", "\\|")
    return s if len(s) <= maxlen else s[: maxlen - 1] + "…"


# --------------------------------------------------------------------------
# Analysis
# --------------------------------------------------------------------------
def analyze_site(docs):
    """
    Build a profile for one site.

    docs: list of dicts with keys url, id, title, Site Name, EPA ID, State,
          Downloaded, source, and optionally date, pages, size, found_via,
          collection (from the SEMSPUB catalog). Each gets a 'doc_type' key.
    """
    first = docs[0]
    prof = {
        "epa_id": first.get("EPA ID", "") or "",
        "site_name": first.get("Site Name", "") or "",
        "state": first.get("State", "") or "",
        "site_url": first.get("Site URL", "") or "",
        "n_docs": len(docs),
    }
    by_type = defaultdict(list)
    for d in docs:
        d["doc_type"] = classify_title(d.get("title"), d.get("found_via"))
        d["_date"] = parse_date(d.get("date"))
        d["_pages"] = parse_int(d.get("pages"))
        d["_size"] = parse_size(d.get("size"))
        by_type[d["doc_type"]].append(d)

    prof["n_downloaded"] = sum(1 for d in docs if str(d.get("Downloaded", "")).strip() == "1")
    prof["sources"] = Counter((d.get("source") or "unknown") for d in docs)
    prof["collections"] = Counter(d["collection"] for d in docs if d.get("collection"))

    pages = [d["_pages"] for d in docs if d["_pages"] is not None]
    sizes = [d["_size"] for d in docs if d["_size"] is not None]
    dates = [d["_date"] for d in docs if d["_date"] is not None]
    prof["n_with_pages"] = len(pages)
    prof["total_pages"] = sum(pages)
    prof["median_pages"] = statistics.median(pages) if pages else None
    prof["total_size"] = sum(sizes)
    prof["n_dated"] = len(dates)
    prof["first_date"] = min(dates) if dates else None
    prof["last_date"] = max(dates) if dates else None

    rows = []
    for cat in CATEGORIES:
        lst = by_type.get(cat, [])
        if not lst:
            continue
        p = [d["_pages"] for d in lst if d["_pages"] is not None]
        ds = [d["_date"] for d in lst if d["_date"] is not None]
        rows.append({
            "type": cat, "group": CATEGORY_GROUP[cat], "count": len(lst),
            "pages": sum(p), "first": min(ds) if ds else None, "last": max(ds) if ds else None,
        })
    rows.sort(key=lambda r: -r["count"])
    prof["type_rows"] = rows
    prof["type_counts"] = {r["type"]: r["count"] for r in rows}

    grp = Counter()
    grp_pages = Counter()
    for r in rows:
        grp[r["group"]] += r["count"]
        grp_pages[r["group"]] += r["pages"]
    prof["group_counts"] = grp
    prof["group_pages"] = grp_pages

    # Decade x group
    dec = defaultdict(Counter)
    for d in docs:
        key = f"{d['_date'].year // 10 * 10}s" if d["_date"] else "Undated"
        dec[key][CATEGORY_GROUP[d["doc_type"]]] += 1
    prof["decades"] = dict(sorted(dec.items(), key=lambda kv: (kv[0] == "Undated", kv[0])))

    # Key decision documents, chronological
    key_docs = [d for t in DECISION_TYPES for d in by_type.get(t, [])]
    key_docs.sort(key=lambda d: (d["_date"] is None, d["_date"] or datetime.min))
    prof["key_docs"] = key_docs

    # Largest documents by page count
    prof["largest"] = sorted((d for d in docs if d["_pages"]), key=lambda d: -d["_pages"])[:10]

    # Unclassified titles to help tune rules
    prof["unclassified_sample"] = [d.get("title", "") for d in by_type.get("Unclassified", [])][:15]
    return prof


def summary_sentences(prof):
    n = prof["n_docs"]
    parts = []
    span = ""
    if prof["first_date"]:
        span = f", dated {prof['first_date'].year}–{prof['last_date'].year}"
    pg = f" totalling {prof['total_pages']:,} pages" if prof["total_pages"] else ""
    parts.append(f"{prof['site_name']} ({prof['epa_id']}, {prof['state']}) has **{n:,} documents**{pg}{span}.")

    top = [r for r in prof["type_rows"] if r["type"] != "Unclassified"][:3]
    if top:
        parts.append("The largest categories are " + ", ".join(
            f"{r['type'].lower()} ({pct(r['count'], n)})" for r in top) + ".")

    tc = prof["type_counts"]
    dec_bits = []
    for t, label in [("Record of Decision", "ROD"), ("ROD Amendment", "ROD amendment"),
                     ("Explanation of Significant Differences", "ESD"), ("Five-Year Review", "five-year review"),
                     ("Proposed Plan", "proposed plan"), ("Action Memo / Removal", "removal/action memo")]:
        c = tc.get(t, 0)
        if c:
            dec_bits.append(f"{c} {label}{'' if c == 1 else 's'}")
    if dec_bits:
        parts.append("Decision documents: " + ", ".join(dec_bits) + ".")
    else:
        parts.append("No RODs, ESDs, five-year reviews or proposed plans were identified from titles.")

    g = prof["group_counts"]
    comm = g.get("Community & public", 0)
    corr = g.get("Correspondence", 0)
    if comm or corr:
        parts.append(f"Correspondence makes up {pct(corr, n)} and community/public material {pct(comm, n)} of the file.")
    if prof["key_docs"]:
        dated = [d for d in prof["key_docs"] if d["_date"]]
        if dated:
            last = dated[-1]
            parts.append(f"Most recent decision document: {last['doc_type']} ({last['_date']:%Y-%m-%d}) — "
                         f"\"{md_escape(last.get('title'), 100)}\".")
    unc = tc.get("Unclassified", 0)
    if unc:
        parts.append(f"{pct(unc, n)} of titles could not be classified.")
    return " ".join(parts)


def render_site_md(prof):
    n = prof["n_docs"]
    L = []
    L.append(f"# {prof['site_name'] or prof['epa_id']} — document profile\n")
    meta = [f"**EPA ID:** {prof['epa_id']}", f"**State:** {prof['state']}"]
    if prof["site_url"]:
        url = prof["site_url"] if prof["site_url"].startswith("http") else "https://" + prof["site_url"]
        meta.append(f"**Site page:** {url}")
    L.append(" · ".join(meta) + "\n")
    L.append("## Summary\n")
    L.append(summary_sentences(prof) + "\n")

    L.append("## At a glance\n")
    L.append("| Measure | Value |\n|---|---|")
    L.append(f"| Documents | {n:,} |")
    L.append(f"| Downloaded | {prof['n_downloaded']:,} ({pct(prof['n_downloaded'], n)}) |")
    if prof["n_with_pages"]:
        L.append(f"| Total pages | {prof['total_pages']:,} (known for {prof['n_with_pages']:,} docs) |")
        L.append(f"| Median pages per doc | {prof['median_pages']:g} |")
    if prof["total_size"]:
        L.append(f"| Total size (catalog) | {fmt_bytes(prof['total_size'])} |")
    if prof["first_date"]:
        L.append(f"| Date range | {prof['first_date']:%Y-%m-%d} to {prof['last_date']:%Y-%m-%d} "
                 f"({prof['n_dated']:,} dated) |")
    L.append(f"| Sources | {', '.join(f'{k} {v:,}' for k, v in prof['sources'].most_common())} |")
    if prof["collections"]:
        L.append(f"| SEMSPUB collections | {', '.join(f'{k} ({v:,})' for k, v in prof['collections'].most_common(8))} |")
    L.append("")

    L.append("## Distribution by category group\n")
    L.append("| Group | Docs | % of docs | Pages | % of pages |\n|---|---:|---:|---:|---:|")
    tp = prof["total_pages"]
    for g, c in prof["group_counts"].most_common():
        p = prof["group_pages"][g]
        L.append(f"| {g} | {c:,} | {pct(c, n)} | {p:,} | {pct(p, tp) if tp else '-'} |")
    L.append("")

    L.append("## Distribution by document type\n")
    L.append("| Document type | Group | Docs | % | Pages | Date range |\n|---|---|---:|---:|---:|---|")
    for r in prof["type_rows"]:
        rng = ""
        if r["first"]:
            rng = f"{r['first'].year}" if r["first"].year == r["last"].year else f"{r['first'].year}–{r['last'].year}"
        L.append(f"| {r['type']} | {r['group']} | {r['count']:,} | {pct(r['count'], n)} | {r['pages']:,} | {rng} |")
    L.append("")

    if len(prof["decades"]) > 1 or "Undated" not in prof["decades"]:
        groups = [g for g in GROUPS if prof["group_counts"].get(g)]
        short = {g: g.split(" &")[0].split(" ")[0] for g in groups}
        L.append("## Documents by decade\n")
        L.append("| Decade | Total | " + " | ".join(short[g] for g in groups) + " |")
        L.append("|---|---:|" + "---:|" * len(groups))
        for dec, cnt in prof["decades"].items():
            L.append(f"| {dec} | {sum(cnt.values()):,} | " + " | ".join(str(cnt.get(g, 0)) for g in groups) + " |")
        L.append("\nColumn key: " + "; ".join(f"{short[g]} = {g}" for g in groups) + "\n")

    if prof["key_docs"]:
        L.append("## Key decision documents (chronological)\n")
        L.append("| Date | Type | Pages | ID | Title |\n|---|---|---:|---|---|")
        kd = prof["key_docs"]
        for d in kd[:60]:
            dt = f"{d['_date']:%Y-%m-%d}" if d["_date"] else "undated"
            L.append(f"| {dt} | {d['doc_type']} | {d['_pages'] or ''} | {d.get('id', '')} | {md_escape(d.get('title'))} |")
        if len(kd) > 60:
            L.append(f"\n_{len(kd) - 60} more decision documents not shown._")
        L.append("")

    if prof["largest"]:
        L.append("## Largest documents\n")
        L.append("| Pages | Type | Date | Title |\n|---:|---|---|---|")
        for d in prof["largest"]:
            dt = f"{d['_date']:%Y-%m-%d}" if d["_date"] else ""
            L.append(f"| {d['_pages']:,} | {d['doc_type']} | {dt} | {md_escape(d.get('title'))} |")
        L.append("")

    if prof["unclassified_sample"]:
        L.append("## Sample of unclassified titles\n")
        for t in prof["unclassified_sample"]:
            L.append(f"- {md_escape(t, 200) or '(no title)'}")
        L.append("")

    L.append(f"_Generated by site_doc_profile.py on {datetime.now():%Y-%m-%d}. "
             "Types are assigned from document titles by keyword rules, so treat counts as approximate._\n")
    return "\n".join(L)


# --------------------------------------------------------------------------
# Loading
# --------------------------------------------------------------------------
CATALOG_FIELDS = ("date", "pages", "size", "found_via", "collection")


def load_catalog(path):
    by_url, by_id = {}, {}
    if not path or not os.path.exists(path):
        print(f"[warn] catalog not found: {path}; dates/pages will be missing", file=sys.stderr)
        return by_url, by_id
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            rec = tuple(r.get(k, "") for k in CATALOG_FIELDS)
            if r.get("url"):
                by_url[norm_url(r["url"])] = rec
            if r.get("id"):
                by_id[r["id"].strip()] = rec
    return by_url, by_id


def norm_url(u):
    return re.sub(r"^https?://", "", (u or "").strip()).rstrip("/").lower()


def site_key(r):
    eid = (r.get("EPA ID") or "").strip()
    if eid:
        return eid
    name = re.sub(r"[^A-Za-z0-9]+", "_", (r.get("Site Name") or "UNKNOWN")).strip("_")[:60]
    return f"NOID_{name or 'UNKNOWN'}"


def load_sites(master, by_url, by_id, sites=None, states=None):
    groups = defaultdict(list)
    matched = 0
    with open(master, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if states and (r.get("State") or "").strip().upper() not in states:
                continue
            key = site_key(r)
            if sites and key not in sites:
                continue
            rec = by_url.get(norm_url(r.get("url"))) or by_id.get((r.get("id") or "").strip())
            if rec:
                matched += 1
                r.update(zip(CATALOG_FIELDS, rec))
            groups[key].append(r)
    return groups, matched


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def safe_name(s):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", s or "NA")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--master", default=DEFAULT_MASTER)
    ap.add_argument("--catalog", default=DEFAULT_CATALOG, help="semspub_catalog_master.csv ('' to skip)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--sites", default="", help="comma-separated EPA IDs")
    ap.add_argument("--states", default="", help="comma-separated state codes")
    ap.add_argument("--limit", type=int, default=0, help="only the first N sites (smoke test)")
    args = ap.parse_args()

    sites = {s.strip() for s in args.sites.split(",") if s.strip()} or None
    states = {s.strip().upper() for s in args.states.split(",") if s.strip()} or None

    t0 = datetime.now()
    by_url, by_id = load_catalog(args.catalog)
    print(f"catalog: {len(by_url):,} urls, {len(by_id):,} ids", flush=True)
    groups, matched = load_sites(args.master, by_url, by_id, sites, states)
    del by_url, by_id
    total_docs = sum(len(v) for v in groups.values())
    print(f"master: {total_docs:,} docs in {len(groups):,} sites; {matched:,} matched to catalog", flush=True)

    keys = sorted(groups, key=lambda k: ((groups[k][0].get("State") or "ZZ"), k))
    if args.limit:
        keys = keys[: args.limit]

    os.makedirs(os.path.join(args.out, "sites"), exist_ok=True)
    overall = Counter()
    overall_pages = Counter()
    index_rows = []
    with open(os.path.join(args.out, "document_types.csv"), "w", newline="", encoding="utf-8") as fdoc, \
         open(os.path.join(args.out, "site_doc_type_counts.csv"), "w", newline="", encoding="utf-8") as fsite:
        wdoc = csv.writer(fdoc)
        wdoc.writerow(["EPA ID", "State", "id", "url", "doc_type", "group", "date", "pages", "title"])
        wsite = csv.writer(fsite)
        wsite.writerow(["EPA ID", "Site Name", "State", "n_docs", "total_pages", "first_year", "last_year"]
                       + CATEGORIES)
        for i, k in enumerate(keys, 1):
            prof = analyze_site(groups[k])
            prof["epa_id"] = prof["epa_id"] or k
            state = safe_name(prof["state"] or "NA")
            rel = os.path.join("sites", state, safe_name(k) + ".md")
            os.makedirs(os.path.join(args.out, "sites", state), exist_ok=True)
            with open(os.path.join(args.out, rel), "w", encoding="utf-8") as fo:
                fo.write(render_site_md(prof))
            for d in groups[k]:
                wdoc.writerow([prof["epa_id"], prof["state"], d.get("id", ""), d.get("url", ""), d["doc_type"],
                               CATEGORY_GROUP[d["doc_type"]], d.get("date", ""), d.get("pages", ""), d.get("title", "")])
                overall[d["doc_type"]] += 1
                overall_pages[d["doc_type"]] += d["_pages"] or 0
            tc = prof["type_counts"]
            wsite.writerow([prof["epa_id"], prof["site_name"], prof["state"], prof["n_docs"], prof["total_pages"],
                            prof["first_date"].year if prof["first_date"] else "",
                            prof["last_date"].year if prof["last_date"] else ""]
                           + [tc.get(c, 0) for c in CATEGORIES])
            top = next((r for r in prof["type_rows"] if r["type"] != "Unclassified"), None)
            index_rows.append((prof, rel, top))
            if i % 250 == 0:
                print(f"  {i:,}/{len(keys):,} sites", flush=True)
            del groups[k]

    # INDEX.md
    n_all = sum(overall.values())
    p_all = sum(overall_pages.values())
    L = ["# Site document profiles\n",
         f"{len(index_rows):,} sites, {n_all:,} documents, {p_all:,} known pages. "
         f"Generated {datetime.now():%Y-%m-%d} from `{os.path.basename(args.master)}`"
         f"{' + ' + os.path.basename(args.catalog) if args.catalog else ''}. "
         "Document types come from title keyword rules (see `site_doc_profile.py`).\n",
         "## Overall distribution\n",
         "| Document type | Group | Docs | % | Pages |\n|---|---|---:|---:|---:|"]
    for c, v in overall.most_common():
        L.append(f"| {c} | {CATEGORY_GROUP[c]} | {v:,} | {pct(v, n_all)} | {overall_pages[c]:,} |")
    L.append("\n## Sites\n")
    L.append("| State | EPA ID | Site | Docs | Pages | Years | Top type | RODs | FYRs | Unclassified |")
    L.append("|---|---|---|---:|---:|---|---|---:|---:|---:|")
    for prof, rel, top in index_rows:
        tc = prof["type_counts"]
        yrs = f"{prof['first_date'].year}–{prof['last_date'].year}" if prof["first_date"] else ""
        topc = f"{top['type']} ({pct(top['count'], prof['n_docs'])})" if top else ""
        L.append(f"| {prof['state']} | [{prof['epa_id']}]({rel}) | {md_escape(prof['site_name'], 60)} | "
                 f"{prof['n_docs']:,} | {prof['total_pages']:,} | {yrs} | {topc} | "
                 f"{tc.get('Record of Decision', 0) + tc.get('ROD Amendment', 0)} | {tc.get('Five-Year Review', 0)} | "
                 f"{pct(tc.get('Unclassified', 0), prof['n_docs'])} |")
    with open(os.path.join(args.out, "INDEX.md"), "w", encoding="utf-8") as fo:
        fo.write("\n".join(L) + "\n")

    print(f"done: {len(index_rows):,} site summaries in {args.out} ({datetime.now() - t0})", flush=True)
    print("overall unclassified: " + pct(overall.get("Unclassified", 0), n_all), flush=True)


if __name__ == "__main__":
    main()
