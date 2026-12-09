#!/usr/bin/env python3
"""Agentic retrieval, query-planning step: Savant reads the DOCUMENT plus the corpus table of contents (source ids,
titles, citations; no law text) and writes search queries, one or more per issue it spots, each optionally
targeted at specific sources. Round 2 (--round2 RANKING) shows Savant the headings + first lines of what round 1
retrieved and asks for follow-up queries for issues that look under-covered.

    python tools/plan_queries.py DOC OUT.json [--round2 ranking_round1.json --prev queries_round1.json]
"""
import argparse, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from savant import chat, scrub, SavantError
from strong_retrieval import paragraph_queries

ap = argparse.ArgumentParser(); ap.add_argument("doc"); ap.add_argument("out")
ap.add_argument("--round2"); ap.add_argument("--prev"); ap.add_argument("--chunks", default="out-local/strong/chunks.jsonl")
a = ap.parse_args()
doc = open(a.doc, encoding="utf-8").read()
man = json.load(open(os.path.join(ROOT, "corpus", "manifest.json")))
toc = "\n".join(f'- id={e["file"][:-3]} | {e["citation"]} | {e["title"]} | {e["status"]} | ~{e["tokens"]:,} tokens'
                for e in man if e["layer"] in (1, 2, 3))
SYS = ("You plan searches for a retrieval system over a corpus of U.S. federal and Texas law. A separate step will "
       "answer from whatever your searches retrieve, and ONLY that text will be available, so missed law is lost.")
ASK = """Task: spot every legal issue a Texas hospital district's counsel would check in the DOCUMENT (federal HIPAA/Part 2/CMS/ONC
AND Texas statutes and rules, including AI, privacy, records, open-government, medical-records, minors, retention,
breach, contracting and governance), then write search queries that would retrieve the controlling text from the CORPUS
listed in the table of contents. Write each query as a short passage phrased like the law itself would be phrased
(statutory vocabulary, defined terms, likely section numbers if you know them). Use 1-3 queries per issue, 30-70
queries total. For each query, optionally list up to 4 source ids from the table of contents where the answer most
likely lives (the search will also run across the whole corpus).
Return ONLY JSON: {"queries": [{"issue": "...", "query": "...", "sources": ["id", ...]}]}"""
user = f"<TABLE_OF_CONTENTS>\n{toc}\n</TABLE_OF_CONTENTS>\n\n<DOCUMENT>\n{doc}\n</DOCUMENT>\n\n"
if a.round2:
    R = json.load(open(a.round2)); prev = json.load(open(a.prev))
    C = {}
    for l in open(a.chunks, encoding="utf-8"):
        c = json.loads(l); C[c["cid"]] = c
    lines = []
    for q in prev["queries"]:
        if not q["qid"].startswith("a"): continue
        lines.append(f'## {q["qid"]} issue: {q.get("issue","")}\nquery: {q["text"][:300]}')
        for cid in R["queries"].get(q["qid"], [])[:5]:
            c = C[cid]; body = c["embed_text"].split("\n", 1)[-1].replace("\n", " ")[:220]
            lines.append(f'  - [{c["sid"]}] {c["head"][:90]} :: {body}')
    user += "<ROUND1_RESULTS>\n" + "\n".join(lines) + "\n</ROUND1_RESULTS>\n\n"
    ASK = ("Round 1 queries and the top 5 excerpts each retrieved (heading + first words) are in ROUND1_RESULTS. "
           "Identify issues whose controlling law does NOT appear to have been retrieved yet (wrong source, only preamble/commentary, "
           "only federal when Texas law likely governs, or missing entirely), plus issues round 1 did not ask about. Write 15-40 "
           "follow-up queries for those, in the same style (law-like phrasing, optional source ids).\n"
           'Return ONLY JSON: {"queries": [{"issue": "...", "query": "...", "sources": ["id", ...]}]}')
msgs = [{"role": "system", "content": SYS}, {"role": "user", "content": user + ASK}]
try:
    r = chat(msgs, max_tokens=60000, reasoning_effort="high")
except SavantError as e:
    print("FAILED:", scrub(e)); sys.exit(1)
txt = r["content"]
qs = json.loads(txt[txt.index("{"): txt.rindex("}") + 1])["queries"][:80]   # cap in code, not only in the prompt
ids = {e["file"][:-3] for e in man}
pref = "b" if a.round2 else "a"
out = [{"qid": f"{pref}{i}", "issue": q.get("issue", ""), "text": q["query"],
        "sources": [s for s in q.get("sources", []) if s in ids]} for i, q in enumerate(qs)]
json.dump({"queries": out, "usage": r["usage"], "timings": r["timings"]}, open(a.out, "w"), indent=1)
print(json.dumps({"n": len(out), "usage": r["usage"], "timings": r["timings"]}))
