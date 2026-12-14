"""
RAG on original PDFs vs condensed text — one site per run, both sources on the same GPU.

Same pipeline and metrics as benchmark_rag.py (Experiment 2, extraction comparison), so the
numbers line up with the August benchmarks:
  - per-site timing: num_docs, num_chunks, extract_sec, embed_sec, embed_load_sec, llm_load_sec
  - per-question:    answer, citation_verified, gen_time_sec, retrieval_ms, answer length,
                     NOT PRESENT, repetition, retrieved sources

Sources:
  pdf        original PDFs (five_sites/<folder>), text extracted with pypdf at index time,
             exactly as the current RAG does
  condensed  the condenser's cleaned text (<condensed_root>/<EPA ID>/<condenser>/clean/text/*.txt):
             duplicates dropped (Jaccard >= 0.98, lengths within 5%), headers/footers kept since the
             10-16-26 re-clean (stripped before), tables kept; original page numbers kept

Both sources run in one job with the models loaded once (and an untimed warm-up embedding), so
their timings come from the same GPU. Both sources get the same page cap (--max_pages, 50 as in the benchmarks), chunking (2400/300),
embedding model, top-k, prompt and LLM, so the only difference is the text that goes in.
"""
import argparse
import csv
import json
import os
import re
import sys
import time

BASE_DIR = "/work/pi_larsonj_wit_edu/superfund/project/superfund"
sys.path.insert(0, BASE_DIR)

import torch  # noqa: E402
from langchain_community.vectorstores import FAISS  # noqa: E402
from langchain_core.documents import Document  # noqa: E402
from langchain_huggingface import HuggingFaceEmbeddings  # noqa: E402

from benchmark_rag import EMBEDDING_MODELS, LLM_MODELS, CHUNK_SIZE, CHUNK_OVERLAP, MAX_PAGES, TOP_K  # noqa: E402
from benchmark_rag import load_llm, generate_answer  # noqa: E402
from rag_march6.retrieve import retrieve  # noqa: E402
from rag_march6.verify import verify_answer  # noqa: E402

PAGE_MARK = re.compile(r"^<!-- Page (\d+) -->\s*$", re.M)


# ── Text sources: both return [(doc_id, [(page_no, text), ...]), ...] ─────────
def pages_from_pdfs(pdf_dir, max_pages):
    from pypdf import PdfReader
    docs = []
    for f in sorted(os.listdir(pdf_dir)):
        if not f.lower().endswith(".pdf"):
            continue
        pages = []
        try:
            reader = PdfReader(os.path.join(pdf_dir, f))
            for i, page in enumerate(reader.pages):
                if max_pages and i >= max_pages:
                    break
                try:
                    pages.append((i + 1, (page.extract_text() or "").strip()))
                except Exception:
                    pages.append((i + 1, ""))
        except Exception as e:
            print(f"    pypdf failed on {f}: {e}")
        docs.append((os.path.splitext(f)[0], pages))
    return docs


def pages_from_condensed(text_dir, max_pages):
    docs = []
    for f in sorted(os.listdir(text_dir)):
        if not f.endswith(".txt"):
            continue
        with open(os.path.join(text_dir, f), encoding="utf-8", errors="replace") as fh:
            body = fh.read()
        parts = PAGE_MARK.split(body)  # [header, page_no, text, page_no, text, ...]
        pages = [(int(parts[i]), parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]
        if max_pages:
            pages = [p for p in pages if p[0] <= max_pages]
        docs.append((os.path.splitext(f)[0], pages))
    return docs


# ── Chunking: same windows as benchmark_rag.chunk_text, plus the page each chunk starts on ──
def chunk_doc(pages, size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):
    text, starts = "", []
    for no, t in pages:
        if t:
            starts.append((len(text), no))
            text += t + "\n\n"
    out, i = [], 0
    while i < len(text):
        piece = text[i:i + size]
        page = next((no for off, no in reversed(starts) if off <= i), starts[0][1] if starts else 0)
        out.append((piece, page))
        if i + size >= len(text):
            break
        i += size - overlap
    return out


def build_documents(site, docs):
    out = []
    for doc_id, pages in docs:
        for k, (chunk, page) in enumerate(chunk_doc(pages)):
            if chunk.strip():
                out.append(Document(page_content=chunk, metadata={
                    "site_key": site, "pdf_filename": doc_id + ".pdf", "page": page, "chunk_index": k}))
    return out


# ── Answer metrics (as in the Experiment 1 quality table) ────────────────────
def clean_answer(text):
    return re.sub(r"^\s*thought\s*\n", "", text).strip()  # gemma4 leaves a "thought" header


def is_repetitive(text, n=5, times=3):
    words = text.lower().split()
    grams = {}
    for i in range(len(words) - n + 1):
        g = " ".join(words[i:i + n])
        grams[g] = grams.get(g, 0) + 1
        if grams[g] >= times:
            return True
    return False


def run_source(args, source, embeddings, model, tokenizer, llm_load_sec, embed_load_sec, questions):
    tag = f"{args.site}_{source}"
    # 1. Text
    t0 = time.time()
    if source == "pdf":
        docs = pages_from_pdfs(args.pdf_dir, args.max_pages)
    else:
        docs = pages_from_condensed(os.path.join(args.condensed_root, args.site, args.condenser, "clean", "text"),
                                    args.max_pages)
    extract_sec = time.time() - t0
    chunks = build_documents(args.site, docs)
    n_pages = sum(len(p) for _, p in docs)
    n_chars = sum(len(t) for _, p in docs for _, t in p)
    print(f"{tag}: {len(docs)} docs, {n_pages} pages, {n_chars:,} chars, {len(chunks)} chunks, extract {extract_sec:.1f}s",
          flush=True)

    # 2. Index (--reuse_index: load the one an earlier run saved for the same site/source/condenser/embeddings)
    t0 = time.time()
    variant = args.condenser if source == "condensed" else "pypdf"
    index_path = os.path.join(args.index_dir, f"{tag}-{variant}_{args.embed_model}")
    if args.reuse_index and os.path.isdir(index_path):
        index = FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)
        embed_sec = time.time() - t0
        print(f"  loaded saved index {index_path} ({index.index.ntotal} vectors) in {embed_sec:.1f}s", flush=True)
    else:
        index = FAISS.from_documents(chunks, embeddings)
        embed_sec = time.time() - t0
        index.save_local(index_path)
        print(f"  embedded in {embed_sec:.1f}s", flush=True)

    # 3. Questions
    rows = []
    for q_id, question in enumerate(questions):
        t0 = time.time()
        got = retrieve(index, question, top_k=args.top_k)
        retrieval_ms = (time.time() - t0) * 1000
        answer, gen_time = generate_answer(model, tokenizer, question, got, args.site_name, args.llm_model)
        ver = verify_answer(answer, got)
        text = clean_answer(answer.text)
        rows.append({
            "source": source, "condenser": args.condenser if source == "condensed" else "pypdf",
            "embed_model": args.embed_model, "llm_model": args.llm_model, "site_key": args.site,
            "site_name": args.site_name, "prompt": args.prompt, "question_id": q_id, "question": question, "answer": text,
            "citation_verified": ver.is_valid, "num_citations": len(ver.verified_sources) + len(ver.failed_citations),
            "failed_citations": "; ".join(ver.failed_citations),
            "not_present": text.strip().upper().startswith("NOT PRESENT"),
            "answer_chars": len(text), "repetitive": is_repetitive(text),
            "retrieval_ms": f"{retrieval_ms:.1f}", "gen_time_sec": f"{gen_time:.2f}",
            "retrieved_sources": " | ".join(f"{c.pdf_filename}:p{c.page}" for c in got),
            "retrieved_scores": " | ".join(f"{float(c.score):.3f}" for c in got),
            "evidence_quote": answer.evidence_quote,
        })
        print(f"  Q{q_id} ({gen_time:.1f}s, retrieval {retrieval_ms:.0f} ms): {text[:100]!r}", flush=True)

    timing = {
        "source": source, "condenser": rows[0]["condenser"], "embed_model": args.embed_model,
        "site_key": args.site, "num_docs": len(docs), "num_pages": n_pages, "num_chars": n_chars,
        "num_chunks": len(chunks), "extract_sec": f"{extract_sec:.2f}", "embed_sec": f"{embed_sec:.2f}",
        "embed_load_sec": f"{embed_load_sec:.2f}", "llm_model": args.llm_model, "llm_load_sec": f"{llm_load_sec:.2f}",
        "max_pages": args.max_pages, "top_k": args.top_k,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "slurm_job": os.environ.get("SLURM_JOB_ID", ""),
    }
    for name, data in ((f"answers_{tag}.csv", rows), (f"timing_{tag}.csv", [timing])):
        with open(os.path.join(args.output_dir, name), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    print(json.dumps(timing), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--site", required=True, help="EPA ID")
    ap.add_argument("--site_name", required=True)
    ap.add_argument("--sources", nargs="+", default=["pdf", "condensed"], choices=["pdf", "condensed"])
    ap.add_argument("--pdf_dir", required=True, help="original PDFs (five_sites/<folder>)")
    ap.add_argument("--condensed_root", required=True, help=".../condensing mining 10-15-26/multisite")
    ap.add_argument("--condenser", default="pymupdf_smart")
    ap.add_argument("--questions_file", required=True)
    ap.add_argument("--embed_model", default="e5-mistral-7b", choices=list(EMBEDDING_MODELS))
    ap.add_argument("--llm_model", default="gemma4-12b", choices=list(LLM_MODELS))
    ap.add_argument("--max_pages", type=int, default=MAX_PAGES, help="pages per document, 0 = all")
    ap.add_argument("--top_k", type=int, default=TOP_K)
    ap.add_argument("--index_dir", required=True, help="where FAISS indexes are saved (scratch)")
    ap.add_argument("--output_dir", required=True)
    ap.add_argument("--prompt", default="current", choices=["current", "partial"],
                    help="current = rag_march6.build_prompt (strict NOT PRESENT); partial = probe_answers.partial_prompt")
    ap.add_argument("--reuse_index", action="store_true", help="load a saved FAISS index from --index_dir if present")
    args = ap.parse_args()
    if args.prompt == "partial":
        # generate_answer calls benchmark_rag.build_prompt; swap in the partial-answer prompt from the probe
        import benchmark_rag
        from probe_answers import partial_prompt
        benchmark_rag.build_prompt = partial_prompt

    os.makedirs(args.output_dir, exist_ok=True)
    with open(args.questions_file) as f:
        questions = [line.strip() for line in f if line.strip() and not line.startswith("#")]
    print(f"{args.site}: sources={args.sources}, {len(questions)} questions, embed={args.embed_model}, "
          f"llm={args.llm_model}, max_pages={args.max_pages}, top_k={args.top_k}", flush=True)

    t0 = time.time()
    embeddings = HuggingFaceEmbeddings(
        model_name=EMBEDDING_MODELS[args.embed_model],
        model_kwargs={"device": "cuda" if torch.cuda.is_available() else "cpu"},
        encode_kwargs={"batch_size": 8, "normalize_embeddings": True},
    )
    embed_load_sec = time.time() - t0
    embeddings.embed_documents(["warm-up " * 300] * 8)  # CUDA warm-up, not timed
    embeddings.embed_query("warm-up")
    model, tokenizer, llm_load_sec = load_llm(args.llm_model)
    print(f"  embeddings loaded in {embed_load_sec:.1f}s, LLM in {llm_load_sec:.1f}s", flush=True)
    if torch.cuda.is_available():
        print(f"  GPU memory in use: {torch.cuda.memory_allocated() / 1e9:.1f} GB", flush=True)

    for source in args.sources:
        run_source(args, source, embeddings, model, tokenizer, llm_load_sec, embed_load_sec, questions)
    print("done")


if __name__ == "__main__":
    main()
