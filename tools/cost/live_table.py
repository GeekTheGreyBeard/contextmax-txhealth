#!/usr/bin/env python3
"""MEASURED live results: runs/2026-12-13/providers/{calls.jsonl,summary.json} -> docs/cost-live.md"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
D = os.path.join(ROOT, "runs", "2026-12-13", "providers")
calls = [json.loads(l) for l in open(os.path.join(D, "calls.jsonl"))] if os.path.exists(os.path.join(D, "calls.jsonl")) else []
summ = json.load(open(os.path.join(D, "summary.json"))) if os.path.exists(os.path.join(D, "summary.json")) else {}
SAV = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "cost", "cells.json")))["cells"]
OF = {"inv": 22, "s1": 8, "s2": 5, "c3": 19}


def score(row, test):
    if not row: return "not graded"
    if test in ("inv", "s1", "s2"):
        return f'{row["found"]}/{row["of"]}' if "found" in row else row.get("error", "?")
    g = row.get("as_generated")
    if not g: return row.get("error", "?")
    return f'{g["score"]:g}' + ("" if g["all_ok"] else f'* (ran {g["ran"]})')


md = ["# Live provider results (MEASURED)\n",
      "Same retrieved-excerpt prompts as SubQ Savant's Dec 12 retrieval cells, sent on 2026-12-13 by `tools/rerun/provider_rerun.py`, "
      "graded with the unchanged Dec 12 graders. Tokens come from each API's usage block. `$ list` = list price x reported tokens "
      "(OpenAI cache writes at 1.25x when reported). `$ billed` = the xAI-reported `cost_in_usd_ticks` (OpenAI does not return a "
      "cost). Checker scores marked * crashed on some inputs (no repair call was made for other providers).\n",
      "| Model | Cell | Score | SubQ Savant score | Prompt tok | Cached tok | Output tok (incl. reasoning) | Seconds | $ list | $ billed |",
      "|---|---|---|---|---|---|---|---|---|---|"]
tot = {}
for c in calls:
    m = c["model"]; tot.setdefault(m, [0, 0, 0])
    if c.get("ok"):
        tot[m][0] += c.get("cost_usd", 0); tot[m][1] += c.get("cost_usd_billed") or 0; tot[m][2] += 1
    if not c.get("ok") or c.get("repeat"): continue
    name = c["name"]; t, a, b = name.split("-")[1:4]
    sav = next((x for x in SAV if x["test"] == t and x["arm"] == f"{a} {b}"), {}).get("score", "")
    u = c["usage"]
    md.append(f'| {m} | {t} {a} {b} | {score(summ.get(f"{m}/{name}"), t)} | {sav} | {u.get("prompt_tokens", 0):,} | {c.get("cached_tokens", 0):,} | '
              f'{c.get("billed_output_tokens", 0):,} | {c["timings"]["total_s"]} | ${c["cost_usd"]:.3f} | '
              f'{"" if c.get("cost_usd_billed") is None else "$%.3f" % c["cost_usd_billed"]} |')
md += ["\n## Cache probes (MEASURED): the same request sent again right after the original\n",
       "| Model | Cell | First call cached / prompt | Repeat cached / prompt | Repeat cache-write tok | First $ | Repeat $ | Seconds first / repeat |",
       "|---|---|---|---|---|---|---|---|"]
for c in calls:
    if not c.get("repeat") or not c.get("ok"): continue
    o = next((x for x in calls if x.get("ok") and not x.get("repeat") and x["name"] == c["name"] and x["model"] == c["model"]), None)
    if not o: continue
    f = lambda r: r.get("cost_usd_billed") if r.get("cost_usd_billed") is not None else r["cost_usd"]
    md.append(f'| {c["model"]} | {c["name"][5:]} | {o.get("cached_tokens", 0):,} / {o["usage"]["prompt_tokens"]:,} | '
              f'{c.get("cached_tokens", 0):,} / {c["usage"]["prompt_tokens"]:,} | {c.get("cache_write_tokens", 0):,} | ${f(o):.3f} | ${f(c):.3f} | '
              f'{o["timings"]["total_s"]} / {c["timings"]["total_s"]} |')
fails = [c for c in calls if not c.get("ok")]
md += ["\n## Spend (MEASURED)\n", "| Model | Calls OK | $ list | $ billed (xAI) |", "|---|---|---|---|"]
for m, (a, b, n) in tot.items():
    md.append(f"| {m} | {n} | ${a:.2f} | {'' if not b else f'${b:.2f}'} |")
md.append(f"\nFailed calls: {len(fails)}" + "".join(f"\n- {c['model']} {c['name']}: {str(c.get('error'))[:160]}" for c in fails))
open(os.path.join(ROOT, "docs", "cost-live.md"), "w").write("\n".join(md) + "\n")
print("\n".join(md))


# ---- compact summary for docs/cost-comparison.md (MEASURED) ----
def frac(row, t):
    if not row: return None
    if t in ("inv", "s1", "s2"): return row["found"] / row["of"] if "found" in row else None
    g = row.get("as_generated"); return (g["score"] / OF[t]) if g else None


agg = {}
for c in calls:
    if not c.get("ok") or c.get("repeat"): continue
    t, a, b = c["name"].split("-")[1:4]; k = (c["model"], f"{a} {b}")
    f = frac(summ.get(f'{c["model"]}/{c["name"]}'), t)
    sav = next((x for x in SAV if x["test"] == t and x["arm"] == f"{a} {b}"), {}).get("score", "")
    try: sf = float(str(sav).split("/")[0].split(" ")[0]) / OF[t]
    except ValueError: sf = None
    e = agg.setdefault(k, {"n": 0, "cost": 0, "q": [], "sq": [], "tests": []})
    e["n"] += 1; e["cost"] += c.get("cost_usd_billed") or c["cost_usd"]; e["tests"].append(t)
    if f is not None and sf is not None: e["q"].append(f); e["sq"].append(sf)
lines = ["| Model | Cell | Tests run | Avg $ per question (measured) | Avg score, this model | Savant on the same tests |", "|---|---|---|---|---|---|"]
for (m, arm), e in sorted(agg.items()):
    q = f'{sum(e["q"]) / len(e["q"]):.0%}' if e["q"] else "—"; sq = f'{sum(e["sq"]) / len(e["sq"]):.0%}' if e["sq"] else "—"
    lines.append(f'| {m} | {arm} | {e["n"]} ({", ".join(sorted(e["tests"]))}) | ${e["cost"] / e["n"]:.3f} | {q} | {sq} |')
open(os.path.join(D, "live-summary.md"), "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
