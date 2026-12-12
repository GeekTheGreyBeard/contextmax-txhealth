#!/usr/bin/env python3
"""Grade a change-impact rerun: python tools/rerun/grade_impact.py S1|S2 runs/2026-12-12/NAME
A key spot is found when an output spot has the same target and its location+change+replacement matches the key words.
Also: real_status labelled (S1 mentions 'proposed', S2 mentions 'final' and not in force), citations verbatim via src/verify.py."""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
from verify import check_quote  # noqa: E402

scen, out = sys.argv[1], sys.argv[2]
key = [k for k in json.load(open(os.path.join(ROOT, "docs", "change-impact-rerun-key.json")))["spots"] if k["scen"] == scen]
res = json.load(open(os.path.join(out, "result.json")))
spots = res.get("spots", [])
found = [k["id"] for k in key if any(s.get("target") == k["target"] and re.search(k["words"], " ".join(str(s.get(x, "")) for x in ("location", "change", "replacement")), re.I) for s in spots)]
q = [check_quote(c.get("source_id", ""), c.get("quote", ""))[0] for s in spots for c in s.get("citations", [])]
st = res.get("real_status", "")
rep = {"scenario": scen, "found": len(found), "of": len(key), "found_ids": found, "spots_listed": len(spots),
       "by_where": {w: sum(s.get("where") == w for s in spots) for w in ("policy", "corpus", "code")},
       "status_ok": bool(re.search("propos", st, re.I)) if scen == "S1" else bool(re.search("final", st, re.I)),
       "verbatim": sum(x in ("exact", "near") for x in q), "citations": len(q), "patch_chars": len(res.get("checker_patch", ""))}
print(json.dumps(rep)); json.dump(rep, open(os.path.join(out, "grade.json"), "w"), indent=1)
