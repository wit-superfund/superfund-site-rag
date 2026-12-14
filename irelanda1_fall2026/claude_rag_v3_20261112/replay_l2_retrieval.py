"""Replay the exact L2 retrieval (instructed Qwen3 dense, top-6) from the pipeline's cache.

Read-only against the shared cache: loads the cached FAISS index by the
dense_index_cache_key recorded in the L2 answer CSV, embeds each question with
the same QueryAwareEmbeddings profile, and checks that the top-6 file:page
list and scores match the CSV. Writes retrieval/L2_retrieved_chunks.json.
"""
import csv
import json
import os
import sys
import time

ROOT = "/work/pi_larsonj_wit_edu/superfund/project/superfund"
STAGE = f"{ROOT}/staging/rag_matrix_v3_20261025"
sys.path.insert(0, STAGE)
sys.path.insert(0, ROOT)
os.environ.setdefault("SUPERFUND_PROJECT_ROOT", ROOT)

import torch  # noqa: E402
from langchain_community.vectorstores import FAISS  # noqa: E402
from langchain_huggingface import HuggingFaceEmbeddings  # noqa: E402

from embedding_modes import QueryAwareEmbeddings, build_embedding_profile  # noqa: E402
from rag_march6.retrieve import RetrievedChunk, retrieve  # noqa: E402
from rag_march6.generate import build_prompt  # noqa: E402  (same function benchmark_rag.generate_answer uses)
from retrieval_modes import RetrievalSettings, retrieve_question  # noqa: E402

CACHE = "/scratch3/workspace/ergezerm_wit_edu-superfund/rag_matrix_v2_cache/v1"
L2 = f"{ROOT}/output/rag_matrix_v3_pdf_fallback/L2"
SITES = ["MTD980717565", "COD983778432"]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "retrieval", "L2_retrieved_chunks.json")

csv.field_size_limit(10**9)


def main():
    first = next(csv.DictReader(open(f"{L2}/answers_{SITES[0]}_pdf.csv")))
    model_path = first["embedding_model_path"]
    profile = build_embedding_profile("qwen3-embed-8b", first["query_instruction_mode"], None)
    assert profile.index_key == first["embedding_index_key"], (profile.index_key, first["embedding_index_key"])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"device={device} model={model_path} profile={profile.index_key}", flush=True)
    t0 = time.time()
    base = HuggingFaceEmbeddings(
        model_name=model_path,
        model_kwargs={"device": device},
        encode_kwargs={"batch_size": 8, "normalize_embeddings": True},
    )
    emb = QueryAwareEmbeddings(base, profile)
    print(f"embeddings loaded in {time.time() - t0:.1f}s", flush=True)

    settings = RetrievalSettings(mode="dense", candidate_k=30, top_k=6, bm25_k1=1.2, bm25_b=0.75,
                                 bm25_tokenizer="unicode-alnum-2-64-v1", rrf_k=60)
    out = {"cache_root": CACHE, "embedding_index_key": profile.index_key, "sites": {}}
    mismatches = 0
    for site in SITES:
        rows = list(csv.DictReader(open(f"{L2}/answers_{site}_pdf.csv")))
        key = rows[0]["dense_index_cache_key"]
        index = FAISS.load_local(f"{CACHE}/faiss/{key[:2]}/{key}", emb, allow_dangerous_deserialization=True)
        site_out = {"site_name": rows[0]["site_name"], "dense_index_cache_key": key,
                    "chunk_cache_key": rows[0]["chunk_cache_key"], "questions": []}
        for r in rows:
            got = retrieve_question(settings, question=r["question"], chunks=[], retrieved_chunk_type=RetrievedChunk,
                                    dense_index=index, dense_retrieve=retrieve)
            srcs = [f"{c.pdf_filename}:p{c.page}" for c in got]
            scores = [float(c.score) for c in got]
            exp_srcs = [s.strip() for s in r["retrieved_sources"].split("|")]
            exp_scores = [float(s) for s in r["retrieved_scores"].split("|")]
            src_ok = srcs == exp_srcs
            score_ok = all(abs(a - b) < 0.0015 for a, b in zip(scores, exp_scores))
            if not (src_ok and score_ok):
                mismatches += 1
            print(f"{site} {r['question_id']}: sources_match={src_ok} scores_match={score_ok} "
                  f"max_score_diff={max(abs(a - b) for a, b in zip(scores, exp_scores)):.4f}", flush=True)
            site_out["questions"].append({
                "question_id": r["question_id"], "question_order": int(r["question_order"]),
                "question": r["question"],
                "prompt": build_prompt(r["question"], got, r["site_name"]),
                "sources_match_L2": src_ok, "scores_match_L2": score_ok,
                "L2_retrieved_sources": exp_srcs, "L2_retrieved_scores": exp_scores,
                "chunks": [{"rank": i + 1, "pdf_filename": c.pdf_filename, "page": int(c.page),
                            "epa_url": c.epa_url, "score": float(c.score), "text": c.text}
                           for i, c in enumerate(got)],
            })
        out["sites"][site] = site_out
    out["mismatched_questions"] = mismatches
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(out, f, indent=1)
    print(f"wrote {OUT}; mismatched questions: {mismatches}")
    if mismatches:
        sys.exit(3)


if __name__ == "__main__":
    main()
