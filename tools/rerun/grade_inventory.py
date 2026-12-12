#!/usr/bin/env python3
"""Grade an inventory rerun against docs/inventory-rerun-key.json (frozen before any output).

    python tools/rerun/grade_inventory.py runs/2026-12-12/NAME
A key clock is found when one listed clock has the key source, a section matching the key regex, and a value/quote
matching the key's value regex (one-to-one: each listed clock credits at most one key clock). Status correct = listed
status equals the key status. Disagreements: credited when an entry mentions both key sections' numbers (regex).
Citations are checked with src/verify.py (exact/near = verbatim).
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
from verify import check_quote  # noqa: E402


def main():
    out = sys.argv[1]; key = json.load(open(os.path.join(ROOT, "docs", "inventory-rerun-key.json")))
    p = os.path.join(out, "result.json")
    if not os.path.exists(p):
        print(json.dumps({"parsed": False})); return
    res = json.load(open(p)); clocks = res.get("clocks", []); used = set(); rows = []
    for k in key["clocks"]:
        hit = None
        for i, c in enumerate(clocks):
            if i in used or c.get("source_id") != k["source"]: continue
            if re.search(k["section"], str(c.get("section", "")) + " " + str(c.get("quote", ""))) and \
               re.search(k["value"], str(c.get("value", "")) + " " + str(c.get("quote", "")), re.I):
                hit = i; break
        if hit is not None: used.add(hit)
        rows.append({"id": k["id"], "tier": k["tier"], "found": hit is not None,
                     "status_ok": hit is not None and clocks[hit].get("status") == k["status"]})
    q = [check_quote(c.get("source_id", ""), c.get("quote", ""))[0] for c in clocks]
    dis = res.get("disagreements", []); dtext = [json.dumps(d) for d in dis]
    drows = [{"id": d["id"], "found": any(all(re.search(x, t, re.I) for x in d["all"]) for t in dtext)} for d in key["disagreements"]]
    pend = sum(1 for c in clocks if c.get("source_id", "").startswith("L1-fr-proposed") and c.get("status") == "in_force")
    rep = {"listed": len(clocks), "found": sum(r["found"] for r in rows), "of": len(rows),
           "tierA": f'{sum(r["found"] for r in rows if r["tier"] == "A")}/{sum(r["tier"] == "A" for r in rows)}',
           "tierB": f'{sum(r["found"] for r in rows if r["tier"] == "B")}/{sum(r["tier"] == "B" for r in rows)}',
           "status_ok": sum(r["status_ok"] for r in rows), "verbatim": sum(s in ("exact", "near") for s in q), "citations": len(q),
           "disagreements": f'{sum(d["found"] for d in drows)}/{len(drows)}', "proposed_as_in_force": pend, "items": rows, "dis": drows}
    print(json.dumps({k: v for k, v in rep.items() if k not in ("items", "dis")}))
    json.dump(rep, open(os.path.join(out, "grade.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
