#!/usr/bin/env python3
"""Diagnostic only (never used to tune retrieval): does a retrieved context contain the controlling text the answer
keys rely on? Probes are verbatim phrases or section headings from the law, one per key item.

    python tools/context_recall.py doc1|doc2 BUDGET [--ranking FILE | --bm25]
"""
import argparse, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(ROOT, "src"))
PROBES = {
 "doc1": [("1 US-only storage 183.002", "physically maintained in the United States"),
          ("2 TRAIGA disclosure 552.051(f)", "shall provide the disclosure under Subsection (b)"),
          ("2t TRAIGA excl. 552.001(3)", "a hospital district created under the Health and Safety"),
          ("3 AI review 183.005", "Sec. 183.005"),
          ("4 TX privacy training 181.101", "Sec. 181.101"),
          ("4 AI training 2054.5191", "Sec. 2054.5191"),
          ("5 parent access 183.006", "complete and unrestricted access"),
          ("6 retention 241.103", "Sec. 241.103"),
          ("9 AG breach 521.053", "Sec. 521.053")],
 "doc2": [("A1 15 bus. days 181.102", "Sec. 181.102"),
          ("A1/A2 241.154", "Sec. 241.154"),
          ("A3 HIE notice 181.154", "Sec. 181.154"),
          ("A4 parent access 183.006", "complete and unrestricted access"),
          ("A5 TRAIGA 552.051(f)", "shall provide the disclosure under Subsection (b)"),
          ("A5 2054.711", "Sec. 2054.711"),
          ("A6 US-only storage 183.002", "physically maintained in the United States"),
          ("A7 PHI not public 552.002(d)", "is not public information and is not subject to disclosure"),
          ("A9 training 181.101", "Sec. 181.101"),
          ("B14 552.234 methods", "Sec. 552.234"),
          ("x 159.0062 sensitive results", "Sec. 159.0062")],
}
DOCS = {"doc1": "samples/fictional-hospital-district-ai-scribe-rollout-plan.md",
        "doc2": "samples/fictional-hospital-district-records-access-telehealth-policy.md"}

def probe(doc_key, user):
    body = user.split("<DOCUMENT>")[0]
    return [(lab, needle in body) for lab, needle in PROBES[doc_key]]

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("doc"); ap.add_argument("budget", type=int)
    ap.add_argument("--ranking"); ap.add_argument("--bm25", action="store_true"); a = ap.parse_args()
    doc = open(os.path.join(ROOT, DOCS[a.doc]), encoding="utf-8").read()
    if a.bm25:
        from retrieval import build_baseline; _, user, ids, info = build_baseline(doc, a.budget)
    else:
        from strong_retrieval import build_from_ranking; _, user, ids, info = build_from_ranking(doc, a.budget, a.ranking)
    r = probe(a.doc, user)
    print(f'{a.doc} {a.budget} {"bm25" if a.bm25 else os.path.basename(a.ranking)} prompt={info["prompt_tokens"]} '
          f'sources={len(ids)} hits={sum(h for _, h in r)}/{len(r)} missing={[l for l, h in r if not h]}')
