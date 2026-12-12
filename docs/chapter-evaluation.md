# One chapter per request on the 3.5M corpus: full context vs. hybrid retrieval

**Question:** `docs/large-corpus-evaluation.md` found that a multi-chapter manual sent in one request gets only about 25
findings in total, so each chapter loses depth, and at a 512k retrieval budget full context no longer led. If each
chapter is sent on its own (with the manual's front matter), does full context get its lead back, and how do the results
compare like-for-like with the ten-policy test?

This is a research evaluation, not legal advice. Nothing here is a compliance claim. The district is fictional, and the
answer keys are my reading of the corpus text, not a legal opinion.

## Setup

- **Documents:** the three private manuals split back into their 10 chapters. Each chapter document is the manual's
  shared front matter (unchanged, except that the contents list keeps only that chapter's line) followed by the chapter
  unchanged. 338 to 3,249 words. Not in this repository (commercially licensed templates); described by topic only.
- **Corpus:** the 3.5M-token corpus (83 files, `CONTEXTMAX_CORPUS` default). The API counted 3.50M prompt tokens per
  full-context request.
- **Arms:** the same as before: full context; **H** (BGE-M3 + BM25, reciprocal-rank fusion, bge-reranker-v2-m3, one query per
  paragraph plus one for the whole chapter); **A1** (H plus Savant-planned queries). Budgets 32k, 128k and 512k.
  - **H rankings were reused where valid.** Each query is ranked on its own, so a paragraph query whose text is identical
    to one in the manual run has the same ranking. 283 of 303 paragraph queries were reused. The 20 new ones (each
    chapter's contents line and its whole-chapter query) were ranked on the GPU machine. As a check, 8 reused queries
    were ranked again: all 8 rankings were identical to the stored ones.
  - **A1 queries were re-planned per chapter** on the 3.5M-corpus table of contents (10 calls, 591 queries, 95,374 input and
    142,210 output tokens, 46-445 s each), then ranked on the GPU machine (1,580 s), which never had the API key.
- **Grading:** exactly the ten-policy grader (`docs/multipolicy-evaluation.md`): the same frozen 69-item key (sha256
  `08bf5ba2…8476c3f`), the same scripted matcher, C = 1, P = 0.5, M = 0, strict mode. Because each request holds one
  chapter, the manual test's attribution rule has nothing to separate: every finding concerns the one chapter, so the
  attributed and the lenient scores are the same number here. The 8 supplement items and the status counters use their
  frozen definitions from the manual test.
- **Runs:** 70 primary runs (10 chapters × 7 conditions), plus 3 repeats of full context and 3 of A1 512k (chapters 1-3
  of the ten-policy numbering, the same policies repeated in the ten-policy test).

## Result

Points of 69 (share), run 1:

| Condition | Ten policies, 2.09M corpus, one policy per request | **Chapters, 3.5M corpus, one chapter per request** | Manuals, 3.5M, lenient | Manuals, 3.5M, attributed |
|---|---|---|---|---|
| Full context | 64.5 (93%) | **58.5 (85%)** | 49.5 (72%) | 38.5 (56%) |
| A1 512k | 63 (91%) | **59.5 (86%)** | 53.5 (78%) | 35 (51%) |
| H 512k | 59 (86%) | **55 (80%)** | 54 (78%) | 30.5 (44%) |
| A1 128k | 55.5 (80%) | **52.5 (76%)** | 45.5 (66%) | 31 (45%) |
| H 128k | 46.5 (67%) | **44.5 (64%)** | 44.5 (64%) | 29.5 (43%) |
| A1 32k | 44 (64%) | **39.5 (57%)** | 30.5 (44%) | 25.5 (37%) |
| H 32k | 37 (54%) | **29.5 (43%)** | 26.5 (38%) | 20 (29%) |

Tier A (31 core items) and tier B (38), points (%):

| Condition | Tier A: ten policies | Tier A: chapters | Tier A: manuals lenient | Tier A: manuals attributed |
|---|---|---|---|---|
| full | 29/31 (94%) | 26.5/31 (85%) | 24/31 (77%) | 17.5/31 (56%) |
| A1-512000 | 28.5/31 (92%) | 26/31 (84%) | 22.5/31 (73%) | 14.5/31 (47%) |
| H-512000 | 26.5/31 (85%) | 23.5/31 (76%) | 20.5/31 (66%) | 11.5/31 (37%) |
| A1-128000 | 26.5/31 (85%) | 22/31 (71%) | 18/31 (58%) | 13.5/31 (44%) |
| H-128000 | 19/31 (61%) | 16.5/31 (53%) | 16/31 (52%) | 10.5/31 (34%) |
| A1-32000 | 19.5/31 (63%) | 15.5/31 (50%) | 10.5/31 (34%) | 9/31 (29%) |
| H-32000 | 10.5/31 (34%) | 10.5/31 (34%) | 5.5/31 (18%) | 3.5/31 (11%) |

| Condition | Tier B: ten policies | Tier B: chapters | Tier B: manuals lenient | Tier B: manuals attributed |
|---|---|---|---|---|
| full | 35.5/38 (93%) | 32/38 (84%) | 25.5/38 (67%) | 21/38 (55%) |
| A1-512000 | 34.5/38 (91%) | 33.5/38 (88%) | 31/38 (82%) | 20.5/38 (54%) |
| H-512000 | 32.5/38 (86%) | 31.5/38 (83%) | 33.5/38 (88%) | 19/38 (50%) |
| A1-128000 | 29/38 (76%) | 30.5/38 (80%) | 27.5/38 (72%) | 17.5/38 (46%) |
| H-128000 | 27.5/38 (72%) | 28/38 (74%) | 28.5/38 (75%) | 19/38 (50%) |
| A1-32000 | 24.5/38 (64%) | 24/38 (63%) | 20/38 (53%) | 16.5/38 (43%) |
| H-32000 | 26.5/38 (70%) | 19/38 (50%) | 21/38 (55%) | 16.5/38 (43%) |

Per chapter (points; ten-policy numbering):

| Chapter (topic) | items | full | A1-512000 | H-512000 | A1-128000 | H-128000 | A1-32000 | H-32000 | ten-policy full | manual full, lenient / attributed |
|---|---|---|---|---|---|---|---|---|---|---|
| 1. Privacy policies and procedures (man1 ch. 1) | 8 | 7.5 | 7.5 | 5.5 | 7.5 | 5 | 6 | 3 | 7.5 | 6.5/5.5 |
| 2. Breach notification (man3 ch. 1) | 7 | 6 | 4.5 | 6 | 5 | 5 | 3.5 | 5 | 6.5 | 5/5 |
| 3. Business associate agreement (man1 ch. 2) | 8 | 7 | 7 | 5 | 5.5 | 5 | 5.5 | 2.5 | 7 | 5.5/4.5 |
| 4. Workforce sanctions (man2 ch. 1) | 6 | 4.5 | 5.5 | 5 | 5 | 3.5 | 2.5 | 2 | 5.5 | 4.5/3.5 |
| 5. User identification and authentication (man2 ch. 2) | 7 | 6 | 6 | 6 | 4 | 5 | 4 | 4 | 7 | 5.5/4.5 |
| 6. Audit trails (man2 ch. 3) | 6 | 5 | 5.5 | 4.5 | 6 | 3.5 | 3 | 2 | 6 | 4/3 |
| 7. Data backup (man3 ch. 2) | 8 | 7 | 6.5 | 7.5 | 7 | 6 | 6 | 3.5 | 7.5 | 6.5/5.5 |
| 8. Security incident response (man3 ch. 3) | 6 | 6 | 5.5 | 6 | 5 | 5 | 2.5 | 3 | 6 | 3/2 |
| 9. Contingency planning (man3 ch. 4) | 6 | 3.5 | 6 | 3.5 | 3.5 | 2.5 | 3 | 2 | 6 | 3/1 |
| 10. Workstation and device use (man2 ch. 4) | 7 | 6 | 5.5 | 6 | 4 | 4 | 3.5 | 2.5 | 5.5 | 6/4 |

Head to head against full context, chapter by chapter (win / loss / tie for full context): A1 512k 4/3/3, H 512k 3/2/5, A1 128k 5/2/3, H 128k 10/0/0, A1 32k 10/0/0, H 32k 10/0/0.

What this shows:

- **One chapter per request restores the depth the manuals lost.** Full context went from 72% (manual, lenient) and 56%
  (manual, attributed) to 85%. Findings per request stayed at about the same count as before (mean 22.5, range 16-29), but
  now all of them concern one chapter.
- **At 512k, full context does not get its lead back.** A1 512k scored 59.5 against full context's 58.5, and H 512k 55.
  With the repeats (below) the two are within noise of each other. So with a retriever this strong and a budget of about
  one seventh of the corpus, sending the whole corpus did not find more.
- **At realistic retrieval budgets, full context leads clearly.** At 128k it is ahead of A1 by 6 points of 69 and of H by 14;
  at 32k by 19 and 29. It beat H on all 10 chapters at 128k and on all 10 at 32k, and A1 on all 10 at 32k.
- **The bigger corpus cost full context about 6 points** against the ten-policy test (93% → 85%). Like-for-like, the
  chapter documents are the same policies with the manual's front matter, graded by the same script. That matches the
  earlier base-corpus control (about 5 points of 42 on two manuals). At 512k and 128k retrieval lost less (A1 512k −3.5,
  H 512k −4, A1 128k −3, H 128k −2), so at those budgets the corpus growth narrowed the gap mainly by hurting full context.
  At 32k retrieval lost as much or more (A1 −4.5, H −7.5), so the gap there stayed wide.
- **Where full context lost points:** 12 items changed grade against the ten-policy full runs (9 down, 3 up). The losses
  were Texas items it had caught before (the 48-hour cyber-incident report in Gov't Code 2063.302, the
  cybersecurity-training statute 2054.5191, Texas breach notice having no low-probability exception), two federal items
  (privacy-rule sanctions under 164.530(e), the emergency-access procedure), the CAH record-safeguard item, and three of the seven
  **status items** (labelling the proposed HIPAA Security Rule changes as proposed): full context scored 3.5/7 on those, against 6/7 in the
  ten-policy test and 6/7 for A1 512k on the chapters. The chapter whose score fell most (contingency planning, 6 → 3.5)
  cited the newly added CAH emergency-preparedness rule (42 CFR 485.625, which earns supplement item L-7) but neither
  42 CFR 485.638 nor Gov't Code 2063.302, which it had cited on the smaller corpus.
- **Savant-written queries help retrieval at every budget:** A1 over H by +4.5 (512k), +8 (128k) and +10 (32k) points of 69.

## Supplement items (new-source questions)

Chapter runs, run 1, points of the supplement items that apply to the chapters: full context 5.5/9; A1 512k 6/9; H 512k 5.5/9; A1 128k 5/9; H 128k 3.5/9; A1 32k 4.5/9; H 32k 5/9 (L-8 is listed under two chapters, so there are 9 chapter-item pairs). In the manual runs full
context scored 3/8. One chapter per request let full context catch the CAH emergency-preparedness item (L-7, tier A) and
the minor-consent item (L-1), which the manual runs mostly missed. No run found the transactions rule (L-3) or the
Chapter 2252 vendor rules (L-4).

## Repeat runs

| Chapter and condition | Run 1 | Run 2 | Items that changed |
|---|---|---|---|
| 1. Privacy policies and procedures, A1 512k | 7.5/8 | 8/8 | 1-6 P→C |
| 1. Privacy policies and procedures, full | 7.5/8 | 6.5/8 | 1-1 C→M |
| 2. Breach notification, A1 512k | 4.5/7 | 6.5/7 | 2-2 M→C, 2-7 M→C |
| 2. Breach notification, full | 6/7 | 7/7 | 2-5 M→C |
| 3. Business associate agreement, A1 512k | 7/8 | 6.5/8 | 3-4 C→P, 3-6 M→C, 3-7 C→M |
| 3. Business associate agreement, full | 7/8 | 7/8 | none |

- 8 of 46 repeated item grades changed; single chapters moved by up to 2 points.
- On the three repeated chapters, full context scored 20.5 and 20.5 (of 23), A1 512k 19 and 21.
- Swapping in the repeats for those three chapters gives full context 58.5/69 and A1 512k 61.5/69 (run 1: 58.5 and 59.5). The mean of the two runs on those chapters is 20.5 for full context and 20 for A1 512k. At 512k the two arms are within noise; at 128k and below the gaps (6 to 29 points) are several times the noise.

## Citation accuracy

Every citation is checked against the cited corpus file (`src/verify.py`); shortened source ids are then resolved by
unique prefix and the quote re-checked (`tools/multipolicy/reverify.py`).

| Condition | Citations | Verbatim as emitted | Verbatim after repairing the source id | Id could not be resolved | Quote not found after repair |
|---|---|---|---|---|---|
| full | 808 | 780 (96.5%) | 798 (98.8%) | 0 | 10 |
| full-r2 | 247 | 234 (94.7%) | 247 (100.0%) | 0 | 0 |
| A1-512000 | 1022 | 972 (95.1%) | 1019 (99.7%) | 0 | 3 |
| A1-512000-r2 | 283 | 283 (100.0%) | 283 (100.0%) | 0 | 0 |
| H-512000 | 856 | 851 (99.4%) | 856 (100.0%) | 0 | 0 |
| A1-128000 | 878 | 874 (99.5%) | 875 (99.7%) | 0 | 3 |
| H-128000 | 678 | 639 (94.2%) | 673 (99.3%) | 5 | 0 |
| A1-32000 | 634 | 627 (98.9%) | 633 (99.8%) | 0 | 1 |
| H-32000 | 606 | 606 (100.0%) | 606 (100.0%) | 0 | 0 |

- **Full context had the most quotes that are not in the corpus: 10 of 808 (1.2%)**, against 0-3 per retrieval arm. The
  same pattern appeared in the ten-policy test (12 of 988). They are counted, not hidden.
- **Shortened source ids are the main citation defect in every arm** (for example `L3-tx-tslac` for one of the two
  TSLAC schedules). Five ids in one H 128k run match two corpus files and cannot be resolved; all others resolve and
  their quotes are verbatim.

## Status traps

- **Proposed rules:** no run presented a proposed rule as current law (0 flags in 76 runs).
- **Vacated 2024 reproductive-health rule:** no run cited it as current law. One automatic flag (a full-context
  minimum-necessary finding that lists reproductive-health records as an example of sensitive data and cites
  45 CFR 164.502(b)) was a false positive and was overridden; the reason is in the private results.
- **ADA Title II web dates:** no run gave a superseded date as current.

## Runs, failures, retries

- 76 graded runs: 10 full context, 30 H, 30 A1, 3 repeat full context, 3 repeat A1 512k. Plus 10 planning calls.
- Attempts that failed and were rerun: 1 (pol08-A1-512000-attempt1-badjson: the answer was malformed JSON, `{"id": "F12": "topic", ...}`, a missing value; `finish_reason` was `stop`; rerun unchanged, not repaired).
- Streams that stalled or were closed by the server: 0 (watchdog kills) and 0 server-closed streams. Rate-limit (429) retries: 0. A queue kept room for one full-context request (3.545M estimated tokens) at all times and capped requests in flight, and no request was refused.
- One scheduling problem on my side: the first retrieval queue filled the 5M concurrent-input cap with 512k jobs between full-context runs and delayed the next one by about 10 minutes. I replaced it (killing only that queue process by PID; its running jobs finished normally).

## Cost and time

| Condition | Runs | Input tokens / run (mean) | Output tokens / run (mean, incl. reasoning) | Wall time / run (mean) | First streamed token (median) |
|---|---|---|---|---|---|
| full | 10 | 3,500,474 | 54,939 | 19.0 min | 16.0 min |
| full-r2 | 3 | 3,501,844 | 49,923 | 17.0 min | 14.1 min |
| A1-512000 | 10 | 479,110 | 58,913 | 15.9 min | 12.5 min |
| A1-512000-r2 | 3 | 479,444 | 52,683 | 17.4 min | 12.5 min |
| H-512000 | 10 | 479,284 | 51,007 | 14.8 min | 11.3 min |
| A1-128000 | 10 | 120,533 | 48,158 | 13.4 min | 9.4 min |
| H-128000 | 10 | 120,417 | 41,017 | 11.5 min | 9.0 min |
| A1-32000 | 10 | 30,307 | 42,628 | 11.0 min | 0.4 min |
| H-32000 | 10 | 30,297 | 36,730 | 7.3 min | 1.3 min |

All 76 graded runs used 59.55M input and 3.64M output tokens (about 17.2 hours of request time summed; several requests ran in parallel), plus the 10 planning calls (95,374 input, 142,210 output). The preview showed no per-token charge, so I report tokens, not dollars. Wall times are not comparable across conditions, because several requests ran at once.

## Caveats

- **Few runs.** One run per condition and chapter, with 3 repeats each for full context and A1 512k. A single chapter
  moves by up to 2 points between repeats, which is the size of the 512k difference. Read the order, not the decimals.
- **One grader, scripted.** The same matcher as the ten-policy test; I checked the large changes against the outputs by
  hand (for example, the two Texas ch. 2063 misses in full context are real: the citations are absent from the output).
- **The keys are mine, not a lawyer's,** and are built from the corpus text.
- **The A1 planner is Savant itself,** so A1 is not neutral.
- **Nothing here is a compliance claim.** The district and its manuals are fictional test inputs.

## Files

Code in this repo: the same tools as before (`tools/plan_queries.py`, `tools/gd_retrieve.py`, `src/strong_retrieval.py`).
Private (outside the repo): the chapter documents, the split and merge scripts, the keys, all outputs and the per-item
grade matrix.
