# Inventory test spec (rewritten 2026-12-12; frozen before any rerun output)

Research evaluation, not legal advice. Rewrites the lost spec of commit `633492d` (see `docs/inventory-evaluation.md`).
Same task as 2026-12-10: no document; "inventory every fixed time limit in the corpus for (A) record requests,
(B) breach / incident notification, (C) record and documentation retention; status and verbatim citation for each; list
federal/Texas disagreements." Prompt: `tools/rerun/run_inventory.py` (version inv-r1).

- Condition: full context only (83 sources, ~3.5M tokens, `subq-savant-1.4`, effort high). The retrieval arms (H, A1)
  needed the GPU ranking machine and are out of scope; the 2026-12-10 retrieval numbers stay as they were.
- Key: `docs/inventory-rerun-key.json` (22 clocks, tier A 16 / tier B 6, 3 disagreements), written from the corpus
  before any output. The lost 49-clock key (sha `1181c061...`) cannot be recovered, so counts are not comparable item for item.
- Grader: `tools/rerun/grade_inventory.py` (source + section + value, one-to-one; status; verbatim via `src/verify.py`;
  proposed clocks labelled in_force).
- Output: `runs/2026-12-12/inventory-full/` (scrubbed raw answer, reasoning, stats, result, grade).
