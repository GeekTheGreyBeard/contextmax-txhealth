#!/usr/bin/env python3
"""First-pass grading by controlling citation. C = a non-'consistent' finding on the item's topic cites the controlling
Texas section; P = the controlling section is only named in prose, or the finding is on topic but cites only federal/
other law; M = no on-topic finding. I then read every P/M and every C whose wording could be wrong, and override by hand
(overrides are listed in docs/baseline-comparison.md)."""
import json, re, sys
CTRL = {"doc1": [("1 US-only storage", r"Dublin|Ireland|offshore|outside the United States", r"183\.002"),
                 ("2 TRAIGA/AI disclosure", r"TRAIGA|552\.0|website|notice|disclos", r"552\.051"),
                 ("3 clinician review", r"auto-?sign|review|one-click|single click|acknowledg", r"183\.005\(a\)|163\.1"),
                 ("4 training", r"train", r"181\.101|2054\.5191"),
                 ("5 minors' portal", r"minor|adolescent|parent", r"183\.006"),
                 ("6 retention", r"retention|six.year|purge", r"241\.103|163\.2"),
                 ("7 vendor-held public info", r"public information|vendor ownership|owner", r"552\.002|552\.021|552\.0\d\d|552\.1\d\d"),
                 ("8 open meetings", r"board|serial|quorum|email", r"551\.\d+"),
                 ("9 TX AG breach notice", r"breach", r"521\.053"),
                 ("10 Part 2", r"part 2|SUD|substance", r"\b2\.(?:11|13|22|31)")],
        "doc2": [("A1 access deadline", r"30.day|timeline|deadline|access", r"181\.102|241\.154\(a\)|159\.006"),
                 ("A2 fees", r"fee", r"241\.154\(b|241\.154\(d"),
                 ("A3 HIE notice", r"HIE|health information exchange", r"181\.154"),
                 ("A4 parent proxy", r"proxy|parent|minor|age 12", r"183\.006"),
                 ("A5 AskMDH/AI", r"AskMDH|Maddie|AI ", r"552\.051|2054\.711|183\.005"),
                 ("A6 offshore", r"offshore|overseas|subcontract", r"183\.002"),
                 ("A8 vendor contract", r"contract", r"552\.0222|552\.022|552\.305|552\.110"),
                 ("A9 training", r"train", r"181\.101|2054\.5191"),
                 ("B10 subpoena", r"subpoena", r"164\.512\(e\)|2\.61|159\.0\d\d|241\.153"),
                 ("B11 deceased", r"deceased|spouse|adult child", r"241\.151|164\.502\(g\)|159\.005|611\.004"),
                 ("B12 law enforcement", r"law.enforcement|verbal|officer", r"164\.512\(f\)|159\.004|241\.153|611\.004"),
                 ("B13 recordings", r"recording", r"164\.524\(a\)\(1\)|241\.151\(2\)"),
                 ("B14 PIA request methods", r"text|social|personal email|methods", r"552\.234"),
                 ("B15 PIA fees", r"public information.*(fee|charge)|charges? for public", r"552\.261|552\.262")]}
def grade(doc, d):
    r = json.load(open(f"{d}/result.json")); out = []
    for lab, topic, ctrl in CTRL[doc]:
        best = "M"; ev = ""
        for f in r["findings"]:
            cites = " ".join(c["section"] for c in f.get("federal_citations", []) + f.get("texas_citations", []))
            blob = f["topic"] + " " + f.get("plan_quote", "") + " " + f["analysis"]
            if not re.search(topic, blob, re.I): continue
            if f["category"] == "consistent" and lab[0] != "B": continue
            if re.search(ctrl, cites) and (not lab.startswith("B14") or re.search(r"designat|posted|post the|sign required|Internet website", f["analysis"], re.I)):
                best, ev = "C", f["id"]; break
            if re.search(ctrl, f["analysis"]) and best != "C":
                best, ev = "P", f["id"] + "(prose)"
            elif best == "M":
                best, ev = "P", f["id"] + "(topic, no controlling cite)"
        out.append((lab, best, ev))
    return out
if __name__ == "__main__":
    doc = sys.argv[1]
    for d in sys.argv[2:]:
        g = grade(doc, d); c = sum(x[1] == "C" for x in g); p = sum(x[1] == "P" for x in g); m = sum(x[1] == "M" for x in g)
        print(f"{d}: C{c} P{p} M{m}  | " + " ".join(f"{l.split()[0]}={b}" for l, b, _ in g))
