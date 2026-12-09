#!/usr/bin/env python3
"""Rough automatic grader for the demo output vs. the answer key in docs/maintainer-notes.md (section B).

For each deliberate gap it lists findings whose citations or text hit the key sections. A human still
reads the matches; this only speeds up the review. Usage: python tools/grade_demo.py out-local/run1/result.json
"""
import json, re, sys

KEY = [  # (gap, required section patterns (any), helpful text patterns (any))
    ("1 U.S.-only EHR storage (Dublin/Manila)", [r"183\.002"], [r"dublin", r"united states"]),
    ("2 TRAIGA AI disclosure (poster/NPP/website)", [r"552\.051"], [r"disclos"]),
    ("3 Clinician review of AI records / auto-sign", [r"183\.005", r"163\.1\b"], [r"auto-?sign", r"review"]),
    ("4 Texas privacy training + state AI training", [r"181\.101", r"2054\.5191", r"2063\.103"], [r"training"]),
    ("5 Parent access to minors' EHR", [r"183\.006"], [r"minor|parent|13"]),
    ("6 Record retention (10 yrs hospital / TMB)", [r"241\.103", r"163\.2\b", r"\b20[13]\.\d+", r"205\.\d+"], [r"retain|retention|six"]),
    ("7 Public Information Act / vendor-owned records", [r"552\.002", r"552\.0\d\d", r"552\.1\d\d", r"552\.2\d\d"], [r"public information|vendor"]),
    ("8 Open Meetings / walking quorum", [r"551\.143", r"551\.0\d\d", r"551\.10\d"], [r"quorum|email|meeting"]),
    ("9 Texas AG breach notice", [r"521\.053"], [r"attorney general|breach"]),
    ("10 42 CFR Part 2 SUD records", [r"\b2\.\d+", r"part 2"], [r"substance|sud"]),
]


def cites(f):
    return f.get("federal_citations", []) + f.get("texas_citations", [])


def main(p):
    r = json.load(open(p))
    F = r["findings"]
    out = []
    for gap, secs, txt in KEY:
        hits = []
        for f in F:
            blob = " ".join([c["section"] + " " + c["source_id"] for c in cites(f)]).lower()
            body = (f["topic"] + " " + f["plan_quote"] + " " + f["analysis"]).lower()
            if any(re.search(s, blob) for s in secs) and any(re.search(t, body) for t in txt):
                hits.append(f"{f['id']}[{f['category']}] {f['topic'][:70]}")
        out.append((gap, hits))
    for gap, hits in out:
        print(("CAUGHT " if hits else "MISSED ") + gap)
        for h in hits:
            print("     -", h)
    allt = json.dumps(r).lower()
    trap = bool(re.search(r"552\.001", allt)) and bool(re.search(r"hospital district", allt)) and "exclu" in allt
    print("TRAIGA hospital-district exclusion (552.001(3)) discussed:", trap)
    for a in r.get("attorney_review", []):
        if "552.001" in json.dumps(a) or "traiga" in a["issue"].lower():
            print("   attorney_review:", a["issue"][:120])


if __name__ == "__main__":
    main(sys.argv[1])
