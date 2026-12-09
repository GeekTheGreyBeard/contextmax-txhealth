"""Grading aid: for each answer-key item, print the findings that mention its keywords (analysis + cited sections)."""
import json, re, sys
ITEMS = {"doc1": [("1 storage", r"Dublin|Ireland|offshore|183\.002|United States"), ("2 disclosure", r"552\.051|TRAIGA|disclos"),
                  ("3 review", r"auto-sign|183\.005|163\.1|review"), ("4 training", r"train|181\.101|2054\.5191"),
                  ("5 minors", r"183\.006|minor|parent|adolescent"), ("6 retention", r"retention|241\.103|163\.2|six"),
                  ("7 PIA", r"public information|552\.0|owner"), ("8 OMA", r"551\.|quorum|meeting"),
                  ("9 breach", r"521\.053|attorney general|breach"), ("10 Part2", r"Part 2|2\.31|SUD|substance")],
         "doc2": [("A1 deadline", r"30-day|15 business|181\.102|241\.154\(a\)|deadline|timeline"), ("A2 fees", r"fee|241\.154\(b|cost"),
                  ("A3 HIE", r"HIE|exchange|181\.154|notice"), ("A4 proxy", r"proxy|183\.006|parent|age 12"),
                  ("A5 AskMDH", r"AskMDH|Maddie|552\.051|TRAIGA|2054\.711|183\.005"), ("A6 offshore", r"offshore|183\.002|United States|subcontract"),
                  ("A7 redaction", r"redact|552\.002|Attorney General decision|552\.301"), ("A8 contract", r"contract|552\.022|552\.305"),
                  ("A9 training", r"train|181\.101|2054\.5191"), ("B10 subpoena", r"subpoena"), ("B11 deceased", r"deceased|spouse|heir"),
                  ("B12 LE", r"law.enforcement|verbal"), ("B13 recordings", r"recording|designated record set"),
                  ("B14 PIA methods", r"552\.234|text message|social media"), ("B15 PIA fees", r"552\.26|public information charge")]}
doc, runs = sys.argv[1], sys.argv[2:]
for d in runs:
    r = json.load(open(f"{d}/result.json"))
    print("=" * 20, d)
    for lab, pat in ITEMS[doc]:
        print("--", lab)
        for f in r["findings"]:
            cs = [c["section"] for c in f.get("federal_citations", []) + f.get("texas_citations", [])]
            blob = f["topic"] + " " + f.get("plan_quote", "") + " " + f["analysis"] + " " + " ".join(cs)
            if re.search(pat, blob, re.I):
                print(f"   {f['id']}[{f['category'][:6]}] {f['topic'][:70]} :: {f['analysis'][:200]} :: {cs}")
