# Ten more policies: full context vs. hybrid retrieval

**Question:** the first two documents showed full context beating BM25 retrieval (`docs/baseline-comparison.md`). Does that
hold on a larger, more varied set of documents, and against a much stronger retriever?

This is a research evaluation, not legal advice. Nothing here is a compliance claim. The answer keys are my reading of the
corpus text, not a legal opinion.

## What was tested

- **Documents:** 10 real, fill-in-the-blank HIPAA policy templates from a commercially licensed collection (not named here).
  I filled the blanks for one fictional Texas hospital district (a critical access hospital plus a rural clinic) and
  adopted each as of January 1, 2026. The templates are federal-only, so each one has Texas-law and status gaps built in. The
  templates, the filled versions and the answer keys are **not in this repository**. They live outside it and are not
  published. This file describes the policies by topic only. Size: 415 to 4,208 tokens each.
- **Answer keys:** 69 items over the 10 policies (31 tier A = core, 38 tier B = secondary or judgment call). I wrote them
  from the corpus text (`corpus/`) and froze them before opening any model output for these policies (sha256 of the key file
  recorded: `08bf5ba2…8476c3f`). Seven items are *status* items (a final rule that is not yet effective, or a proposed
  rule). They are credited only if the model's own text labels the source final-not-yet-effective or proposed.
- **Arms (same model `subq-savant-1.4`, same prompt v2, same JSON schema, same quote checker):**
  - **Full context:** all 58 sources, about 2.09M tokens.
  - **H (hybrid retrieval):** `src/strong_retrieval.py` plus `tools/gd_retrieve.py`. 512-token chunks with 128-token overlap
    (5,513 chunks), BGE-M3 dense plus BM25, reciprocal-rank fusion, then a bge-reranker-v2-m3 cross-encoder. One query per
    paragraph of the policy plus one for the whole policy. Packed greedily into a 32k, 128k or 512k token budget with a 15%
    per-source cap. Retrieval ran on a separate GPU machine that never had the API key.
  - **A1 (H plus Savant-planned queries):** Savant reads the policy plus the corpus table of contents (ids, titles,
    citations, no law text) and writes targeted search queries. Those are added to H's paragraph queries. Same budgets.
    Planning cost for all 10 policies: 70,004 input and 145,842 output tokens, about 3.6 minutes each, 555 queries.
- **Grading:** C = 1, P = 0.5, M = 0, all items equal (same rule as `docs/demo-grading.md`). First pass is a scripted
  matcher over the model's JSON. It looks for the controlling provision and the substance. C requires a finding or an
  attorney-review item. A hit only in the "applicable rules" table gives P. Status items match on the model's own wording. I
  then checked a sample of borderline grades by hand and changed one (see caveats). The lenient variant of the matcher is in
  the private results folder. It moves any condition by at most 1.5 points of 69 and does not change the order.

## Result

| | Full context (2.09M) | H 512k | A1 512k | H 128k | A1 128k | H 32k | A1 32k |
|---|---|---|---|---|---|---|---|
| All 69 items | **64.5/69** (93%) | **59/69** (86%) | **63/69** (91%) | **46.5/69** (67%) | **55.5/69** (80%) | **37/69** (54%) | **44/69** (64%) |
| Tier A (31 core items) | **29/31** (94%) | **26.5/31** (85%) | **28.5/31** (92%) | **19/31** (61%) | **26.5/31** (85%) | **10.5/31** (34%) | **19.5/31** (63%) |
| Tier B (38 secondary items) | **35.5/38** (93%) | **32.5/38** (86%) | **34.5/38** (91%) | **27.5/38** (72%) | **29/38** (76%) | **26.5/38** (70%) | **24.5/38** (64%) |

Score per policy (points; the per-policy item count is in the third column):

| # | Topic | Items (A/B) | Full context (2.09M) | H 512k | A1 512k | H 128k | A1 128k | H 32k | A1 32k |
|---|---|---|---|---|---|---|---|---|---|
| 1 | Privacy policies and procedures manual (HIPAA Privacy Rule) | 8 (5/3) | 7.5 | 8 | 7.5 | 5 | 7 | 3 | 3.5 |
| 2 | Breach notification | 7 (4/3) | 6.5 | 5 | 4.5 | 5 | 5 | 5 | 3 |
| 3 | Business associate agreement (billing/collections vendor) | 8 (4/4) | 7 | 6.5 | 7 | 5.5 | 6 | 5 | 5 |
| 4 | Workforce sanctions (discipline for privacy/security violations) | 6 (2/4) | 5.5 | 5.5 | 5.5 | 5 | 5.5 | 3 | 4 |
| 5 | User identification and authentication (passwords) | 7 (4/3) | 7 | 6 | 7 | 5 | 6.5 | 3 | 5 |
| 6 | Audit trails / system activity logging | 6 (2/4) | 6 | 4.5 | 6 | 3 | 5 | 3 | 3.5 |
| 7 | Data backup | 8 (3/5) | 7.5 | 7 | 7 | 5 | 7 | 6 | 7 |
| 8 | Security incident response and reporting | 6 (2/4) | 6 | 5.5 | 5.5 | 6 | 5 | 3.5 | 4.5 |
| 9 | Contingency planning / disaster recovery | 6 (2/4) | 6 | 4.5 | 6 | 3 | 3 | 2 | 4 |
| 10 | Workstation and device use | 7 (3/4) | 5.5 | 6.5 | 7 | 4 | 5.5 | 3.5 | 4.5 |
| | **Total** | 69 (31/38) | **64.5** | **59** | **63** | **46.5** | **55.5** | **37** | **44** |

- **Full context is best overall (93%), but A1 at 512k is within about 1.5 points of 69 (91%).** Run-to-run noise is about
  one item per policy (see repeats), so I do not read that gap as a real difference. Across the 10 policies, full beat H 512k
  on 7, lost on 2 and tied on 1. Against A1 512k it won 3, lost 1 and tied 6.
- **The ranking at every budget is Full ≥ A1 512k > H 512k > A1 128k > H 128k > A1 32k > H 32k.** The strong retriever
  closes most of the gap that BM25 left at 128k, but only when it is given about a quarter of the corpus (512k).
- **Savant-written queries help most when the budget is small.** A1 over H: +4 points at 512k (5 policies better, 2 worse),
  +9 at 128k (7 better, 1 worse), +7 at 32k (8 better, 1 worse). A1 at 128k beats H at 128k, and A1 at 128k is behind H at 512k by 3.5.
- **At 32k and 128k retrieval misses core Texas items.** Tier A at 32k: H 34%, A1 63%. The misses are mostly Texas
  provisions that the policy text never names (EHR U.S.-only storage and TPO-only access, state cyber-incident reporting,
  Public Information Act exceptions, the workforce-training statute, record retention rules). A paragraph-level query for a
  generic backup or logging paragraph does not pull those in.
- **Where full context also missed:** 2 items. One is a status item (a final rule's business-associate transition).
  The other is a public-information issue about personal devices.
- **Status errors:** no run presented a proposed rule as current law. The scripted check raised one flag
  (a password-rotation finding that cites the proposed rule). I read it and it is a false positive: the finding uses the
  proposed rule only for MFA guidance and does not call it law.

## Cost and time

Tokens are as the API reported them. Wall times are not comparable across conditions, because up to five requests ran at
once on one account and several were queued behind rate limits.

| Condition | Runs | Input tokens / run (mean) | Output tokens / run (mean, incl. reasoning) | Wall time / run (mean) |
|---|---|---|---|---|
| Full context (2.09M) | 10 | 2,091,114 | 57,556 | 16.0 min |
| H 512k | 10 | 467,963 | 49,337 | 12.2 min |
| A1 512k | 10 | 478,220 | 52,143 | 11.0 min |
| H 128k | 10 | 120,040 | 46,731 | 9.9 min |
| A1 128k | 10 | 120,080 | 48,090 | 10.5 min |
| H 32k | 10 | 30,053 | 41,112 | 10.1 min |
| A1 32k | 10 | 30,187 | 40,386 | 9.3 min |

All 73 graded runs (70 primary plus 3 repeats) used 39.65M input and 3.51M output tokens, plus the planning calls above.
The preview API showed no per-token charge to me, so I report tokens rather than dollars. At full context a 2.09M-token
request is about 70 times the input of a 32k request for a document that is itself only 0.4 to 4.2k tokens.

## Citation accuracy

Every citation (source id, section, quote) is checked against the cited corpus file by `src/verify.py`.

| Condition | Citations | Verbatim (exact or near) as emitted | Quote not found | Section not in source | Unknown source id as emitted | Verbatim after repairing the source id | Quote-verbatim rate after repair |
|---|---|---|---|---|---|---|---|
| Full context (2.09M) | 988 | 976 (98.8%) | 12 | 3 | 0 | 976 | 98.8% |
| H 512k | 829 | 789 (95.2%) | 0 | 0 | 40 | 829 | 100.0% |
| A1 512k | 1060 | 1042 (98.3%) | 9 | 3 | 9 | 1051 | 99.2% |
| H 128k | 755 | 750 (99.3%) | 1 | 0 | 4 | 754 | 99.9% |
| A1 128k | 899 | 892 (99.2%) | 2 | 1 | 5 | 897 | 99.8% |
| H 32k | 614 | 614 (100.0%) | 0 | 0 | 0 | 614 | 100.0% |
| A1 32k | 728 | 696 (95.6%) | 0 | 0 | 32 | 728 | 100.0% |

- **The "unknown source id" flags in the retrieval arms are a source-id formatting problem, not invented law.** The model
  truncated the id (`L2-tx-hsc-ch181` for `L2-tx-hsc-ch181-medical-records-privacy`), used the wrong layer tag (L2 for L3)
  or shortened a name. All 90 resolve to exactly one corpus file by prefix, layer-less prefix or a 0.9 string match
  (`tools/multipolicy/reverify.py`), and every quote is then verbatim. The checker marks them bad because it does exact
  file lookup. It happened mostly at 512k and in A1 at 32k, where the model cited many Texas chapters.
- **Quotes not found (12 in the full runs, 9 in A1 512k, 3 elsewhere) are about 1%** and were counted, not hidden. In
  the full runs 3 section references also did not appear in the cited file.
- Retrieval arms can only quote what they were given, so 32k and 128k have fewer citations but a similar rate.

## Repeat runs

Full context, same input, run twice:

| Policy | Run 1 | Run 2 | Items that changed |
|---|---|---|---|
| Privacy policies and procedures manual | 7.5/8 | 6.5/8 | 1-5: C→M |
| Breach notification | 6.5/7 | 7/7 | 2-5: P→C |
| Business associate agreement | 7/8 | 7/8 | 3-2: C→P, 3-7: M→P |

4 of the 23 graded items changed (two up, two down), and the total went from 21 to 20.5 points. A single policy can move by a point. That is the noise floor for the table above.

## Runs, failures, retries

- 73 graded runs: 10 full, 30 H, 30 A1, 3 repeat full. Plus 10 query-planning calls.
- Attempts that failed and were rerun, with the failed outputs kept privately: 5 server-closed streams
  (`ChunkedEncodingError` or a stream that ended before the end marker) on 3 full and 2 retrieval runs, 1 full run whose answer was malformed JSON
  (a doubled key; not hand-edited, rerun), and 1 retrieval run that returned reasoning but no answer.
- The API enforces a concurrent-input-token limit as well as tokens per minute, and two 2.09M-token requests fit at once. A
  small queue (`tools/multipolicy/queue.py`) admitted jobs under that cap and retried the 429s. The API returned 429 about 93
  times; those requests were rejected before running.

## Caveats

- **One grader pass.** The grading is scripted, with a hand check of a sample of borderline items. I changed one grade by
  hand (a partial credit in one 32k run). Rescoring by hand would move individual cells by a point or so. The key and the
  matcher are private, so this evaluation cannot be reproduced from the repository alone.
- **The keys are mine, not a lawyer's.** They are built from the corpus text, so by construction they test whether the
  tool finds what is in the corpus. Law outside the corpus is not tested.
- **Short, template-style documents.** Each policy is a single, narrow, federal-only template. The result may differ on long
  or many-issue documents, where retrieval has more to choose among and more to miss.
- **One retriever stack, not tuned.** The 512k budget is about a quarter of the corpus, so it is not a small-budget RAG
  setup. 32k and 128k are the realistic RAG sizes, and those are where full context is ahead by 13 to 39 points.
- **Savant plans A1's queries and answers from them,** so A1 is not a neutral third party. The planner saw only the policy text and a table of contents.
- **Items are weighted equally** and tiers A/B are my judgment. A different weighting would change the percentages, not the order.
- **Nothing here is a compliance claim.** The policies are fictional-district test inputs.

## Files

Code in this repo: `src/strong_retrieval.py`, `tools/gd_retrieve.py`, `tools/plan_queries.py`, `tools/multipolicy/`.
Private (outside the repo): the filled policies, the keys, all outputs and the per-item grade matrix.
