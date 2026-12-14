"""
Pick test sites from different states, EPA regions and NPL listing eras, to check whether the
one-site time estimates hold across the corpus.

Reads the cumulis download index (which PDFs are on disk) and npl_sites.csv (listing dates), then picks
--per_era sites from each listing era, round-robin, never reusing a state or EPA region, among sites
with --min_pdfs to --max_pdfs downloaded PDFs and at most --max_mb on disk. The baseline site is always
included first so the new code is compared on it too.

Writes <out>/sites.csv (details) and <out>/sites.tsv (site, state, pdf_dir) for the SLURM scripts.
"""
import argparse
import csv
import os
import random
from collections import Counter, defaultdict

REGION = {s: r for r, states in {
    1: "CT ME MA NH RI VT", 2: "NJ NY PR VI", 3: "DE DC MD PA VA WV", 4: "AL FL GA KY MS NC SC TN",
    5: "IL IN MI MN OH WI", 6: "AR LA NM OK TX", 7: "IA KS MO NE", 8: "CO MT ND SD UT WY",
    9: "AZ CA HI NV GU AS MP", 10: "AK ID OR WA"}.items() for s in states.split()}
ERAS = [("1983-1986", 1900, 1986), ("1987-1994", 1987, 1994), ("1995-2004", 1995, 2004), ("2005+", 2005, 2100)]


def era_of(year):
    return next((name for name, lo, hi in ERAS if lo <= year <= hi), "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master_csv", required=True)
    ap.add_argument("--npl_csv", required=True)
    ap.add_argument("--pdf_root", required=True, help="<pdf_root>/<STATE>/<EPA ID>/*.pdf")
    ap.add_argument("--out", required=True)
    ap.add_argument("--baseline", default="IL:ILD981000417")
    ap.add_argument("--per_era", type=int, default=2)
    ap.add_argument("--min_pdfs", type=int, default=40)
    ap.add_argument("--max_pdfs", type=int, default=300)
    ap.add_argument("--max_mb", type=float, default=4000)
    ap.add_argument("--seed", type=int, default=20261006)
    args = ap.parse_args()

    n_pdfs, names = Counter(), {}
    with open(args.master_csv, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            if str(r.get("Downloaded", "")).strip().lower() in ("1", "true", "yes"):
                n_pdfs[(r["State"], r["EPA ID"])] += 1
                names[r["EPA ID"]] = r["Site Name"]
    listed = {}
    with open(args.npl_csv, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            try:
                listed[r["EPA ID"]] = (int(r["Listing Date"].strip()[-4:]), r["Listing Date"].strip())
            except (KeyError, ValueError):
                pass

    base_state, base_site = args.baseline.split(":")
    by_era = defaultdict(list)
    for (state, site), n in n_pdfs.items():
        if site == base_site or site not in listed or state not in REGION:
            continue
        if args.min_pdfs <= n <= args.max_pdfs:
            by_era[era_of(listed[site][0])].append((state, site))
    rng = random.Random(args.seed)
    for e in by_era.values():
        e.sort()
        rng.shuffle(e)

    def on_disk(state, site):
        d = os.path.join(args.pdf_root, state, site)
        if not os.path.isdir(d):
            return d, 0, 0.0
        files = [os.path.join(d, f) for f in os.listdir(d) if f.lower().endswith(".pdf")]
        return d, len(files), sum(os.path.getsize(p) for p in files) / 1e6

    d, n, mb = on_disk(base_state, base_site)
    year, date = listed.get(base_site, (0, ""))
    chosen = [{"site": base_site, "state": base_state, "region": REGION.get(base_state, ""),
               "era": era_of(year) if year else "", "listing_date": date, "name": names.get(base_site, ""),
               "pdfs": n, "mb": round(mb, 1), "pdf_dir": d, "role": "baseline"}]
    used_states, used_regions = {base_state}, set()
    for _ in range(args.per_era):
        for era, _, _ in ERAS:
            for state, site in by_era[era]:
                if state in used_states or REGION[state] in used_regions:
                    continue
                d, n, mb = on_disk(state, site)
                if n < args.min_pdfs * 0.75 or mb > args.max_mb:
                    continue
                chosen.append({"site": site, "state": state, "region": REGION[state], "era": era,
                               "listing_date": listed[site][1], "name": names.get(site, ""), "pdfs": n,
                               "mb": round(mb, 1), "pdf_dir": d, "role": "test"})
                used_states.add(state)
                used_regions.add(REGION[state])
                break
            else:
                print(f"no eligible site left for era {era}")

    os.makedirs(args.out, exist_ok=True)
    with open(os.path.join(args.out, "sites.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(chosen[0]))
        w.writeheader()
        w.writerows(chosen)
    with open(os.path.join(args.out, "sites.tsv"), "w") as f:
        for c in chosen:
            f.write(f"{c['site']}\t{c['state']}\t{c['pdf_dir']}\n")
    for c in chosen:
        print(f"{c['role']:8} {c['site']:14} {c['state']} R{c['region']:<2} {c['era']:10} "
              f"{c['pdfs']:4} PDFs {c['mb']:8,.0f} MB  {c['name'][:50]}")
    print(f"total: {sum(c['pdfs'] for c in chosen)} PDFs, {sum(c['mb'] for c in chosen):,.0f} MB")


if __name__ == "__main__":
    main()
