"""Put replayed chunks into L2's recorded order and rebuild the prompt with the pipeline's build_prompt.

The replay (job 1516827) returned the same six file:page refs as L2 for all 10 questions, but
three questions had near-tie order swaps (score diffs <= 0.006, A100 vs the original GPU). The
chunk sets are identical, so reordering to L2's list reproduces the exact Source numbering Gemma saw.
"""
import json
import os
import sys

ROOT = "/work/pi_larsonj_wit_edu/superfund/project/superfund"
sys.path.insert(0, ROOT)
from rag_march6.generate import build_prompt  # noqa: E402
from rag_march6.retrieve import RetrievedChunk  # noqa: E402

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "retrieval", "L2_retrieved_chunks.json")
d = json.load(open(P))
for site, s in d["sites"].items():
    for q in s["questions"]:
        by_ref = {}
        for c in q["chunks"]:
            ref = f"{c['pdf_filename']}:p{c['page']}"
            assert ref not in by_ref, f"duplicate ref {ref} in {site} {q['question_id']}"
            by_ref[ref] = c
        assert set(by_ref) == set(q["L2_retrieved_sources"]), (site, q["question_id"])
        q["replay_order"] = [f"{c['pdf_filename']}:p{c['page']}" for c in q["chunks"]]
        q["reordered_to_L2"] = q["replay_order"] != q["L2_retrieved_sources"]
        q["chunks"] = [dict(by_ref[ref], rank=i + 1) for i, ref in enumerate(q["L2_retrieved_sources"])]
        objs = [RetrievedChunk(text=c["text"], pdf_filename=c["pdf_filename"], page=c["page"],
                               epa_url=c["epa_url"], score=c["score"]) for c in q["chunks"]]
        q["prompt"] = build_prompt(q["question"], objs, s["site_name"])
        print(site, q["question_id"], "reordered" if q["reordered_to_L2"] else "order already matched")
d["alignment"] = "chunk sets identical to L2 for all questions; order aligned to L2 retrieved_sources"
json.dump(d, open(P, "w"), indent=1)
print("updated", P)
