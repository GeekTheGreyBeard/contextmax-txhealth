#!/usr/bin/env python3
"""Extra c3 metrics for a checker-exec dir: findings with empty plan_quote, plan_quote verbatim, bad_source citations.
    python tools/checker/c3_metrics.py EXEC_DIR   -> prints JSON, writes EXEC_DIR/c3-metrics.json"""
import json, os, sys
d = sys.argv[1]; tot = empty = notv = bad = cites = 0; per = {}
for stem in sorted(os.listdir(d)):
    p = os.path.join(d, stem, "result.json")
    if not os.path.exists(p): continue
    r = json.load(open(p)); v = json.load(open(os.path.join(d, stem, "stats.json")))["verification"]
    f = r.get("findings", []); e = sum(1 for x in f if not x.get("plan_quote", "").strip())
    per[stem] = {"findings": len(f), "empty_plan_quote": e, "bad_source": v["citations"]["bad_source"], "citations": v["citations"]["total"]}
    tot += len(f); empty += e; bad += v["citations"]["bad_source"]; cites += v["citations"]["total"]
    notv += v.get("plan_quotes_not_verbatim", 0)
out = {"findings": tot, "empty_plan_quote": empty, "plan_quotes_not_verbatim": notv, "bad_source": bad, "citations": cites, "per_input": per}
print(json.dumps({k: v for k, v in out.items() if k != "per_input"})); json.dump(out, open(os.path.join(d, "c3-metrics.json"), "w"), indent=1)
