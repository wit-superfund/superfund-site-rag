import json, re
T="/work/pi_larsonj_wit_edu/superfund/project/superfund/blinded_rag_comparison_v3/pdf_text/"
def chunk_doc(pages, size=2400, overlap=300):  # copied from compare_rag.py:181
    text, starts = "", []
    for no, t in pages:
        if t:
            starts.append((len(text), no)); text += t + "\n\n"
    out, i = [], 0
    while i < len(text):
        piece = text[i:i + size]
        page = next((no for off, no in reversed(starts) if off <= i), starts[0][1] if starts else 0)
        out.append((piece, page))
        if i + size >= len(text): break
        i += size - overlap
    return out
cache={}
def chunks(site, ref):
    f,p=ref.rsplit(":p",1)
    if (site,f) not in cache:
        pages=[(r["page"], r["text"]) for r in map(json.loads, open(f"{T}{site}/{f.replace('.pdf','')}.jsonl"))]
        cache[(site,f)]=chunk_doc(pages)
    return [re.sub(r"\s+"," ",c) for c,pg in cache[(site,f)] if pg==int(p)]
M,S="MILLTOWN_RESERVOIR_SEDIMENTS","SUMMITVILLE_MINE"
def sset(*xs): return list(xs)
C=[ # (label, site, cited refs, regex)
("M1 1981",M,["08100020231.pdf:p50"],r"1981"),("M1 900",M,["08100020231.pdf:p6"],r"900"),("M1 water supply",M,["081097885.pdf:p22"],r"water supply|drinking"),
("M2 potable Bonner",M,["081097885.pdf:p7"],r"potable groundwater underlying the Milltown/Bonner"),("M2 900/50",M,["08100020231.pdf:p6"],r"900.{0,120}50"),
("M3 Opportunity/Trustees",M,["081097885.pdf:p32"],r"Opportunity Ponds"),("M3 piers",M,["08100010818.pdf:p27"],r"bridge piers"),
("M4 Bandman/rail",M,["081097885.pdf:p114"],r"Bandman"),("M4 rail moved",M,["081097885.pdf:p114"],r"rail loading area down on the reservoir"),("M4 Opportunity",M,["081097885.pdf:p32"],r"Opportunity Ponds"),
("M5 risks no plans",M,["08100020231.pdf:p66"],r"risks and no plans"),
("M6 4,029 + ARCO proposal",M,["081097885.pdf:p32"],r"4,029.{0,300}sediment removal proposal"),
("M7 7A2",M,["081097885.pdf:p158"],r"7A2"),("M7 spillway",M,["081097885.pdf:p158"],r"spillway"),("M7 free-flowing",M,["081097885.pdf:p158"],r"free.flowing"),
("M8 ARCO/NW",M,["081097885.pdf:p21"],r"facility owner"),("M8 merger",M,["081143085.pdf:p30","081097885.pdf:p21"],r"merge"),("M8 Anaconda acquires Butte",M,["081143085.pdf:p30","081097885.pdf:p21"],r"acquires most of the copper"),
("M9 ARCO/NW",M,["081097885.pdf:p22"],r"facility owner"),("M9 Butte routinely",M,["08100020231.pdf:p5","08100010818.pdf:p8"],r"routinely disposed"),
("S1 ESD 2003",S,["082030237.pdf:p154","081199490.pdf:p165"],r"Explanation of Significant Differences"),("S1 funding",S,["082030237.pdf:p154","081199490.pdf:p165"],r"lack of funding"),
("S2 Sept 28 2001",S,["082030237.pdf:p154"],r"September 28"),
("S3 mine pool",S,["082004302.pdf:p90"],r"mine\s*pool"),("S3 Terrace re-eval",S,["082004302.pdf:p90"],r"re-evaluate"),
("S5 quick and easy",S,["082006267.pdf:p5"],r"quick and easy"),("S5 OMB",S,["082006267.pdf:p5"],r"Office of Management"),
("S6 eleventh hour",S,["082006267.pdf:p5"],r"eleventh hour"),("S6 haste/Chandler",S,["081061083.pdf:p71"],r"Chandler adit"),
("S7 1870s",S,["081828384.pdf:p16"],r"1870"),("S7 1873 lode",S,["081199490.pdf:p161","082030237.pdf:p18"],r"1873"),("S7 gold silver copper",S,["081199490.pdf:p162","081828384.pdf:p16"],r"silver"),
("S8 1870s",S,["08100017901.pdf:p50","081828384.pdf:p14"],r"1870s"),("S8 vein quartz",S,["081199490.pdf:p161","082030237.pdf:p18","082030237.pdf:p150"],r"vein quartz"),("S8 sporadically",S,["082030237.pdf:p18","082030237.pdf:p150"],r"sporadically"),
("S9 1870/1875",S,["082030237.pdf:p18"],r"1875"),
("S10 trespasser",S,["082004302.pdf:p41"],r"trespasser"),("S10 wells",S,["08100008703.pdf:p56","08100008703.pdf:p57"],r"water treatment systems on their private wells"),
("S11 ERRA",S,["082040505.pdf:p86"],r"ERRA"),("S11 really impacted",S,["08100017901.pdf:p63"],r"really impacted"),("S11 wells",S,["08100008703.pdf:p57","08100008703.pdf:p56"],r"private wells"),
("S12 Galactic/SCMCI",S,["081199490.pdf:p24","081199490.pdf:p23"],r"Galactic"),
("S13 SCMCI heap leach",S,["081199490.pdf:p23"],r"SCMCI's heap leach"),("S13 Galactic parent",S,["081199490.pdf:p23"],r"parent company of SCMCI"),
]
A=[ # abstention items: does any retrieved chunk contain an answer?
("ITEM-06B health",M,"08100020231.pdf:p78 08100020231.pdf:p65 08100020231.pdf:p66 08100010818.pdf:p93 08100010818.pdf:p100 08100010818.pdf:p108",r"arsenic.{0,80}(drinking|wells)|potable"),
("ITEM-12A companies",M,"08100010818.pdf:p102 08100020231.pdf:p66 08100010818.pdf:p123 081189036.pdf:p473 08100020231.pdf:p78 08100010818.pdf:p112",r"Atlantic Richfield|ARCO|NorthWestern|responsible part|PRP"),
("ITEM-17A plan change",M,"08100010818.pdf:p121 08100010818.pdf:p102 08100010818.pdf:p100 08100010818.pdf:p111 08100020231.pdf:p65 08100010818.pdf:p108",r"Proposed Plan|Record of Decision|ROD amend|ESD"),
("ITEM-20/21B mining",M,"081097885.pdf:p27 081097884.pdf:p528 081551844.pdf:p141 081143085.pdf:p30 081143085.pdf:p26",r"1864"),
("ITEM-21A/23B mining",M,"081551844.pdf:p141 081143085.pdf:p30 081097885.pdf:p28 081097885.pdf:p27 081143085.pdf:p25 081551844.pdf:p13",r"1864"),
("ITEM-23A mining",M,"08100020231.pdf:p66 08100010818.pdf:p121 08100020231.pdf:p65 08100010818.pdf:p101 08100010818.pdf:p100",r"186\d|187\d|gold|copper mining"),
("ITEM-13A health",S,"08100008703.pdf:p53 08100017901.pdf:p63 081061083.pdf:p72 081828384.pdf:p64 081061085.pdf:p81 082006267.pdf:p5",r"water treatment systems|trespasser|lethal|human health risk"),
("ITEM-19A companies",S,"08100008703.pdf:p53 082006267.pdf:p5 081828384.pdf:p68 08100008703.pdf:p23 081828384.pdf:p52 08100017901.pdf:p63",r"SCMCI|Galactic|Summitville Consolidated|Friedland|responsible part"),
]
for lab,site,refs,rx in C:
    ok=[r for r in refs if any(re.search(rx,c,re.I|re.S) for c in chunks(site,r))]
    print(f"{'OK  ' if ok else 'MISS'} {lab}: {ok or refs}")
print()
for lab,site,refs,rx in A:
    hits=[(r,re.search(rx,c,re.I|re.S)) for r in refs.split() for c in chunks(site,r)]
    hits=[(r,m) for r,m in hits if m]
    print(f"{lab}: {'ANSWER PRESENT in '+', '.join(sorted({r for r,_ in hits})) if hits else 'no answer in retrieved chunks'}")
    for r,m in hits[:1]: print("    ",re.sub(r'\s+',' ',m.string[max(0,m.start()-100):m.end()+150]))
