"""Generate answers with Claude Opus 5.5 over the replayed L2 retrieval, N independent repeats.

Input:  retrieval/L2_retrieved_chunks.json (exact L2 chunks + the exact prompt from build_prompt)
Output: runs/run{k}/raw_{site}.jsonl - one record per question with raw text, thinking summary,
        request id, served model, usage, stop reason, latency. Post-processing and verification
        happen in postprocess_and_analyze.py (project venv), so this needs only the anthropic SDK.

The key is read from ANTHROPIC_API_KEY (the SLURM script loads it from a 600-mode file).
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import sys
import time

import anthropic

MODEL = "claude-opus-5-5"
EFFORT = "high"
MAX_TOKENS = 16000
HERE = os.path.dirname(os.path.abspath(__file__))


def call_claude(client, prompt):
    t0 = time.time()
    resp = client.beta.messages.create(
        model=MODEL,
        max_tokens=MAX_TOKENS,
        thinking={"type": "adaptive", "display": "summarized"},
        output_config={"effort": EFFORT},
        # Server-side refusal fallback; any use is recorded and flagged as a confound.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        messages=[{"role": "user", "content": prompt}],
    )
    latency = time.time() - t0
    text = "".join(b.text for b in resp.content if b.type == "text")
    thinking = "\n".join(b.thinking for b in resp.content if b.type == "thinking" and b.thinking)
    fallback_blocks = [b.to_dict() for b in resp.content if b.type == "fallback"]
    iterations = [i.to_dict() for i in (getattr(resp.usage, "iterations", None) or [])]
    return {
        "raw_response": text,
        "thinking_summary": thinking,
        "request_id": resp._request_id,
        "served_model": resp.model,
        "stop_reason": resp.stop_reason,
        "stop_details": resp.stop_details.to_dict() if getattr(resp, "stop_details", None) else None,
        "fallback_blocks": fallback_blocks,
        "fallback_used": bool(fallback_blocks) or any(i.get("type") == "fallback_message" for i in iterations),
        "usage": resp.usage.to_dict(),
        "latency_sec": round(latency, 2),
        "content_block_types": [b.type for b in resp.content],
    }


def run_one(client, run_id, site, q, out_path):
    rec = {"run": run_id, "site_key": site, "question_id": q["question_id"],
           "question_order": q["question_order"], "question": q["question"],
           "prompt_sha256": hashlib.sha256(q["prompt"].encode()).hexdigest(),
           "model_requested": MODEL, "effort": EFFORT, "max_tokens": MAX_TOKENS,
           "started_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    for attempt in range(3):
        try:
            rec.update(call_claude(client, q["prompt"]))
            rec["error"] = None
            break
        except (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError) as e:
            rec["error"] = f"{type(e).__name__}: {e}"
            time.sleep(20 * (attempt + 1))
        except anthropic.APIStatusError as e:
            rec["error"] = f"{type(e).__name__} {e.status_code}: {e.message}"
            break
    with open(out_path, "a") as f:
        f.write(json.dumps(rec) + "\n")
    tag = "ERR " + rec["error"] if rec.get("error") else f"{rec['stop_reason']} {rec['latency_sec']}s model={rec['served_model']}"
    print(f"run{run_id} {site} {q['question_id']}: {tag}", flush=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=5)
    ap.add_argument("--first_run", type=int, default=1)
    ap.add_argument("--max_questions", type=int, default=0, help="smoke test: limit questions per site")
    ap.add_argument("--sites", nargs="*", default=None)
    ap.add_argument("--out_root", default=os.path.join(HERE, "runs"))
    args = ap.parse_args()

    data = json.load(open(os.path.join(HERE, "retrieval", "L2_retrieved_chunks.json")))
    client = anthropic.Anthropic(max_retries=4, timeout=600)
    m = client.models.retrieve(MODEL)  # preflight: auth + network
    print(f"preflight ok: {m.id} anthropic-sdk={anthropic.__version__}", flush=True)

    jobs = []
    for run_id in range(args.first_run, args.first_run + args.runs):
        run_dir = os.path.join(args.out_root, f"run{run_id}")
        os.makedirs(run_dir, exist_ok=True)
        for site, s in data["sites"].items():
            if args.sites and site not in args.sites:
                continue
            out_path = os.path.join(run_dir, f"raw_{site}.jsonl")
            if os.path.exists(out_path):
                sys.exit(f"refusing to append to existing {out_path}")
            qs = s["questions"][: args.max_questions or None]
            for q in qs:
                jobs.append((run_id, site, q, out_path))
    # Runs are independent; each worker handles one request at a time.
    errors = 0
    with cf.ThreadPoolExecutor(max_workers=5) as ex:
        for rec in ex.map(lambda j: run_one(client, *j), jobs):
            errors += bool(rec.get("error"))
    print(f"done: {len(jobs)} requests, {errors} errors", flush=True)
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
