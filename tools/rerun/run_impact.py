#!/usr/bin/env python3
"""Change-impact rerun (docs/change-impact-spec.md): one full-context Savant request per scenario.

    python tools/rerun/run_impact.py S1|S2 NAME CHECKER.py
Fixed part: the four synthetic policies (samples/synthetic-policies/) + the generated checker code + the scenario.
Writes runs/2026-12-12/NAME/{raw_content.txt, reasoning.txt, stats.json, result.json}. Frozen before any output.
"""
import glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import call, corpus_block, RUNS, ROOT  # noqa: E402

PROMPT_VERSION = "ci-r1"
SCEN = {
 "S1": "HYPOTHETICAL: the HIPAA Security Rule NPRM (L1-fr-proposed-2024-30983-hipaa-security-nprm) is adopted exactly as proposed. Today it is only proposed.",
 "S2": "HYPOTHETICAL: today is after the compliance date of the 2026 HIPAA Privacy Rule final rule (L1-fr-final-2026-23429-hipaa-privacy-rule-coordinated-care). Today it is final but not yet effective.",
}
SYSTEM = """You are a careful health-law research assistant (research only, not legal advice). <CORPUS> holds the complete
source material; <POLICY id=...> blocks hold a fictional district's policies; <CHECKER> holds a Python policy checker.
Use ONLY these. TASK: for the scenario, list every spot that would have to change or be reviewed: in the policies, in
other corpus law (cross-references, deadlines whose relation flips), and in the checker code. State the real current
status of the change and keep the scenario hypothetical. Give a replacement text for each policy spot.
CITATION RULES: source_id exactly as in the SOURCE id attribute; quote VERBATIM, 8 to 40 contiguous words.
OUTPUT: one JSON object, no prose outside it:
{"real_status": "...", "spots": [{"where": "policy|corpus|code", "target": "policy id, source id, or checker.py",
  "location": "section or line", "change": "what changes and why", "tier": "must_change|should_review",
  "replacement": "new text or empty", "citations": [{"source_id": "...", "section": "...", "quote": "..."}]}],
 "checker_patch": "unified diff against checker.py, or empty", "disclaimer": "Research output, not legal advice."}"""


def main():
    scen, name, checker = sys.argv[1], sys.argv[2], sys.argv[3]
    corpus, ids = corpus_block()
    pols = "\n\n".join(f'<POLICY id="{os.path.basename(p)[:-3]}">\n{open(p).read()}\n</POLICY>'
                       for p in sorted(glob.glob(os.path.join(ROOT, "samples", "synthetic-policies", "*.md"))))
    user = f"{corpus}\n\n{pols}\n\n<CHECKER>\n{open(checker).read()}\n</CHECKER>\n\nSCENARIO {scen}: {SCEN[scen]}\nProduce the JSON now."
    content, rec = call(name, SYSTEM, user, max_tokens=120000, meta={"prompt_version": PROMPT_VERSION, "scenario": scen, "checker": os.path.relpath(checker, ROOT)})
    m = re.search(r"\{.*\}", content, re.S)
    try:
        json.dump(json.loads(m.group(0)), open(os.path.join(RUNS, name, "result.json"), "w"), indent=1, ensure_ascii=False)
        print(name, "ok", rec.get("usage"))
    except Exception as e:
        print(name, "unparsed", e)


if __name__ == "__main__":
    main()
