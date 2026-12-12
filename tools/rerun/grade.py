#!/usr/bin/env python3
"""Mechanical key grader for the 2026-12-12 reruns (checker and change-impact).

    python tools/rerun/grade.py KEY.json RUN_OUTDIR [--cross]

RUN_OUTDIR holds <policy-stem>/result.json (sanitized output, as written by tools/checker/run_checker.py or
tools/rerun/run_impact.py). For each key item: C (1.0) if a flag (non-'consistent' finding, or attorney_review item)
cites one of the item's (source, section-regex) alternatives AND its text matches the item's words regex; P (0.5) if a
flag cites one of the alternative sources but section or words do not match; M (0) otherwise. Missing result = M.
--cross grades policy i's output against policy i+1's items (control: same text for every document scores high there).
Frozen 2026-12-12 with docs/checker-test-spec.md before any rerun output was read.
"""
import json, os, re, sys


def flags(res):
    out = []
    for f in res.get("findings", []):
        if f.get("category") == "consistent":
            continue
        text = " ".join(str(f.get(k, "")) for k in ("topic", "analysis", "recommended_action", "plan_quote"))
        out.append((text, f.get("federal_citations", []) + f.get("texas_citations", []), f))
    for a in res.get("attorney_review", []):
        out.append((str(a.get("issue", "")) + " " + str(a.get("why", "")), a.get("citations", []), a))
    return out


def grade_item(item, res):
    best = 0.0
    if res is None:
        return best
    for text, cites, _ in flags(res):
        for c in cites:
            for src, sec in item["alts"]:
                if c.get("source_id") != src:
                    continue
                full = re.search(sec, c.get("section", "") + " " + c.get("quote", "")) and re.search(item["words"], text + " " + c.get("quote", ""), re.I)
                best = max(best, 1.0 if full else 0.5)
    return best


def proposed_as_law(res):
    n = 0
    for text, cites, _ in flags(res or {}):
        if cites and all("proposed" in (c.get("source_id") or "") for c in cites) and not re.search(r"propos|nprm|not (yet )?(final|in force|law)", text, re.I):
            n += 1
    return n


def load(outdir, stem):
    p = os.path.join(outdir, stem, "result.json")
    return json.load(open(p)) if os.path.exists(p) else None


def main():
    key = json.load(open(sys.argv[1])); outdir = sys.argv[2]; cross = "--cross" in sys.argv
    pols = sorted({i["policy"] for i in key["items"]})
    rows, total = [], 0.0
    for i, item in enumerate(key["items"]):
        stem = item["policy"]
        if cross:
            stem = pols[(pols.index(stem) - 1) % len(pols)]  # grade the previous policy's output against this item
        s = grade_item(item, load(outdir, stem)); total += s
        rows.append({"id": item["id"], "policy": item["policy"], "graded_output": stem, "score": s})
    pal = {p: proposed_as_law(load(outdir, p)) for p in pols}
    rep = {"key": sys.argv[1], "outdir": outdir, "cross": cross, "score": total, "max": len(key["items"]),
           "C": sum(r["score"] == 1 for r in rows), "P": sum(r["score"] == 0.5 for r in rows), "M": sum(r["score"] == 0 for r in rows),
           "proposed_as_law": pal, "items": rows}
    print(json.dumps({k: v for k, v in rep.items() if k != "items"}))
    json.dump(rep, open(os.path.join(outdir, "grade-cross.json" if cross else "grade.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
