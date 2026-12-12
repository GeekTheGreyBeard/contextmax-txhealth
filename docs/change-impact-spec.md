# Change-impact test spec (rewritten 2026-12-12; frozen before any rerun output)

Research evaluation, not legal advice. Rewrites the lost spec of commit `b5c2897` (see `docs/change-impact-evaluation.md`).
Same two scenarios: **S1** the HIPAA Security Rule NPRM adopted as proposed; **S2** the 2026 HIPAA Privacy Rule final
rule past its compliance date. Same question: what has to change in the policies, in the rest of the law, and in our
own checker code?

- Fixed part: the four synthetic policies (`samples/synthetic-policies/`, replacing the ten licensed-template policies
  that are gone), the checker generated on 2026-12-12, and the scenario. Prompt: `tools/rerun/run_impact.py` (ci-r1).
- Condition: full context only (~3.5M tokens). Retrieval arms need the GPU ranking machine and are out of scope.
- Key: `docs/change-impact-rerun-key.json` (S1 8 spots, S2 5 spots; policy and corpus). Code spots and the checker
  patch are checked by hand against the generated checker and reported separately. Not comparable item for item with
  the lost 37/19-spot key (sha `970c57e0...`).
- Grader: `tools/rerun/grade_impact.py` (target + words, status kept hypothetical, verbatim citations).
- Output: `runs/2026-12-12/impact-S1-full/`, `runs/2026-12-12/impact-S2-full/`.
