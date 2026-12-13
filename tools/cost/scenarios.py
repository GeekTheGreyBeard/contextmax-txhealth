#!/usr/bin/env python3
"""Cost scenario matrix (computed from list prices in tools/cost/prices.json and the ACTUAL Dec 12 SubQ token counts).
    python tools/cost/scenarios.py   -> runs/2026-12-12/cost/scenarios.json + docs/cost-tables.md (generated tables)
Every number here is COMPUTED. Measured numbers (live OpenAI/xAI calls) come from runs/2026-12-13/providers/."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PR = json.load(open(os.path.join(ROOT, "tools", "cost", "prices.json"))); P = PR["models"]
CELLS = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "cost", "cells.json")))["cells"]
R = os.path.join(ROOT, "runs", "2026-12-12")
MODELS = ["subq-savant-1.4", "gpt-6.3-astra", "gpt-6.2-sol", "gpt-6-luna", "claude-opus-5-5", "claude-sonnet-5-5", "grok-4.7", "grok-4.3"]
SHORT = {"subq-savant-1.4": "SubQ Savant", "gpt-6.3-astra": "GPT-6.3 Astra", "gpt-6.2-sol": "GPT-6.2 Sol", "gpt-6-luna": "GPT-6 Luna",
         "claude-opus-5-5": "Opus 5.5 (est.)", "claude-sonnet-5-5": "Sonnet 5.5 (est.)", "grok-4.7": "Grok 4.7", "grok-4.3": "Grok 4.3"}
BATCH = {"OpenAI": 0.5, "Anthropic": 0.5, "SpaceXSI (xAI)": 0.8, "SubQ": 1.0}
TESTS = ["inv", "s1", "s2", "c3"]; OF = {"inv": 22, "s1": 8, "s2": 5, "c3": 19}
Q_NEW = 2000          # tokens of new question text in a follow-up that reuses the cached prefix
EMBED_TOKENS = 4529202  # tokens in runs/2026-12-12/retrieval/chunks.jsonl (9,254 chunks, with overlap)


def usage(name):
    u = json.load(open(os.path.join(R, name, "stats.json")))["usage"]; return u["prompt_tokens"], u["completion_tokens"]


def fits(m, pin):
    return pin * P[m].get("token_factor", 1) + (32000 if P[m]["provider"].startswith("SpaceX") else 0) <= P[m]["max_input"]


def rates(m, total_in):
    p = P[m]; long_ = p.get("long_threshold") and total_in > p["long_threshold"]
    ri, ro = (p["long_in"], p["long_out"]) if long_ else (p["in"], p["out"])
    return ri, p["cached"] * ri / p["in"], ro


def call_cost(m, pin, pout, mode="plain", batch=False, write_ttl="5m"):
    """mode: plain (no caching), cold (first call that writes the cache), warm (prefix pin-Q_NEW read from cache)."""
    p = P[m]; f = p.get("token_factor", 1.0); pin = pin * f
    ri, rc, ro = rates(m, pin)
    wx = p.get("cache_write_1h_x", 2.0) if (write_ttl == "1h" and "cache_write_1h_x" in p) else p.get("cache_write_x", 1.0)
    if p["provider"] == "OpenAI" and mode == "plain": mode = "cold"     # OpenAI caching is implicit: a cold call writes at 1.25x
    if mode == "plain": c = pin * ri
    elif mode == "cold": c = pin * ri * wx
    else: c = (pin - Q_NEW) * rc + Q_NEW * ri * (wx if p["provider"] in ("OpenAI",) else 1)
    c = (c + pout * ro) / 1e6
    return c * (BATCH[p["provider"]] if batch else 1)


def cell(test, arm):
    return next(c for c in CELLS if c["test"] == test and c["arm"] == arm)


def main_io(test, arm):
    """(answer prompt, answer output, planning prompt, planning output) from the actual Dec 12 SubQ calls."""
    if arm == "Full":
        pin, pout = usage({"inv": "inventory-full", "s1": "impact-S1-full", "s2": "impact-S2-full", "c3": "checker-c3-gen"}[test])
        return pin, pout, 0, 0
    a, b = arm.split(); name = f"retr-{test}-{a}-{b}"
    if not os.path.exists(os.path.join(R, name, "stats.json")):     # c3 H 128k stream dropped: borrow A1 128k
        name = f"retr-{test}-A1-{b}"
    pin, pout = usage(name)
    pp, po = usage(f"retr-plan-{test}") if a == "A1" else (0, 0)
    return pin, pout, pp, po


def approach_cost(m, arm, mode="plain", batch=False, ttl="5m", with_plan=True):
    """Average per-query cost over the four tasks, or None if the arm doesn't fit the model."""
    tot = 0
    for t in TESTS:
        pin, pout, pp, po = main_io(t, arm)
        if not fits(m, pin): return None
        tot += call_cost(m, pin, pout, mode, batch, ttl)
        if with_plan and pp: tot += call_cost(m, pp, po, "plain", batch)   # planning prompt differs per question: never cached
    return tot / len(TESTS)


def quality(arm):
    vals = []
    for t in TESTS:
        s = str(cell(t, arm)["score"]).split("/")[0].split(" ")[0]
        try: vals.append(float(s) / OF[t])
        except ValueError: return None
    return sum(vals) / len(vals)


ARMS = ["Full", "H 32k", "H 128k", "H 512k", "A1 32k", "A1 128k", "A1 512k"]


def money(x):
    return "n/a (doesn't fit)" if x is None else (f"${x:,.2f}" if x >= 0.995 else f"${x:.3f}")


def main():
    out = {"assumptions": {"Q_NEW": Q_NEW, "EMBED_TOKENS": EMBED_TOKENS}, "per_query": {}, "cache_n": {}, "monthly": {}, "retries": {}, "planning": {}}
    md = []
    # 1. per-query cold cost by approach and model + Savant-measured quality
    md.append("### A. Cost per query, cold (no cache hit), averaged over the four tasks\n")
    md.append("| Approach | Savant quality (avg % of key) | " + " | ".join(SHORT[m] for m in MODELS) + " |")
    md.append("|---|---|" + "---|" * len(MODELS))
    for arm in ARMS:
        q = quality(arm); row = []
        for m in MODELS:
            c = approach_cost(m, arm); out["per_query"].setdefault(arm, {})[m] = c; row.append(money(c))
        md.append(f"| {arm} | {'' if q is None else f'{q:.0%}'} | " + " | ".join(row) + " |")
    md.append("\nA1 includes its planning call (priced on the same model). H 128k for the checker borrows A1 128k token counts "
              "(the Savant H 128k stream dropped). Quality: the mean, over the four tests, of score/key size for SubQ Savant's own run. "
              "c3 H 128k has no score, so that row's average is blank.\n")
    # 2. caching: cold + N follow-ups
    md.append("### B. Caching: one cold query, then N follow-ups that reuse the same prompt prefix (total $, list prices)\n")
    md.append("Follow-ups keep the same corpus or excerpt pack and change only ~2,000 tokens of question text at the end. Output per call "
              "stays at the task's measured size. For RAG this holds only when the follow-up reuses the SAME excerpts (same session, "
              "drill-down questions). A new question retrieves different excerpts and is a cold call again.\n")
    md.append("| Model | Approach | N=1 | N=10 | N=100 | N=100 with no caching | Saving at N=100 |")
    md.append("|---|---|---|---|---|---|---|")
    for m in MODELS:
        for arm in ["Full", "A1 128k", "A1 512k"]:
            cold = approach_cost(m, arm, "cold", ttl="5m", with_plan=False)
            if cold is None: continue
            warm = approach_cost(m, arm, "warm", with_plan=False)
            plain = approach_cost(m, arm, "plain", with_plan=False)
            plain_nocache = plain if P[m]["provider"] != "OpenAI" else None
            res = {n: cold + n * warm for n in (1, 10, 100)}
            base = (101 * plain) if plain_nocache is not None else None
            out["cache_n"][f"{m} {arm}"] = {"cold": cold, "warm": warm, **{f"N={n}": v for n, v in res.items()}, "no_cache_101": base}
            md.append(f"| {SHORT[m]} | {arm} | {money(res[1])} | {money(res[10])} | {money(res[100])} | "
                      f"{money(base) if base is not None else 'n/a (implicit, always on)'} | "
                      f"{(f'{1 - res[100] / base:.0%}' if base else '')} |")
    # 3. batch
    md.append("\n### C. Batch / async API (cold per-query cost, A1 128k and A1 512k)\n")
    md.append("| Model | Batch discount | A1 128k realtime | A1 128k batch | A1 512k realtime | A1 512k batch |")
    md.append("|---|---|---|---|---|---|")
    for m in MODELS:
        d = BATCH[P[m]["provider"]]
        md.append(f"| {SHORT[m]} | {'none published' if d == 1 else f'{1 - d:.0%}'} | {money(approach_cost(m, 'A1 128k'))} | "
                  f"{money(approach_cost(m, 'A1 128k', batch=True))} | {money(approach_cost(m, 'A1 512k'))} | {money(approach_cost(m, 'A1 512k', batch=True))} |")
    # 4. long-context tiers
    md.append("\n### D. Long-context surcharges (what a 512k prompt pays vs. a 128k prompt)\n")
    md.append("| Model | Threshold | Rates below (in / cached / out per 1M) | Rates above | Applies to |")
    md.append("|---|---|---|---|---|")
    for m in MODELS:
        p = P[m]
        if p.get("long_threshold"):
            md.append(f"| {SHORT[m]} | > {p['long_threshold']:,} prompt tokens | ${p['in']} / ${p['cached']} / ${p['out']} | "
                      f"${p['long_in']} / ${p['cached'] * p['long_in'] / p['in']:.2f} / ${p['long_out']} | the whole request |")
        else:
            md.append(f"| {SHORT[m]} | none | ${p['in']} / ${p['cached']} / ${p['out']} | same | — |")
    # 5. output-heavy vs light: output share of the cold cost per task
    md.append("\n### E. Where the money goes: output share of a cold A1 128k call, by task\n")
    md.append("| Model | " + " | ".join(f"{t} (out {main_io(t, 'A1 128k')[1] // 1000}k tok)" for t in TESTS) + " |")
    md.append("|---|" + "---|" * len(TESTS))
    for m in MODELS:
        row = []
        for t in TESTS:
            pin, pout, _, _ = main_io(t, "A1 128k"); tot = call_cost(m, pin, pout); o = call_cost(m, 0, pout) if True else 0
            row.append(f"{money(tot)} ({o / tot:.0%} output)")
        md.append(f"| {SHORT[m]} | " + " | ".join(row) + " |")
    # 6. retries and planning
    calls = [json.loads(l) for l in open(os.path.join(R, "calls.jsonl"))]
    fails = [c for c in calls if not c.get("ok")]
    n429 = sum("429" in str(c.get("error", "")) for c in fails); ndrop = len(fails) - n429
    md.append(f"\n### F. Retries, failures and planning overhead\n")
    md.append(f"Dec 12 log: {len(calls)} calls, {len(fails)} failed: {n429} HTTP 429 (rate limit, rejected before processing, assumed "
              f"unbilled) and {ndrop} stream that dropped mid-answer (c3 H 128k, ~124k-token prompt). Worst case a dropped stream "
              f"bills its whole prompt plus the partial output and must be resent.\n")
    md.append("| Model | One dropped 124k-prompt call (prompt only) | Same for a 3.5M full-context call | A1 planning cost per question (avg) | Planning as % of A1 128k |")
    md.append("|---|---|---|---|---|")
    for m in MODELS:
        drop = call_cost(m, 124000, 0, "plain"); dropf = call_cost(m, 3500000, 0, "plain") if fits(m, 3500000) else None
        plan = sum(call_cost(m, *usage(f"retr-plan-{t}")) for t in TESTS) / 4
        a128 = approach_cost(m, "A1 128k")
        out["retries"][m] = {"drop_124k": drop, "drop_full": dropf}; out["planning"][m] = plan
        md.append(f"| {SHORT[m]} | {money(drop)} | {money(dropf)} | {money(plan)} | {plan / a128:.0%} |")
    # 7. index cost amortised
    emb = {k: EMBED_TOKENS * v["in"] / 1e6 for k, v in PR["embeddings"].items()}
    md.append(f"\n### G. One-time index cost (embed {EMBED_TOKENS:,} chunk tokens), amortized per query\n")
    md.append("| Embedder | One-time | per query at 20 queries | at 100 | at 500 |")
    md.append("|---|---|---|---|---|")
    for k, v in emb.items():
        md.append(f"| {k} | {money(v)} | {money(v / 20)} | {money(v / 100)} | {money(v / 500)} |")
    md.append("\nQuery-side embeddings (H: one per query paragraph; A1: ~30-70 planned queries, each under 100 tokens) cost well under "
              "$0.001 per question on a hosted API. The BM25 index and the reranker ran locally. A hosted reranker is not priced here.\n")
    # 8. monthly
    md.append("### H. Monthly cost: a small clinic (20 questions/month) vs. a hospital (500 questions/month)\n")
    md.append("Mix: the four tasks equally. Clinic questions are spread out, so every call is cold. Hospital questions come in "
              "working-day bursts (~25 a day), so a full-context prefix stays warm for most calls (shown as 1 cold + 24 warm per day "
              "over 20 days). RAG questions retrieve different excerpts each time, so RAG stays cold. The index is rebuilt once a month "
              "with text-embedding-3-large ($0.59), or $0 on the local GPU.\n")
    md.append("| Model | Approach | Clinic 20/mo | Hospital 500/mo, cold | Hospital 500/mo, warm full-context prefix |")
    md.append("|---|---|---|---|---|")
    for m in MODELS:
        for arm in ["Full", "A1 32k", "A1 128k", "A1 512k"]:
            c = approach_cost(m, arm)
            if c is None: continue
            idx = 0 if arm == "Full" else emb["text-embedding-3-large"]
            clinic = 20 * c + idx; hosp = 500 * c + idx
            warmh = None
            if arm == "Full":
                cold = approach_cost(m, arm, "cold", with_plan=False); warm = approach_cost(m, arm, "warm", with_plan=False)
                warmh = 20 * (cold + 24 * warm)
            out["monthly"][f"{m} {arm}"] = {"clinic": clinic, "hospital_cold": hosp, "hospital_warm": warmh}
            md.append(f"| {SHORT[m]} | {arm} | {money(clinic)} | {money(hosp)} | {money(warmh) if warmh else '—'} |")
    json.dump(out, open(os.path.join(R, "cost", "scenarios.json"), "w"), indent=1)
    open(os.path.join(ROOT, "docs", "cost-tables.md"), "w").write(
        "# Cost tables (generated)\n\nGenerated by `tools/cost/scenarios.py` from `tools/cost/prices.json` (list prices read 2026-12-13) "
        "and the actual Dec 12 SubQ token counts. Everything here is computed, not measured. See docs/cost-comparison.md for context "
        "and the measured live results.\n\n" + "\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
