#!/usr/bin/env python3
"""Send the EXACT retrieved-excerpt prompts of the Dec 12 retrieval arms to other providers, log tokens/cost/latency,
and grade with the unchanged Dec 12 graders.

    python tools/rerun/provider_rerun.py estimate                       # cost estimate of the live plan, no calls
    python tools/rerun/provider_rerun.py run PROVIDER [--cap 24]        # run the plan for openai or xai (budget-guarded)
    python tools/rerun/provider_rerun.py one PROVIDER MODEL TEST ARM BUDGET
    python tools/rerun/provider_rerun.py grade                          # grade every provider cell -> summary.json

Prompts: tools/rerun/retrieval_rerun.answer() builds them from the same rank files (runs/2026-12-12/retrieval/rank-*.json),
so the system prompt, task text and excerpts are byte-identical to the Savant retrieval cells. Only the model changes.
A1 rankings reuse Savant's planned queries (planning is not re-run per provider).
Keys: OPENAI_API_KEY / XAI_API_KEY from the environment only; never written anywhere (all output is scrubbed).
Outputs: runs/2026-12-13/providers/<model>/retr-TEST-ARM-NNk/ and runs/2026-12-13/providers/calls.jsonl.
"""
import json, os, re, sys, threading, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE]
import retrieval_rerun as rr  # noqa: E402
import grade_retrieval as gr  # noqa: E402

TESTS = ("inv", "s1", "s2", "c3"); ARMS = ("H", "A1")
OUT = os.path.join(ROOT, "runs", "2026-12-13", "providers"); LOG = os.path.join(OUT, "calls.jsonl")
PRICES = json.load(open(os.path.join(ROOT, "tools", "cost", "prices.json")))["models"]
CELLS = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "cost", "cells.json")))["cells"]
PROV = {"openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY"),
        "xai": ("https://api.x.ai/v1/chat/completions", "XAI_API_KEY")}
MAX_OUT = {"gpt-6.2-sol": 128000, "gpt-6-luna": 128000, "grok-4.7": 128000, "grok-4.3": 128000}
# The live plan (cheapest first so the cap cuts the expensive cells, not the cheap ones).
# gpt-6.2-sol at 512k runs the A1 arm only (H+A1 at 512k alone was ~$21 at list price, over the $25 cap with the rest).
PLAN = {"openai": [("gpt-6-luna", b, ARMS) for b in (32000, 128000, 512000)] + [("gpt-6.2-sol", 32000, ARMS), ("gpt-6.2-sol", 128000, ARMS),
                   ("gpt-6.2-sol", 512000, ("A1",))],
        "xai": [("grok-4.7", 32000, ARMS), ("grok-4.7", 128000, ARMS), ("grok-4.3", 512000, ARMS)]}
# Cache probes: the same cell sent again right after the original (same prompt, same prompt_cache_key) to read cached_tokens.
REPEATS = {"openai": [("gpt-6-luna", "inv", "A1", 512000), ("gpt-6.2-sol", "inv", "A1", 128000), ("gpt-6.2-sol", "inv", "A1", 512000)],
           "xai": [("grok-4.7", "inv", "A1", 128000), ("grok-4.3", "inv", "A1", 512000)]}
_lock = threading.Lock()


def _secrets():
    return [os.environ[k] for _, k in PROV.values() if os.environ.get(k)]


def scrub(s):
    s = str(s)
    for k in _secrets(): s = s.replace(k, "[REDACTED]")
    return re.sub(r"(?i)bearer\s+[A-Za-z0-9._\-]+", "Bearer [REDACTED]", s)


def price(model, pin, pout, cached=0, written=0):
    """List-price cost. cached = tokens read from cache; written = tokens billed at the cache-write rate
    (OpenAI GPT-5.6+: 1.25x input for the default 30-minute lifetime; others: no write charge)."""
    m = PRICES[model]; long_ = m.get("long_threshold") and pin > m["long_threshold"]
    ri, ro = (m["long_in"], m["long_out"]) if long_ else (m["in"], m["out"])
    rc = m["cached"] * (ri / m["in"])
    rw = ri * m.get("cache_write_x", 1.0)
    return round(((pin - cached - written) * ri + cached * rc + written * rw + pout * ro) / 1e6, 4)


def savant_cell(test, arm, budget):
    a = f"{arm} {budget // 1000}k"
    return next((c for c in CELLS if c["test"] == test and c["arm"] == a), None)


def expected(model, test, arm, budget):
    """Estimate = Savant's actual answer-call prompt tokens + Savant's completion tokens for the cell (planning excluded)."""
    c = savant_cell(test, arm, budget)
    if not c or "main_prompt_tokens" not in c:   # c3 H 128k failed for Savant: borrow A1 128k's size
        c = savant_cell(test, "A1" if arm == "H" else "H", budget)
    pin = c["main_prompt_tokens"]
    stats = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", c["runs"][0], "stats.json")))
    pout = stats["usage"]["completion_tokens"]
    auto_write = PRICES[model]["provider"] == "OpenAI"      # implicit caching writes the prefix at 1.25x on a cold call
    return pin, pout, price(model, pin, pout, written=pin if auto_write else 0)


def fits(model, pin):
    m = PRICES[model]
    return pin + (32000 if m["provider"].startswith("SpaceX") else 0) <= m["max_input"]


def _post(provider, model, msgs, max_out, name, cache_key):
    url, key = PROV[provider]
    body = {"model": model, "messages": msgs, "stream": True, "stream_options": {"include_usage": True},
            "max_completion_tokens": max_out, "reasoning_effort": "high"}
    hdr = {"Content-Type": "application/json"}
    if provider == "openai": body["prompt_cache_key"] = cache_key
    else: hdr["x-grok-conv-id"] = cache_key
    data = json.dumps(body).encode()
    for attempt in range(6):
        req = urllib.request.Request(url, data=data, headers={**hdr, "Authorization": "Bearer " + os.environ[key]})
        t0 = time.time(); first = None; content = []; reasoning = []; usage = None; finish = None; rid = None
        try:
            with urllib.request.urlopen(req, timeout=3600) as r:
                for raw in r:
                    line = raw.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"): continue
                    p = line[5:].strip()
                    if p == "[DONE]": break
                    ev = json.loads(p); rid = ev.get("id", rid)
                    if ev.get("usage"): usage = ev["usage"]
                    for ch in ev.get("choices") or []:
                        d = ch.get("delta") or {}
                        if d.get("content"):
                            first = first or time.time(); content.append(d["content"])
                        if d.get("reasoning_content"): reasoning.append(d["reasoning_content"])
                        finish = ch.get("finish_reason") or finish
            return {"content": "".join(content), "reasoning": "".join(reasoning), "usage": usage, "finish_reason": finish, "id": rid,
                    "timings": {"total_s": round(time.time() - t0, 1), "ttft_s": round(first - t0, 1) if first else None}}
        except urllib.error.HTTPError as e:
            msg = scrub(e.read().decode("utf-8", "replace"))[:1500]
            if e.code in (429, 500, 502, 503) and attempt < 5:
                print(f"{name}: HTTP {e.code}, retry {attempt + 1}: {msg[:200]}", file=sys.stderr, flush=True); time.sleep(30 * (attempt + 1)); continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")


def make_call(provider, model, suffix=""):
    def call(name, system, user, max_tokens=120000, effort="high", meta=None):
        cache_key = f"cmx-{name}"
        out = os.path.join(rr.RUNS, name); os.makedirs(out, exist_ok=True)   # repeats live under <model>/repeat/
        rec = {"name": name, "provider": provider, "model": model, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
               "max_tokens": min(max_tokens, MAX_OUT[model]), "reasoning_effort": "high",
               **{k: v for k, v in (meta or {}).items() if k != "retrieval_info"}}
        try:
            r = _post(provider, model, [{"role": "system", "content": system}, {"role": "user", "content": user}], rec["max_tokens"], name, cache_key)
        except Exception as e:
            rec.update({"ok": False, "error": scrub(e)[:2000]})
            with _lock, open(LOG, "a") as fh: fh.write(scrub(json.dumps(rec)) + "\n")
            open(os.path.join(out, "error.json"), "w").write(scrub(json.dumps(rec, indent=1)))
            raise
        u = r["usage"] or {}
        det = u.get("prompt_tokens_details") or {}
        reasoning = (u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0
        # xAI reports reasoning_tokens OUTSIDE completion_tokens (OpenAI includes them); both bill at the output rate
        billed_out = u.get("completion_tokens", 0) + (reasoning if provider == "xai" else 0)
        cached = det.get("cached_tokens") or 0; written = det.get("cache_write_tokens") or 0
        rec.update({"ok": True, "finish_reason": r["finish_reason"], "usage": u, "timings": r["timings"], "id": r["id"],
                    "cached_tokens": cached, "cache_write_tokens": written,
                    "billed_output_tokens": billed_out, "repeat": bool(suffix),
                    "cost_usd": price(model, u.get("prompt_tokens", 0), billed_out, cached, written),
                    "cost_source": "list-price computation from API usage"})
        if u.get("cost_in_usd_ticks") is not None:      # xAI returns the billed amount (1e10 ticks = $1)
            rec["cost_usd_billed"] = round(u["cost_in_usd_ticks"] / 1e10, 4)
        for fn, txt in (("raw_content.txt", r["content"]), ("reasoning.txt", r["reasoning"]), ("stats.json", json.dumps(rec, indent=1))):
            open(os.path.join(out, fn), "w", encoding="utf-8").write(scrub(txt))
        with _lock, open(LOG, "a") as fh: fh.write(scrub(json.dumps(rec)) + "\n")
        print(f"{model} {name}: in={u.get('prompt_tokens')} cached={cached} written={written} out={billed_out} ${rec['cost_usd']} billed={rec.get('cost_usd_billed')} {r['timings']['total_s']}s "
              f"finish={r['finish_reason']}", flush=True)
        return r["content"], rec
    return call


def one(provider, model, test, arm, budget, suffix=""):
    rr.call = make_call(provider, model, suffix)            # retrieval_rerun.answer() looks up `call` and RUNS at call time
    rr.RUNS = os.path.join(OUT, model, "repeat") if suffix else os.path.join(OUT, model)
    rr.answer(test, arm, budget)


def spent(provider):
    if not os.path.exists(LOG): return 0.0
    tot = 0.0
    for l in open(LOG):
        r = json.loads(l)
        if r.get("provider") == provider: tot += r.get("cost_usd_billed", r.get("cost_usd", 0)) or 0
    return tot


def done(model, test, arm, budget):
    return os.path.exists(os.path.join(OUT, model, f"retr-{test}-{arm}-{budget // 1000}k", "stats.json"))


def plan_cells(provider):
    for model, b, arms in PLAN[provider]:
        for t in TESTS:
            for a in arms:
                pin, pout, est = expected(model, t, a, b)
                yield model, t, a, b, pin, pout, est, fits(model, pin)


def estimate():
    rep = {}
    for p in PLAN:
        rows = list(plan_cells(p)); tot = sum(r[6] for r in rows if r[7])
        by = {}
        for r in rows:
            k = f"{r[0]} {r[3] // 1000}k"; by[k] = round(by.get(k, 0) + (r[6] if r[7] else 0), 3)
        rep[p] = {"cells": sum(r[7] for r in rows), "skipped_no_fit": [f"{r[0]} {r[1]} {r[2]} {r[3]//1000}k" for r in rows if not r[7]],
                  "estimate_usd": round(tot, 2), "by_model_budget": by}
    os.makedirs(OUT, exist_ok=True); json.dump(rep, open(os.path.join(OUT, "estimate.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))
    return rep


def run(provider, cap, models=None, workers=4):
    cells = [r for r in plan_cells(provider) if r[7] and not done(r[0], r[1], r[2], r[3]) and (not models or r[0] in models)]
    reserved = [0.0]

    def go(r):
        model, t, a, b, pin, pout, est, _ = r
        worst = price(model, pin, max(pout * 2, 30000), written=pin)
        with _lock:
            if spent(provider) + reserved[0] + worst > cap:
                print(f"SKIP {model} {t} {a} {b//1000}k: would pass cap (spent {spent(provider):.2f}, reserved {reserved[0]:.2f})", flush=True); return
            reserved[0] += worst
        try: one(provider, model, t, a, b)
        except Exception as e: print(f"FAIL {model} {t} {a} {b//1000}k: {scrub(e)[:300]}", flush=True)
        finally:
            with _lock: reserved[0] -= worst
    # cheapest model/budget groups first; within a group run in parallel
    groups = {}
    for r in cells: groups.setdefault((r[0], r[3]), []).append(r)
    def repeats(model, b):
        # cache probes, sent right after their original cell finished (inside OpenAI's 30-minute default lifetime)
        for m, t, a, bb in REPEATS[provider]:
            if (m, bb) != (model, b) or not done(m, t, a, bb) or os.path.exists(os.path.join(OUT, m, "repeat", f"retr-{t}-{a}-{bb // 1000}k", "stats.json")): continue
            pin, pout, est = expected(m, t, a, bb)
            if spent(provider) + price(m, pin, max(pout * 2, 30000)) > cap: print(f"SKIP repeat {m} {t} {a} {bb//1000}k (cap)", flush=True); continue
            try: one(provider, m, t, a, bb, suffix="-repeat")
            except Exception as e: print(f"FAIL repeat {m}: {scrub(e)[:300]}", flush=True)
    for key in sorted(groups, key=lambda k: sum(x[6] for x in groups[k])):
        with ThreadPoolExecutor(workers) as ex: list(ex.map(go, groups[key]))
        repeats(*key)
    for m, t, a, bb in REPEATS[provider]:
        if not models or m in models: repeats(m, bb)
    print(f"{provider} spent ${spent(provider):.2f} (cap ${cap})")


def grade():
    rows = {}; orig_runs = gr.RUNS; orig_pf = gr.patch_fail

    def pf(d):     # the S1/S2 patch check applies the diff to the Dec 12 checker, which lives under runs/2026-12-12
        saved = gr.RUNS; gr.RUNS = orig_runs
        try: return orig_pf(d)
        finally: gr.RUNS = saved
    gr.patch_fail = pf
    for model in sorted(os.listdir(OUT)):
        md = os.path.join(OUT, model)
        if not os.path.isdir(md): continue
        for name in sorted(os.listdir(md)):
            d = os.path.join(md, name)
            if not name.startswith("retr-") or name.endswith(("-exec", "-repair", "-repeat")) or not os.path.exists(os.path.join(d, "stats.json")): continue
            test = name.split("-")[1]
            gr.RUNS = md          # graders take directories; checker cells execute under <model>/<name>-exec
            row = gr.grade_one(name, test, repair=False)
            st = json.load(open(os.path.join(d, "stats.json"))); row["cost_usd"] = st.get("cost_usd"); row["finish_reason"] = st.get("finish_reason")
            rows[f"{model}/{name}"] = row; print(model, name, json.dumps(row)[:240], flush=True)
    json.dump(rows, open(os.path.join(OUT, "summary.json"), "w"), indent=1)


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "estimate": estimate()
    elif c == "run":
        a = sys.argv
        run(a[2], float(a[a.index("--cap") + 1]) if "--cap" in a else 24.0,
            a[a.index("--models") + 1].split(",") if "--models" in a else None, int(a[a.index("--workers") + 1]) if "--workers" in a else 4)
    elif c == "one": one(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], int(sys.argv[6]))
    elif c == "grade": grade()
