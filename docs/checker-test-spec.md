# Checker test spec (rewritten 2026-12-12; frozen before any generated checker is read)

Research evaluation, not legal advice; no compliance claims. Public law and synthetic documents only.

This rewrites the lost spec of the 2026-12-10 checker test (`docs/checker-evaluation.md`, original spec commit `c13dd43`,
lost in the 2026-12-12 box restore). The question is the same: given the whole 3.5M-token corpus and **no policy
text**, can Savant write one standalone Python program that reads a district policy and flags missing or wrong
requirements, each with a word-for-word citation, with no model in the loop when it runs?

## What is the same as on 2026-12-10
- Generation: one streaming request to `subq-savant-1.4`, `reasoning_effort=high`, `max_tokens=200000`, the whole corpus
  (83 sources, layers 1-3), the scope (Texas hospital district with a critical access hospital and a rural clinic, ten
  named policy types), the program interface, the output schema and the citation rules of the analysis prompt. No policy
  text, nothing from any key. Prompt: `tools/checker/checker_prompt.py` (version `c2`; c1 was lost, c2 restates it).
- Code extraction: longest fenced Python block, saved byte for byte; never edited by hand.
- Running: `tools/checker/run_checker.py` unchanged in behaviour: fresh temp dir, `unshare -rn python3 -I`, 120 s limit,
  twice (determinism), static import scan, every citation checked with `src/verify.py`.
- Self-repair: a checker that crashes or gives empty output on any test input gets exactly one repair request with its
  own code and a failure report (status, exit code, last 40 stderr lines per failing input). Scored separately as `-repair`.

## What is different (and why)
- **Documents.** The ten filled policies of 2026-12-10 were built on commercially licensed templates and are gone. This
  rerun uses **synthetic policies** written for it (`samples/synthetic-policies/`), committed with their answer key
  **before any generated checker output is read**. Controls: an empty file and the two public fictional samples.
- **Key.** A new key (`docs/checker-rerun-key.json`) of requirement items for the synthetic policies, each with the
  corpus source, section pattern and the words that show a correct flag. Its sha256 is recorded in the commit that adds it.
  Scores are therefore **not comparable item for item** with the 69-item key of 2026-12-10.
- **Conditions.** Full context only. The retrieval conditions (H, A1) needed the GPU ranking machine, which is out of
  scope for this rerun.

## Grading (mechanical)
- Per key item: C (1) if a non-consistent finding or attorney item cites the key's source and section pattern and its
  text matches the key's words; P (0.5) if the source matches but not the section or words; M (0) otherwise. A policy
  where the checker does not run scores M on all items.
- Cross-policy control: grade policy p's output against policy p+1's items (a checker that says the same things about
  every document scores high there).
- Also reported: ran as generated, useful output (at least one finding) on every input, determinism, citations verbatim,
  proposed-rule-as-law count (a finding whose only citation is the Security Rule NPRM and that is not labelled proposed).

## Outputs
`runs/2026-12-12/checker-gen-full/` (raw answer, reasoning, stats, checker.py), `runs/2026-12-12/checker-exec-*/`
(per-policy results), and, if needed, `runs/2026-12-12/checker-gen-full-repair/`. Every file is scrubbed of secrets.
