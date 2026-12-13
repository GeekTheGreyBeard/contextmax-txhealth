#!/usr/bin/env python3
"""Build the full-context vs retrieval table (markdown + video-table.json) from the graded runs."""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); RUNS = os.path.join(ROOT, "runs", "2026-12-12")
PY = os.path.join(ROOT, ".venv", "bin", "python")
ARMS = [("H", 32), ("H", 128), ("H", 512), ("A1", 32), ("A1", 128), ("A1", 512)]


def lj(out):
    for l in reversed(out.strip().splitlines()):
        if l.startswith("{"): return json.loads(l)


def inv(d):
    if not os.path.exists(os.path.join(d, "stats.json")): return None
    g = lj(subprocess.run([PY, "tools/rerun/grade_inventory.py", d], cwd=ROOT, capture_output=True, text=True).stdout)
    return g and f'{g["found"]}/{g["of"]}'


def imp(d, s):
    if not os.path.exists(os.path.join(d, "result.json")): return None
    g = lj(subprocess.run([PY, "tools/rerun/grade_impact.py", s, d], cwd=ROOT, capture_output=True, text=True).stdout)
    return g and f'{g["found"]}/{g["of"]}'


def chk(name):
    p = os.path.join(RUNS, name, "retrieval-grade.json")
    if not os.path.exists(p): return None
    r = json.load(open(p)); a = r.get("as_generated"); b = r.get("repaired")
    if b: return f'{b["score"]:g} (rep.)'
    if a and a["all_ok"]: return f'{a["score"]:g}'
    return f'{a["score"]:g}*' if a else "no code"


rows = [("Inventory (of 22)", inv(os.path.join(RUNS, "inventory-full")), lambda a, b: inv(os.path.join(RUNS, f"retr-inv-{a}-{b}k"))),
        ("What-if S1 (of 8)", imp(os.path.join(RUNS, "impact-S1-full"), "S1"), lambda a, b: imp(os.path.join(RUNS, f"retr-s1-{a}-{b}k"), "S1")),
        ("What-if S2 (of 5)", imp(os.path.join(RUNS, "impact-S2-full"), "S2"), lambda a, b: imp(os.path.join(RUNS, f"retr-s2-{a}-{b}k"), "S2")),
        ("Checker c3 (of 19)", "13.5 (rep.)", lambda a, b: chk(f"retr-c3-{a}-{b}k"))]
table = [[r[0], r[1]] + [(r[2](a, b) or "pending") for a, b in ARMS] for r in rows]
cols = ["Test", "Full", "H 32k", "H 128k", "H 512k", "A1 32k", "A1 128k", "A1 512k"]
md = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n" + "\n".join("| " + " | ".join(r) + " |" for r in table)
print(md)
json.dump({"cols": cols, "rows": table}, open(os.path.join(RUNS, "retrieval", "table.json"), "w"), indent=1)
