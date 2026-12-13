# Can Savant turn the 3.5M-token corpus into working software? The policy-checker test

**Question:** the earlier tests showed Savant can find and cite requirements when it reads a policy against the corpus.
This test asks a coding question instead: given the whole corpus (or retrieved excerpts of it) and **no policy text**,
can Savant write one standalone Python program that reads any district policy and flags missing or wrong requirements,
each with a word-for-word citation, with no model in the loop when it runs?

This is a research evaluation, not legal advice. Nothing here is a compliance claim. The district and its policies are
fictional, and the answer key is my reading of the corpus text, not a legal opinion.

The spec, the run and repair tools and the grading procedure were frozen and committed before any generated checker was
read (`docs/checker-test-spec.md`, commit c13dd43). Addendum 1 (commit 07a6f34) was added after the first checker came
back empty and before any other checker was read; it adds reporting only and changes no score.

## Setup

- **Generation:** one streaming request per condition to `subq-savant-1.4`, `reasoning_effort=high`,
  `max_tokens=200000`, prompt `c1` (`tools/checker/checker_prompt.py`). The request holds the coding instructions, the
  corpus or retrieved excerpts, a scope (a Texas hospital district with a critical access hospital and a rural clinic,
  plus the names of ten policy types), the program interface, the output schema and the citation rules from the analysis
  prompt. It contains no policy text and nothing from the answer key.
- **Code extraction:** mechanical (longest fenced Python block), saved byte for byte. No generated file was edited by hand.
- **Conditions:** full context (all 83 sources, 3,499,323 prompt tokens); H (hybrid retrieval: BGE-M3 + BM25, RRF,
  bge-reranker-v2-m3, 12 queries from the scope) and A1 (H plus 627 Savant-planned queries, 639 in total) at 32k, 128k and
  512k. The H 512k pack holds only 452k tokens because 12 queries x top 200 run out.
- **Running:** each checker runs unchanged on the ten private filled policies, one at a time, in a fresh temp dir with
  no network (`unshare -rn python3 -I`), 120 s limit, twice (determinism check), plus three public control inputs (an
  empty file and the two fictional sample documents in `samples/`). "Ran as generated" = exit 0 and one JSON object on
  all ten. Addendum 1 adds "useful output" (at least one finding, applicable rule or attorney-review item).
- **Self-repair:** a checker that crashed or gave empty output got exactly one repair request with its own code and the
  status, exit code and last 40 stderr lines per failing document (lines sharing text with a document redacted). No
  corpus, no documents, no key. The result is scored separately as `<cond>-repair`.
- **Grading:** the unchanged ten-policy grader, the same frozen 69-item key (sha256 `08bf5ba2…8476c3f`), C = 1, P = 0.5,
  M = 0, strict mode, automatic grades only. A policy where the checker did not run scores M on all its items. The
  **cross-policy control** grades policy p's output against policy p+1's items: a checker that says the same things about
  every document scores high there.

## Result

Points of 69, strict (share). "Ran" = ran clean on all ten policies; "useful" = non-empty output on all ten.

| Condition | Ran as generated | As generated | After one self-repair round | Tier A /31 | Tier B /38 | Lenient | Cross-policy control | Score minus control |
|---|---|---|---|---|---|---|---|---|
| **full (3.50M)** | no: crash on import, all 10 | 0 | **53.5 (78%)** | 27.5 | 26 | 54 | 34.5 | 19 |
| A1 512k | no: SyntaxError, all 10 | 0 | 49.5 (72%) | 24.5 | 25 | 55 | 26.5 | 23 |
| H 512k | **yes** | 34 (49%) | (not needed) | 16 | 18 | 38 | 19.5 | 14.5 |
| A1 128k | **yes** | 27.5 (40%) | (not needed) | 13.5 | 14 | 29.5 | 15.5 | 12 |
| H 128k | no: crash on import, all 10 | 0 | 18 (26%) | 7 | 11 | 20 | 12.5 | 5.5 |
| A1 32k | **yes** | 23.5 (34%) | (not needed) | 13 | 10.5 | 24 | 13 | 10.5 |
| H 32k | ran, but empty output on all 10 | 0 | 11.5 (17%) | 5 | 6.5 | 11.5 | 3.5 | 8 |

Tier, lenient and control columns are for the version that produced output (the repaired one where there was a repair).

Comparison with the earlier **finding** runs (Savant reading each policy against the corpus, same grader and key):

| Run | Score /69 | Cross-policy control | Score minus control |
|---|---|---|---|
| Ten policies, 2.09M corpus, full context, one policy per request | 64.5 (93%) | 38 | 26.5 |
| Ten policies, A1 512k | 63 (91%) | 41 | 22 |
| Chapters, 3.5M corpus, full context | 58.5 (85%) | 38 | 20.5 |
| **Checker from the 3.5M corpus, full context, after one repair** | **53.5 (78%)** | 34.5 | 19 |
| Checker, A1 512k, after one repair | 49.5 (72%) | 26.5 | 23 |

Per policy (strict points), the two best checkers:

| Policy | full, repaired | A1 512k, repaired |
|---|---|---|
| pol01 | 6.5 | 6.0 |
| pol02 | 5.5 | 6 |
| pol03 | 6 | 5.5 |
| pol04 | 5.5 | 4.0 |
| pol05 | 6 | 4.5 |
| pol06 | 4.5 | 5.0 |
| pol07 | 7 | 7.5 |
| pol08 | 4 | 4.5 |
| pol09 | 4 | 3.5 |
| pol10 | 4.5 | 3.0 |

### Repeats (same request sent again)

| Condition | Ran as generated | As generated | After one self-repair round | Tier A / B | Lenient | Cross-policy control | Citations, word for word |
|---|---|---|---|---|---|---|---|
| A1 512k, run 1 | no: SyntaxError | 0 | 49.5 (72%) | 24.5 / 25 | 55 | 26.5 | 697 of 711 (98.0%) |
| A1 512k, run 2 | no: `TypeError: R() got an unexpected keyword argument 'unless'` at import, all 10 | 0 | 46.5 (67%) | 24 / 22.5 | 49 | 24.5 | 745 of 745 (100%) |
| H 512k, run 1 | **yes** | 34 (49%) | (not needed) | 16 / 18 | 38 | 19.5 | 622 of 622 (100%) |
| H 512k, run 2 | **yes** | 31.5 (46%) | (not needed) | 14.5 / 17 | 33 | 17 | 651 of 651 (100%) |
| full, run 1 | no: crash on import, all 10 | 0 | 53.5 (78%) | 27.5 / 26 | 54 | 34.5 | 1,372 of 1,372 (100%) |
| full, run 2 | no: exit 0 with **no output**, all 10 (see below) | 0 | **55 (80%)** | 25 / 30 | 55.5 | 39.5 | 925 of 928 (99.7%) |


The full-context repeat scored 55 after its repair, 1.5 points above run 1. All three repeats land within 3 points of
their first runs, and the failure pattern repeats too: both full-context checkers did not run as generated, neither did the A1 512k checker in either run (in run 2 a different slip, again a helper called with a keyword it does not accept; the repair changed 9 lines),
and the H 512k checker again ran clean on all ten. The repaired full run 2 checker raised fewer flags (299 against 392)
and its cross-policy control was higher (39.5 against 34.5), so a larger share of its credit comes from items it flags on
any policy: its score-minus-control gap is 15.5, against 19 for run 1.


## Did the code run as generated?

Of the seven first-run checkers, three ran as generated with useful output (H 512k, A1 128k, A1 32k) and four did not. Of the three repeats, only H 512k run 2 ran as generated; A1 512k run 2 crashed at import (`R()` got an unexpected keyword `unless`; repair changed 9 lines) and full run 2 produced no output because its answer mixed draft fragments into 11 code blocks (see Problems). First runs:

| Checker | Lines | What went wrong | Repair (lines changed by Savant) |
|---|---|---|---|
| full | 2,455 | `TypeError: G() got an unexpected keyword argument 'condition'` while building its rule table at import, so every input crashed | 96 lines: made its helper accept extra keyword arguments and dropped the per-type sets it had passed to `A()` |
| A1 512k | 1,728 | `SyntaxError` at line 1045: a stray `{"au_cyber", "key": ...` (set/dict mix-up) | 17 lines: fixed that and two similar dict entries, corrected one citation key, and dropped one rule (Texas credit-score / voter-registration EHR rule) instead of fixing it |
| H 128k | 905 | `TypeError: OK() missing 1 required positional argument` at import | 6 lines: gave the argument a default |
| H 32k | 1,222 | `analyze()` raised a `TypeError` on every input, and its own catch-all printed an empty fallback object | 365 lines, mostly try/except wrappers around each step |

All four failures were interface slips inside the checker's own code (a helper called with arguments it does not take,
or a malformed literal), not wrong logic about the law. The one repair round, given only the error text, fixed every one
of them. Every checker that ran was deterministic (identical output on both runs), used only `json`, `re` and `sys`,
made no network or subprocess calls, and finished each policy in at most 0.11 s.

## Citations

Every citation in every checker output was checked against the corpus with `src/verify.py`.

| Checker | Citations (10 policies) | Word for word (exact + near) | Not in corpus | Proposed rule flagged by the automatic counter |
|---|---|---|---|---|
| full, repaired | 1,372 | 1,372 (100%) | 0 | 0 |
| A1 512k, repaired | 711 | 697 (98.0%) | 14 | 8 |
| H 512k | 622 | 622 (100%) | 0 | 0 |
| A1 128k | 372 | 372 (100%) | 0 | 0 |
| A1 32k | 257 | 257 (100%) | 0 | 0 |
| H 128k, repaired | 586 | 586 (100%) | 0 | 0 |
| H 32k, repaired | 287 | 279 (97.2%) | 8 | 0 |

A checker quotes from a fixed table it wrote once, so the same quotes repeat across policies; the rate measures that
table, not ten independent readings. The 8 proposed-rule hits for A1 512k are the 2024 HIPAA Security Rule proposal
(MFA, real-time monitoring) filed as "gap" findings. On reading them, their recommended action says not to cite the
safeguard as a current Security Rule mandate, so they do not present the proposal as law, but filing them as gaps is a
weakness. The automatic counter's wording test does not recognize that phrasing.

## What this shows about Savant as a coder

- **Strength: full context wrote the best checker.** From the whole 3.5M-token corpus and only a list of policy types,
  Savant wrote a 2,475-line, dependency-free, deterministic program that scored 53.5 of 69 (78%) on policies it never saw,
  with 1,372 citations, all word for word. That beats every retrieval checker (best: A1 512k at 49.5, H 512k at 34).
  The lead over retrieval is larger than in the finding tests, because one checker must cover all ten policy types inside
  one budget, while the finding runs got a budget per policy with queries from that policy's text.
- **Weakness: one-shot reliability.** Six of ten generated checkers, including both full-context ones, did not run as generated,
  each because of a small slip in a 900 to 2,500 line file the model never got to execute. One repair round fixed every
  crash it was given (six of six, now that the full run 2 repair has finished). A workflow that lets Savant run its code once (or run a linter) before handing it over would likely remove most
  of this; the as-generated score is the primary result here, and for the two best conditions it is 0.
- **Weakness: a fixed program is less specific than reading.** The full checker scores 11 points below Savant reading each
  policy against the 2.09M corpus (64.5) and 5 below reading each chapter against the 3.5M corpus (58.5). Its
  score-minus-control gap (19) is lower than the reading runs (20.5 to 26.5), so more of its credit comes from flags it
  would raise on any policy. Regex-style detection cannot judge whether a policy's wording actually meets a rule.
- **Limit: time.** The full-context generation took 1,763 s (19.6 min before the first token, then about 90k output
  tokens) against a stream that ends at about 30 minutes. The first attempt was cut off at 1,800 s and had to be rerun.
  No prompt prefix was reported as cached on any generation request.

## Problems and deviations

- **Streams that stopped.** Generation requests are long single streams. The first full-context attempt was cut off at
  about 30 minutes before `[DONE]` and was rerun. Later, three repeat attempts (A1 512k, H 512k, full) all stopped
  streaming in the same second (14:11:57 MST) and were killed and retried; one earlier A1 512k repeat attempt also
  stalled. A1 512k run 2 succeeded on attempt 3 and H 512k run 2 on attempt 2. Partial answers from failed attempts were
  kept privately as diagnostics and never graded. From attempt 2 of the A1 repeat on, `gen_checker.py` also writes the
  streamed text to `raw_partial.txt` as it arrives (diagnostic only; the graded code still comes from the finished answer).
- **Full-context repeat.** Run 2 (3,499,323 prompt and 129,878 completion tokens, 1,697 s, attempt 2) wrote its working notes into the answer itself: draft code fragments, corrections ("Wait, I made a mistake ...") and then more code, in 11 fenced Python blocks. The frozen mechanical extraction takes the longest block, which here is a 1,075-line draft that builds rule tables but never prints anything, so it exited 0 with empty stdout on every input (`bad_json`). Under the frozen rule this counts as not running as generated; I did not pick a different block by hand. It went to the one self-repair round like the others. The one repair request took 1,476 s (24.6 min, 51,926 of its 90,596 completion tokens were reasoning). It kept 1,069 of the draft's 1,075 lines, shortened the header comment, and added the missing evaluation and output code after it, giving a 2,746-line program that ran cleanly with useful output on all ten policies and was deterministic. 925 of its 928 citations are word for word; the 3 flagged as absent are the same 45 CFR 164.512(f)(1)(ii)(C) quote repeated on pol01 to pol03 (coverage 0.83, section found). No proposed rule was presented as law.
- **Retrieval nondeterminism.** The A1 ranking reran the 12 H queries on the GPU and their rankings were not bit-identical
  to the H file (fp16), so the H queries inside A1 saw slightly different chunks. Overlap was checked; I did not rerun.
- **H 512k is not 512k.** 12 scope queries x top 200 chunks fill only 452k tokens.
- **A first repair attempt was lost.** The first full-context repair request was killed by my own shell timeout about 25 s
  in, before any answer came back. Its report is archived; the request was sent again unchanged.
- **Proposed-rule wording in H 512k run 2.** The automatic counter flags 2 findings on one policy: generic "consistent"
  notes (MFA, encryption) that cite only the 2024 HIPAA Security Rule proposal and say the policy is "consistent with the
  cited rule" without saying the rule is only proposed. That is a template weakness in the generated code.
- **Citations repeat.** Each checker quotes from one fixed table, so citation rates measure that table, not ten readings.


## Cost

Completed generations (10 requests: 7 conditions plus three repeats): 9.16M prompt and 810k completion tokens. Self-repair rounds (6): 178k prompt and 243k completion tokens. Not counted: the ten A1 query-planning
calls, the stalled or cut-off attempts listed above (archived privately, never graded). No request reported any cached prompt tokens.


## 2026-12-12 rerun (after the box restore; history above unchanged)

Spec frozen first: `docs/checker-test-spec.md` (commit `8c27a2f`); synthetic policies, key (sha256 `7561e4d2...`) and
grader frozen in `55776e5` before any checker output was read. Outputs: `runs/2026-12-12/checker-gen-full*/` and
`runs/2026-12-12/checker-exec-full*/` (commit `5aa96e4`). Public law only, synthetic documents only.

| | 2026-12-10 (lost spec, 10 licensed-template policies, 69-item key) | 2026-12-12 (4 synthetic policies, 19-item key) |
|---|---|---|
| Generation | full context, as generated: crashed on every input (0) | full context, 3,498,850 prompt / 81,970 completion tokens, 1,153 s: ran on 5 of 7 inputs, crashed on 2 (`KeyError` in its own citation table) |
| Self-repair (one round) | 53.5/69; r2-repair 55/69 (80%) | ran on 7/7, deterministic, no forbidden imports; **7.0/19 (37%)**: 3 C, 8 P, 8 M |
| Cross-policy control | not recovered | 4.5/19 (as-generated 2.0/19 before repair) |
| Citations verbatim | 925/928 | 299/331 exact across the 7 inputs; every failure is a wrong layer prefix on the source id (e.g. `L2-tx-gov-ch552` for `L3-...`), not invented text |
| Proposed rule stated as law | — | 0 |

Read: the new checker runs offline and its quotes are real, but it is much weaker on these documents than the
2026-12-10 checker was on its set. It returned no findings at all on the records-access/retention policy (it missed the
Texas 15-business-day EHR deadline and the hospital 10-year / age-20 retention rule), and the control score (4.5) is
not far below the real score (7.0), so some findings are generic rather than document-specific. The keys and documents
differ, so the two rows are not a like-for-like comparison.

## 2026-12-12 condition c3 (new condition beside c2; c2 rows above are not rescored)

Spec `docs/checker-test-spec-c3.md` and prompt `tools/checker/checker_prompt_c3.py` frozen in `4a41b5d` before the
generation. Changes from c2: (1) an eleventh policy type, patient records access / retention; (2) a fixed table of the 83
source ids appended after the corpus; (3) every finding must carry a verbatim `plan_quote`. Same model, corpus, harness,
key (`7561e4d2...`), grader and control. Outputs: `runs/2026-12-12/checker-c3-*` (commits `ba31fc4`, `5057a95`).
**Caveat: the key is not blind for c3**, because the changes were chosen after seeing c2's scores on it, and change (1)
targets the policy c2 scored zero on.

| | c2 | c3 |
|---|---|---|
| Generation | 3,498,850 prompt / 81,970 completion tokens, 1,153 s | 3,500,454 / 85,244, 1,388 s; 2,167 lines |
| As generated | ran on 5 of 7 inputs (`KeyError`) | crashed on all 7 (`SyntaxError`: an unterminated string literal) |
| After one code-only repair | ran on 7/7, deterministic | ran on 7/7, deterministic, no forbidden imports |
| Score on the key (real) | 7.0/19 (3 C, 8 P, 8 M) | **13.5/19 (13 C, 1 P, 5 M)** |
| Same, without syn03 (items K01-K11, K17-K19) | 7.0/14 | 11.5/14 |
| Cross-policy control | 4.5/19 | 6.0/19 |
| Real minus control | +2.5 | **+7.5** |
| Per policy (syn01 / 02 / 03 / 04) | 3.0 / 2.5 / 0.0 / 1.5 | 6.0 / 3.0 / 2.0 / 2.5 |
| Findings with empty plan_quote | 34 of 77 | **1 of 128** |
| Plan quotes not verbatim | 0 | 0 |
| Citations with wrong source id (bad_source) | 32 of 331 | **0 of 459** |
| Citations verbatim (exact or near) | 299/331 (the rest bad_source) | 446/459; **13 absent** (quote not found in the cited source) |
| Proposed rule stated as law | 0 | 0 |

Read: c3 is clearly better on the test it was built for, and the gain is not only syn03. Without syn03 it scores 11.5/14
vs 7.0/14, the real-minus-control gap tripled, empty plan quotes went from 44% to under 1%, and the wrong-id problem is
gone. Costs and limits: (a) it needed its repair round to run at all (a syntax error in a 2,000-line program); (b) 13
citation quotes are not found in their cited source (c2 had none, only wrong ids), so some embedded quotes were
mistranscribed, for example a Section 92 quote repeated on documents that have nothing to do with 1557; the app re-checks
every quote and shows the verdict; (c) syn03 is still only 2.0/5, and the empty file now reports 1 finding;
(d) one generation per condition and a key that is not blind, so treat the size of the gain as upper-bound. Decision rule
in the spec (runs on all inputs after at most one repair, beats c2 on the real key and on the other three policies,
control not rising as much) is met, so **c3 (repaired) is now the app's default checker**; c2 stays as a fallback.
