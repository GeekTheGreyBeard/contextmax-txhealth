#!/usr/bin/env python3
"""One-request regulatory cross-walk with SubQ Savant.

    export SUBQ_CONTEST_API_KEY=...      # read from env only; never printed or saved
    python src/analyze.py samples/fictional-hospital-district-ai-scribe-rollout-plan.md --out out-local/run1

Builds ONE prompt (instructions + every corpus source with stable ids + the document), sends it as a
single streaming Chat Completions request (structured JSON output), then checks every quote against the
corpus and writes result.json, result.md and stats.json. Layers default to 1-3 (public law); layer 4
(district web pages) is local-only and can be added with --layers 1 2 3 4.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prompt import build, SCHEMA, PROMPT_VERSION
from savant import chat, scrub, SavantError, MODEL, BASE_URL
from verify import verify_result
from render import render


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("document")
    ap.add_argument("--out", default="out-local/run")
    ap.add_argument("--layers", nargs="*", type=int, default=[1, 2, 3])
    ap.add_argument("--effort", choices=["low", "high", "max"], default="high")
    ap.add_argument("--max-tokens", type=int, default=120000)
    ap.add_argument("--retrieval-budget", type=int, default=0, help="BASELINE mode: send only BM25-retrieved chunks that fit this many tokens (see src/retrieval.py)")
    ap.add_argument("--ranking", help="STRONG baseline: ranking JSON from tools/gd_retrieve.py (use with --retrieval-budget)")
    ap.add_argument("--schema", action="store_true", help="also send response_format=json_schema (strict). Off by default: in testing it let the model pad the output with whitespace until max_tokens.")
    a = ap.parse_args()

    doc = open(a.document, encoding="utf-8").read()
    retrieval = None
    if a.retrieval_budget and a.ranking:
        from strong_retrieval import build_from_ranking
        system, user, ids, retrieval = build_from_ranking(doc, a.retrieval_budget, a.ranking, a.layers)
        print("retrieval:", retrieval, file=sys.stderr)
    elif a.retrieval_budget:
        from retrieval import build_baseline
        system, user, ids, retrieval = build_baseline(doc, a.retrieval_budget, a.layers)
        print("retrieval:", retrieval, file=sys.stderr)
    else:
        system, user, ids = build(doc, a.layers)
    os.makedirs(a.out, exist_ok=True)
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    print(f"sources={len(ids)} prompt_chars={len(system) + len(user):,} model={MODEL} effort={a.effort}", file=sys.stderr)

    last = [0.0]
    def progress(nr, nc):
        if time.time() - last[0] > 30:
            last[0] = time.time()
            print(f"  streaming... reasoning chunks={nr} answer chunks={nc}", file=sys.stderr)

    t0 = time.time()
    try:
        r = chat_with_schema(messages, a, progress)
    except SavantError as e:
        msg = scrub(e)
        json.dump({"error": msg, "elapsed_s": round(time.time() - t0, 1)}, open(os.path.join(a.out, "error.json"), "w"), indent=1)
        print("RUN FAILED:", msg, file=sys.stderr)
        sys.exit(1)

    open(os.path.join(a.out, "raw_content.txt"), "w").write(r["content"])
    open(os.path.join(a.out, "reasoning.txt"), "w").write(r["reasoning"])  # local only (out-local is gitignored)
    stats = {"model": MODEL, "endpoint": BASE_URL + "/chat/completions", "stream": True,
             "reasoning_effort": a.effort, "max_tokens": a.max_tokens, "prompt_version": PROMPT_VERSION,
             "layers": a.layers, "sources": len(ids), "document": os.path.basename(a.document),
             "mode": "retrieval_baseline" if retrieval else "full_context", "retrieval": retrieval,
             "finish_reason": r["finish_reason"], "usage": r["usage"], "timings": r["timings"],
             "cost_reported_by_api": None,
             "pricing_note": "API responses carry no cost field; docs.subq.ai Models page lists Savant pricing as Free during the preview."}
    json.dump(stats, open(os.path.join(a.out, "stats.json"), "w"), indent=1)
    try:
        result = parse_json(r["content"])
    except ValueError as e:
        stats["parse_error"] = str(e)[:300]
        json.dump(stats, open(os.path.join(a.out, "stats.json"), "w"), indent=1)
        print("Could not parse JSON from the answer; see raw_content.txt and stats.json", file=sys.stderr)
        sys.exit(2)
    ver = verify_result(result, doc)
    stats["verification"] = ver
    json.dump(result, open(os.path.join(a.out, "result.json"), "w"), indent=1, ensure_ascii=False)
    meta = {"document_name": os.path.basename(a.document), "model": MODEL, "sources": len(ids),
            "prompt_tokens": (r["usage"] or {}).get("prompt_tokens"), "prompt_version": PROMPT_VERSION,
            "verification": ver, "mode": "retrieval_baseline" if retrieval else "full_context", "retrieval": retrieval}
    open(os.path.join(a.out, "result.md"), "w").write(render(result, meta))
    json.dump(stats, open(os.path.join(a.out, "stats.json"), "w"), indent=1)
    u = r["usage"] or {}
    print(json.dumps({"finish": r["finish_reason"], "prompt_tokens": u.get("prompt_tokens"),
                      "completion_tokens": u.get("completion_tokens"), "timings": r["timings"],
                      "findings": len(result.get("findings", [])), "citations": ver["citations"],
                      "plan_quotes_not_verbatim": ver["plan_quotes_not_verbatim"]}, indent=1))


def _repair_truncated(c):
    """Best effort for a cut-off JSON object: drop the dangling fragment and close open brackets."""
    import re
    c = re.sub(r"[ \t]{20,}", " ", c)           # degenerate whitespace padding
    stack, in_str, esc, last_ok = [], False, False, 0
    for i, ch in enumerate(c):
        if in_str:
            if esc: esc = False
            elif ch == "\\": esc = True
            elif ch == '"': in_str = False
            continue
        if ch == '"': in_str = True
        elif ch in "{[": stack.append(ch)
        elif ch in "}]":
            if not stack: break
            stack.pop()
            last_ok = i + 1
            snapshot = (c[:last_ok], list(stack))
    if not stack or last_ok == 0:
        return c
    head, st = snapshot
    head = head.rstrip().rstrip(",")
    return head + "".join("}" if x == "{" else "]" for x in reversed(st))


def parse_json(c):
    c = c.strip()
    if c.startswith("```"):
        c = c.split("\n", 1)[1].rsplit("```", 1)[0]
    i = c.find("{")
    if i < 0:
        raise ValueError("no JSON object in answer")
    c = c[i:]
    try:
        return json.loads(c)
    except json.JSONDecodeError:
        pass
    j = c.rfind("}")
    try:
        return json.loads(c[:j + 1])
    except json.JSONDecodeError:
        pass
    try:
        r = json.loads(_repair_truncated(c))
        r["_repaired_truncated_output"] = True
        return r
    except json.JSONDecodeError as e:
        raise ValueError(f"invalid JSON: {e}")


def chat_with_schema(messages, a, progress):
    from savant import chat as _chat
    if not a.schema:
        return _chat(messages, max_tokens=a.max_tokens, reasoning_effort=a.effort, on_progress=progress,
                     metadata={"app": "contextmax-txhealth", "prompt": PROMPT_VERSION})
    rf = {"type": "json_schema", "json_schema": {"name": "regulatory_crosswalk", "strict": True, "schema": SCHEMA}}
    return _chat(messages, max_tokens=a.max_tokens, reasoning_effort=a.effort, on_progress=progress,
                 metadata={"app": "contextmax-txhealth", "prompt": PROMPT_VERSION}, response_format=rf)


if __name__ == "__main__":
    main()
