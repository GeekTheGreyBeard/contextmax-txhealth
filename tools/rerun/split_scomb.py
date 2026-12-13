#!/usr/bin/env python3
"""Split the combined S1/S2 ranking (one de-duplicated GPU job; each query is ranked independently, so this equals
running the four query sets separately) into rank-s1-H, rank-s2-H, rank-s1-A1, rank-s2-A1."""
import json, os
RD = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "runs", "2026-12-12", "retrieval")
R = json.load(open(os.path.join(RD, "rank-scomb.json"))); M = json.load(open(os.path.join(RD, "q-scomb-map.json")))
for k, pairs in M.items():
    out = {kk: v for kk, v in R.items() if kk not in ("queries", "hybrid_no_rerank", "scores", "variant")}
    out["variant"] = k; out["combined_from"] = "rank-scomb.json"
    out["queries"] = {q: R["queries"][u] for q, u in pairs}
    out["scores"] = {q: R["scores"][u] for q, u in pairs}
    json.dump(out, open(os.path.join(RD, f"rank-{k}.json"), "w")); print(k, len(pairs))
