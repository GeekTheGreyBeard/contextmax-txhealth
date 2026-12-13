# Retrieval arms for the Dec 12 tests: spec (frozen 2026-12-12 before any retrieval output)

Research evaluation, not legal advice. Public law and synthetic documents only. Approved by Rodney on 2026-12-12
(Greydesk GPU rerun).

**Goal:** compare full context with strong retrieval on the Dec 12 tests (inventory, change-impact S1 and S2, checker c3
and c2), using the **same prompts, keys and graders** as the Dec 12 full-context runs, so the numbers are directly comparable.

## Arms
- **H**: hybrid retrieval, as on Dec 10 (`src/strong_retrieval.py` chunking, s2: ~512-token chunks with 128 overlap;
  `tools/gd_retrieve.py` on Greydesk, RTX 4070 Ti: BGE-M3 dense + BM25, reciprocal-rank fusion, bge-reranker-v2-m3;
  cross-query fusion with the a-priori weights in `strong_retrieval.py`). Queries come only from the task-side text:
  - inventory: the 7 task lines plus the whole task (8 queries, as on Dec 10);
  - S1/S2: one query per paragraph of the fixed part (four synthetic policies + the c2 checker code + scenario) plus the
    whole (117 queries);
  - checker c3/c2: the scope text, one query per policy type, plus the whole (13 / 12 queries).
- **A1**: H plus 30-70 queries Savant plans from the same task text and the corpus table of contents (no law text):
  one planning call per test (`retrieval_rerun.py plan`).
- Budgets: **32k, 128k, 512k tokens of corpus excerpts** (the `<CORPUS>` block; the fixed part is on top, as for the
  Dec 10 change-impact runs). Packing: `build_from_ranking` (15% per-source cap on the first pass, merged overlaps).
- Corpus: the same 83 sources (layers 1-3) as full context. Full-context arm = the Dec 12 runs already graded
  (`inventory-full`, `impact-S1-full`, `impact-S2-full`, `checker-c3-gen(-repair)`, `checker-gen-full(-repair)`).

## Answer step
Same model and settings as full context (`subq-savant-1.4`, effort high; max_tokens 120000, 200000 for checkers), same
system prompts (`run_inventory.SYSTEM`, `run_impact.SYSTEM`, `checker_prompt_c3`, `checker_prompt`), same user layout
with only `<CORPUS>` replaced. Checker arms: same harness and rule (sandbox, twice; at most one code-only repair if it
crashes or gives no output on any input; scored as generated and after repair, like full context). One run per cell.

## Grading (unchanged graders)
inventory `tools/rerun/grade_inventory.py`; impact `tools/rerun/grade_impact.py` (+ `patch` dry run on the checker);
checkers `tools/rerun/grade.py` (real and `--cross`) and `tools/checker/c3_metrics.py`.

## Caveats stated in advance
- One run per cell; Dec 10 showed run-to-run swings of a few points.
- The Dec 12 keys are small (22 clocks, 8 and 5 spots, 19 items) and were written by the same person; the c3 key is not
  blind for c3. Ceiling effects are likely on inventory and impact, where full context already scored near the top.
- The impact runs grade policy and corpus spots only; code spots and patches are reported, not scored.
- Retrieval wall times overlap with other runs and are indicative only.
