"""pg.py SITE FILE:PAGE[,FILE:PAGE] [kw ...]  -> page text (or keyword windows).
   pg.py SITE --grep REGEX                   -> corpus-wide hits (file:page + window)."""
import json, pathlib, re, sys
T = pathlib.Path("/work/pi_larsonj_wit_edu/superfund/project/superfund/blinded_rag_comparison_v3/pdf_text")
site = {"M": "MILLTOWN_RESERVOIR_SEDIMENTS", "S": "SUMMITVILLE_MINE"}[sys.argv[1]]
def pages(f):
    return {r["page"]: r["text"] for r in map(json.loads, open(T / site / (f.replace(".pdf", "") + ".jsonl")))}
if sys.argv[2] == "--grep":
    rx = re.compile(sys.argv[3], re.I); n = 0
    for p in sorted((T / site).glob("*.jsonl")):
        for r in map(json.loads, open(p)):
            t = re.sub(r"\s+", " ", r["text"])
            for m in rx.finditer(t):
                print(f"{r['file']}:p{r['page']}: ...{t[max(0,m.start()-200):m.end()+200]}..."); n += 1
                if n >= int(sys.argv[4] if len(sys.argv) > 4 else 15): sys.exit()
    sys.exit()
kws = sys.argv[3:]
for ref in sys.argv[2].split(","):
    f, p = ref.rsplit(":p", 1); pp = pages(f); t = re.sub(r"\s+", " ", pp.get(int(p), "<MISSING PAGE>")) + " <<NEXT PAGE>> " + re.sub(r"\s+", " ", pp.get(int(p)+1, ""))[:2400]
    print(f"===== {ref} ({len(t)} chars)")
    if not kws: print(t[:3500]); continue
    for k in kws:
        hits = [m.start() for m in re.finditer(k, t, re.I)][:3]
        print(f"  [{k}] " + (" || ".join(t[max(0,h-250):h+250] for h in hits) if hits else "NO MATCH"))
