# Checker test spec, condition c3 (frozen 2026-12-12 before the c3 generation)

Research evaluation, not legal advice. Public law and synthetic documents only. c3 is a **new condition beside c2**;
c2's spec (`docs/checker-test-spec.md`), outputs and scores are not changed or rescored.

## Why c3
c2 results (`docs/checker-evaluation.md`, 2026-12-12 section) showed three fixable causes: (1) the prompt's ten policy
types left out records access / retention, so that policy got zero findings; (2) 32 of 331 citations had a wrong layer
prefix on the source id; (3) 34 of 77 findings had an empty `plan_quote`, which is why control scores were close to real
scores (findings not anchored to the document).

## What changes (prompt `tools/checker/checker_prompt_c3.py`, version c3; everything else identical to c2)
1. Eleventh policy type: patient access to health records and medical records retention / destruction.
2. A SOURCE ID TABLE (all 83 ids, exactly as in the corpus) is appended after the corpus; every citation must use an id
   from it; the program must drop (not crash on) a citation whose id is not in its literal copy of the table.
3. Every finding must carry a non-empty verbatim `plan_quote` (the text it relies on; for a missing topic, the heading or
   sentence showing the policy type or where the topic belongs).

## Unchanged
Same model and settings (`subq-savant-1.4`, effort high, max_tokens 200000), same 83-source corpus (3.5M tokens), same
harness (`tools/checker/run_checker.py`, sandbox, twice, 120 s), same one-repair-round rule (at most ONE code-only
repair; its failure report is built the same way), same four synthetic policies, the empty file and the two public
fictional samples, same key (`docs/checker-rerun-key.json`, sha256 `7561e4d2...`) and same grader and cross-policy control
(`tools/rerun/grade.py`). New reported metrics (`tools/checker/c3_metrics.py`): empty plan_quote count, plan quotes not
verbatim, bad_source citations. Call budget: one full-context generation + at most one repair.

## Caveats stated in advance
- **The key is no longer blind for c3**: the c3 changes were chosen after seeing c2's scores on this key, and change (1)
  directly targets the policy (syn03, items K12-K16) where c2 scored zero. Gains on those items are expected by
  construction; the fairer signals are the other policies, the control score, bad_source and plan_quote counts.
- One generation per condition; differences of a point or two are noise.
- Decision rule for the app default: c3 replaces c2 as the app's checker only if it runs on every input after at most
  one repair, scores above c2 on the real key AND on syn01/02/04 combined (not only syn03), and its control score does
  not rise as much as its real score.

Outputs: `runs/2026-12-12/checker-c3-gen/`, `checker-c3-gen-repair/` (if needed), `checker-c3-exec*/`.
