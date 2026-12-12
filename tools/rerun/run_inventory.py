#!/usr/bin/env python3
"""Inventory rerun (docs/inventory-spec.md): one full-context Savant request, no document.

    python tools/rerun/run_inventory.py NAME          # e.g. inventory-full
Writes runs/2026-12-12/NAME/{raw_content.txt, reasoning.txt, stats.json, result.json}. Frozen 2026-12-12 before any output.
"""
import json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import call, corpus_block, RUNS  # noqa: E402

PROMPT_VERSION = "inv-r1"
SYSTEM = """You are a careful health-law research assistant (research only, not legal advice). <CORPUS> holds the complete
source material; each source is wrapped in <SOURCE id="..." citation="..." status="...">. Use ONLY the corpus.

TASK: Inventory every fixed time limit (a number of hours, days, business days, months or years) in the corpus for
(A) answering a patient's or individual's request about their own records (access, copies, amendment, accounting),
(B) breach or security-incident notification (to individuals, regulators, media, other parties),
(C) retention of patient records and of HIPAA / 42 CFR Part 2 documentation.
For each clock give its status from the source text and status attribute (in_force, final_not_yet_effective, proposed,
withdrawn, guidance) and a verbatim citation. Then list every place where federal and Texas law set different clocks
for the same duty.

CITATION RULES: source_id exactly as in the SOURCE id attribute (full id, never shortened); section as printed; quote
copied VERBATIM from that source, 8 to 40 contiguous words, containing the time limit.

OUTPUT: one JSON object, no prose outside it:
{"clocks": [{"family": "A|B|C", "duty": "who must do what", "value": "e.g. 60 days", "status": "...",
  "source_id": "...", "section": "...", "quote": "..."}],
 "disagreements": [{"duty": "...", "federal": "value and section", "texas": "value and section", "note": "one sentence"}],
 "disclaimer": "Research output, not legal advice."}"""


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else None


def main():
    name = sys.argv[1]
    corpus, ids = corpus_block()
    content, rec = call(name, SYSTEM, corpus + "\n\nProduce the inventory now as specified.", max_tokens=120000,
                        meta={"prompt_version": PROMPT_VERSION, "sources": len(ids)})
    try:
        obj = parse(content)
    except Exception as e:  # keep raw output; grader reports parse failure
        obj = None; print("parse error:", e, file=sys.stderr)
    if obj is not None:
        json.dump(obj, open(os.path.join(RUNS, name, "result.json"), "w"), indent=1, ensure_ascii=False)
    print(name, "ok" if obj else "unparsed", rec.get("usage"))


if __name__ == "__main__":
    main()
