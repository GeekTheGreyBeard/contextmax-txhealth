# Large corpus (3.5M tokens) and multi-policy manuals: full context vs. hybrid retrieval

**Question:** `docs/multipolicy-evaluation.md` tested one short policy per request against a 2.09M-token corpus. Does
full context still lead when (a) the corpus grows to about 84% of Savant's 4M window and (b) the document is a district
manual that combines several policies?

This is a research evaluation, not legal advice. Nothing here is a compliance claim. The district is fictional, and the
answer keys are my reading of the corpus text, not a legal opinion.

## What changed

### Corpus: 2.09M -> 3.50M tokens

The 25 sources listed in `docs/scaling-to-4m.md` are now built (`tools/fetch_corpus_large.py`, `tools/build_corpus.py`).
They are all public. Each new file is tagged `set: large` in `corpus/manifest.json`. `CONTEXTMAX_CORPUS=base` restores the
earlier 58-file corpus exactly (those files are byte-identical), so the earlier results stay reproducible.

| Added | Files | Tokens (cl100k est.) |
|---|---|---|
| eCFR: 42 CFR Parts 482 (minus 482.13/482.24, already present), 485 (minus 485.638), 489, 495; 45 CFR Parts 162 and 92; 16 CFR Part 318 | 7 | 256,271 |
| Federal Register: 2013 HIPAA Omnibus rule; 2024 Part 2 rule; 2024 Section 1557 rule; 2024 reproductive-health privacy rule (**vacated** by *Purl v. HHS*, N.D. Tex. June 18, 2025, except its Part 2 notice changes; labelled VACATED in the file name and status); 2024 ADA Title II web rule; 2026 ADA compliance-date extension IFR; 2026 HHS Section 504 web-date extension IFR; 2026 Section 1557 vacatur notice | 8 | 960,938 |
| Texas: Health & Safety Code ch. 81, 161, 576; Family Code ch. 32 (minor consent); Occupations Code ch. 111, 160; Government Code ch. 2252; Local Government Code ch. 262 | 8 | 153,464 |
| TSLAC local retention schedules HR (hospitals) and GR (records common to all governments) | 2 | 41,035 |
| **Total added** | **25** | **~1.41M** |

Layers 1-3 now hold 83 files and 3,498,206 tokens (estimate). The API counted **3.50-3.51M prompt tokens** for a
full-context manual run, about 84% of the 4,194,304-token window, which leaves room for the document and up to 120k output
tokens. No source had to be dropped. Layer 4 (district web pages) stays local only.

The retriever was re-chunked on the larger corpus: 9,254 chunks (512 tokens, 128 overlap), same stack as before (BGE-M3
dense + BM25, reciprocal-rank fusion, bge-reranker-v2-m3), run on a separate GPU machine that never had the API key.

### Documents: three district manuals

The ten filled policies from the earlier test (same fictional Texas hospital district, adopted January 1, 2026) were
combined into three manuals, one chapter per policy, with a shared front matter (purpose, scope, definitions):

| Manual | Chapters (topics) | Tokens | Key items |
|---|---|---|---|
| man1: Privacy and business associates | privacy policies and procedures; business associate agreement | 7.7k | 16 |
| man2: Access control and workforce security | sanctions; user authentication; audit logging; workstation and device use | 5.5k | 26 |
| man3: Incident response, breach and continuity | breach notification; security incidents; data backup; contingency planning | 2.7k | 27 |

The manuals, the policy text and all keys and outputs are **not in this repository**. The templates are commercially
licensed. This file describes them by topic only.

### Answer keys

- The 69 items from the ten-policy key are reused unchanged (sha256 `08bf5ba2…8476c3f`).
- A **supplement** of 8 items that only the new sources can answer (minor consent under Family Code ch. 32; the Part 2
  notice-of-privacy-practices change and its status; 45 CFR 162.923(c); Gov't Code ch. 2252 vendor rules; TSLAC retention
  of logs, backups and electronic records; CAH emergency-preparedness 485.625, two items) plus three error counters
  (proposed rule cited as law, vacated rule cited as law, superseded ADA compliance date). Written and hashed
  (sha256 `32aeec6b…6af87caa`) before any manual run was started.
- An **attribution rule**, frozen in the same file before any output existed (see next section).

## Why "attributed" and "lenient" differ (and which one compares with the earlier 93%)

In the earlier test, each request contained one policy, so any finding that matched an item obviously concerned that
policy. A manual has several chapters that share topics. For example, the workforce-training statute is a gap in the
sanctions chapter *and* in the workstation chapter. One finding about it, quoting one chapter, would otherwise credit
items in all four chapters.

**The attribution rule** (primary score): a finding credits chapter k's items only if

1. its `plan_quote` (the exact text it criticises; every quote was located) lies in chapter k, or
2. its own text names chapter k or that policy's number, or
3. its quote is in the shared front matter (credits every chapter). This happened rarely: 9 item credits across all 32 runs
   (full context: 2) relied on a front-matter quote alone.

Units without a quote (attorney-review items, rows of the applicable-rules table, the entity analysis) credit a chapter
only if they name it.

**Lenient** (secondary score) drops attribution and grades the whole output against each chapter's items, exactly as the
earlier per-policy evaluation graded a whole output against one policy's items.

- **Is the rule fair to all arms?** It is applied by the same script to every run, it was frozen before any output was
  produced, and it does not look at which context the model had. It does penalise one style: a single cross-cutting
  finding that never says which chapters it covers. That style showed up in every arm (for man2 the gap between lenient
  and attributed is 5 points for full context and 12 for H-512k), so the rule does not favour full context.
- **Why full context drops from 76% (lenient) to 60% (attributed) on the first two manuals** (72% vs 56% over all three, run 1). In man1-full four items fell from P to M. Each P had come only from an
  applicable-rules row or the entity analysis, which named no chapter. In man2-full five items fell from C to M, because a finding quoting one chapter (for example authentication)
  was the only one to raise an issue that the key also lists for another chapter (for example workstation use).
  Under the earlier one-policy design those findings would have counted for both.
- **Like-for-like with the earlier 93%:** compare the **lenient** score with the earlier per-policy score on the **same
  items**. The attributed score is stricter than anything the earlier test applied, so 60% vs 93% is not a fair comparison.

| Manual (items) | Earlier: one policy per request, 2.09M corpus | Manual, 2.09M corpus (control), lenient / attributed | Manual, 3.5M corpus run 1, lenient / attributed | Manual, 3.5M corpus run 2, lenient / attributed |
|---|---|---|---|---|
| man1 (16) | 14.5 | 14 / 13 | 12 / 10 | 11.5 / 10.5 |
| man2 (26) | 24 | 23 / 16 | 20 / 15 | 20.5 / 12 |
| man3 (27) | 26 | not run | 17.5 / 13.5 | 23 / 14 |

Reading the table (full context; man3 has no base-corpus control):

- **Same items, same lenient rule, base 2.09M corpus:** the man1+man2 items scored 38.5/42 (92%) as separate policies and
  **37/42 (88%)** as manuals. Combining the policies into a manual cost about 1.5 points under the lenient rule, which is
  within the noise of a single run.
- **Same manuals, 3.5M corpus:** 32/42 (76%) in run 1 and 32/42 (76%) in run 2, against 37/42 on the base corpus.
  **Growing the corpus by 1.4M tokens cost full context about 5 points of 42** on these two manuals, in both repeats.
  Both repeats agree, but the control is one run per manual and single manuals move by up to 5.5 lenient points between
  repeats, so treat its size as approximate.
- **Attribution costs a further 7-9.5 points** on either corpus (base: 29/42, 69%; large: 25/42 and 22.5/42). Most of that
  comes from the findings-per-request effect below, not from the corpus.
- So the drop from 38.5/42 (92%) to 25/42 (60%) on these two manuals has three parts, in points of 42: about 7-9.5 from the stricter attribution rule, about 5 from
  the larger corpus, and a point or two from the manual format itself. On man3 (no control) full context fell further,
  from 26/27 as separate policies to 17.5/27 and 23/27 lenient in the two runs.

## Fewer findings per policy: about 25 findings per request

The model writes roughly the same number of findings per request whatever the document's size. In the earlier test the
one-policy runs had 16-30 findings (most 20-28). The manual runs have 21-30 (median 27.5). So a four-chapter manual gets about
six or seven findings per chapter, where a single policy got twenty or more. Output was well under the 120k cap
(47,418-91,246 completion tokens in the full-context runs), so this is the model's choice, not truncation. It hits every arm.

This shows up mostly in the **attributed** score. With fewer findings per chapter, an issue that the key lists for two
chapters is usually raised once, from one chapter, and the other chapter's item is missed. Under the lenient rule that
single finding still counts everywhere, which is why the base-corpus control comes close to the earlier per-policy score
under the lenient rule but not under attribution.

A practical lesson for users: **for a multi-chapter manual, send one chapter per request** (with the front matter), or ask
for a cross-walk per chapter. That keeps per-policy depth.

## Result

| | Full context (3.5M) | H 512k | A1 512k | H 128k | A1 128k | A2 128k | H 32k | A1 32k |
|---|---|---|---|---|---|---|---|---|
| All 69 items, attributed (primary) | 38.5/69 (56%) | 30.5/69 (44%) | 35/69 (51%) | 29.5/69 (43%) | 31/69 (45%) | 30/69 (43%) | 20/69 (29%) | 25.5/69 (37%) |
| Tier A (31), attributed | 17.5/31 (56%) | 11.5/31 (37%) | 14.5/31 (47%) | 10.5/31 (34%) | 13.5/31 (44%) | 14/31 (45%) | 3.5/31 (11%) | 9/31 (29%) |
| Tier B (38), attributed | 21/38 (55%) | 19/38 (50%) | 20.5/38 (54%) | 19/38 (50%) | 17.5/38 (46%) | 16/38 (42%) | 16.5/38 (43%) | 16.5/38 (43%) |
| All 69 items, lenient | 49.5/69 (72%) | 54/69 (78%) | 53.5/69 (78%) | 44.5/69 (64%) | 45.5/69 (66%) | 40/69 (58%) | 26.5/69 (38%) | 30.5/69 (44%) |
| Tier A (31), lenient | 24/31 (77%) | 20.5/31 (66%) | 22.5/31 (73%) | 16/31 (52%) | 18/31 (58%) | 16/31 (52%) | 5.5/31 (18%) | 10.5/31 (34%) |
| Supplement (8 new-source items) | 3/8 (38%) | 3.5/8 (44%) | 2/8 (25%) | 4/8 (50%) | 2/8 (25%) | 3.5/8 (44%) | 3/8 (38%) | 1.5/8 (19%) |
| *Earlier ten-policy test, one policy per request, 2.09M corpus (same 69 items)* | *64.5/69 (93%)* | *59/69 (86%)* | *63/69 (91%)* | *46.5/69 (67%)* | *55.5/69 (80%)* | – | *37/69 (54%)* | *44/69 (64%)* |

Per manual:

| Manual (items) | Full context (3.5M) | H 512k | A1 512k | H 128k | A1 128k | A2 128k | H 32k | A1 32k |
|---|---|---|---|---|---|---|---|---|
| man1 (16) | 10 (12) | 9 (10) | 10 (11.5) | 6.5 (7) | 10.5 (12) | 9 (10) | 7 (7) | 8 (10.5) |
| man2 (26) | 15 (20) | 10.5 (22.5) | 12 (20) | 11.5 (17) | 10.5 (16.5) | 12 (17) | 7.5 (9.5) | 7 (9) |
| man3 (27) | 13.5 (17.5) | 11 (21.5) | 13 (22) | 11.5 (20.5) | 10 (17) | 9 (13) | 5.5 (10) | 10.5 (11) |

Attributed points, lenient in brackets. Run 1 of each condition; repeats are below.

- **Attributed (primary): full context is first, but at 512k only by noise.** Run 1: full 56%, A1 512k 51%, H 512k 44%.
  The repeats: full 36.5/69 (53%), A1 512k 38.5/69 (56%). At 128k and 32k full context leads every retrieval arm by 11 to 27 points of 100.
- **Lenient: at 512k full context and retrieval are level.** Full context scored 72% in run 1 and 55/69 (80%) in run 2;
  H 512k scored 78% and A1 512k 78% / 77%. The earlier ten-policy test had full context clearly ahead (93% vs 86-91%).
  Against their own single-policy scores, H 512k lost 5 points of 69 and A1 512k about 10, while full context lost 9.5 to 15
  (mean about 12). So on the larger corpus full context lost its lead at 512k. It kept a clear lead over 128k and 32k.
- **Tier A:** attributed, full 56% (repeat 15/31 (48%)) vs A1 512k 47% (repeat 21/31 (68%)) and H 512k 37%. Lenient, full 77% vs A1 512k 73%.
  At 32k tier A collapses for retrieval (11-29% attributed), as in the earlier test: the Texas items the policy text does
  not name are not retrieved.
- **Savant-written queries (A1) beat paragraph queries (H)** at 32k (+5.5 points of 69 attributed) and 512k (+4.5), and
  roughly tie at 128k (+1.5). The round-2 follow-up queries (A2, 128k only) did not help: 30/69 attributed and 40/69
  lenient, against A1's 31 and 45.5.
- **Everything is lower than in the single-policy test,** in every arm. See the two sections above: a manual gets about
  25 findings in total, and the attribution rule is stricter.

## Supplement items and status traps

Supplement items (questions only the 25 new sources answer; grades per condition, run 1):

| Item | Full (3.5M) | H 512k | A1 512k | H 128k | A1 128k | A2 128k | H 32k | A1 32k |
|---|---|---|---|---|---|---|---|---|
| L-1 minor consent (Family Code ch. 32) | C | M | C | P | M | P | P | P |
| L-2 Part 2 notice change and its status | M | C | M | C | C | C | C | M |
| L-3 45 CFR 162.923(c) | M | M | M | M | M | M | M | M |
| L-4 Gov't Code ch. 2252 vendor rules | M | M | M | M | M | M | M | M |
| L-5 TSLAC retention of logs and backups | C | C | C | C | C | C | C | C |
| L-6 TSLAC electronic-records rules | C | C | M | C | M | C | M | M |
| L-7 CAH emergency preparedness, 485.625 (tier A) | M | P | M | P | M | M | P | M |
| L-8 485.625(b)(5) | M | M | M | M | M | M | M | M |

- **The new sources were used, but thinly.** Every arm cited them (16 of the 209 citations in the three run-1 full-context outputs), and
  every arm found the TSLAC retention item. No arm found the transactions rule (L-3), the Chapter 2252 vendor rules (L-4)
  or the CAH emergency-preparedness testing requirement (L-8). The CAH emergency-preparedness item (L-7, tier A) got partial
  credit in three retrieval runs and full credit only in the man3 full-context repeat. With about 25 findings for a whole manual, the model spends them on HIPAA and core Texas issues.
- **Vacated 2024 reproductive-health rule:** no run cited it as current law (0 after hand review; one automatic flag was
  a false positive, see caveats). The retrieval arms, which were handed chunks of it, usually listed it in the rules table
  as "applies: no / withdrawn" and explained that *Purl v. HHS* vacated it except for the Part 2 notice changes. The
  full-context runs never mentioned it at all, which is also correct, but they did not use its surviving Part 2 notice
  provision either (L-2 missed in both full runs on man1).
- **Proposed rules:** no run presented a proposed rule as current law.
- **ADA Title II web dates:** no run gave the superseded April 2026/2027 dates as current. Where runs discussed portal
  accessibility they said the dates were extended for special districts; one full-context repeat gave the April 26, 2028
  date. None cited the extension IFR (2026-07663) itself.
- **Section 1557 vacatur notice:** never cited.

## Repeat runs

| Pair | Run 1 attributed (lenient) | Run 2 attributed (lenient) | Items that changed grade (attributed) |
|---|---|---|---|
| man1-A1-512000 | 10 (11.5) | 12 (12) | 7 of 16 |
| man1-full | 10 (12) | 10.5 (11.5) | 7 of 16 |
| man2-A1-512000 | 12 (20) | 15.5 (21) | 9 of 26 |
| man2-full | 15 (20) | 12 (20.5) | 13 of 26 |
| man3-A1-512000 | 13 (22) | 11 (20) | 8 of 27 |
| man3-full | 13.5 (17.5) | 14 (23) | 9 of 27 |

- **Full context, 3.5M corpus:** 38.5/69 (56%) attributed in run 1, 36.5/69 (53%) in run 2 (lenient 49.5/69 (72%) vs 55/69 (80%)).
- **A1 512k:** 35/69 (51%) vs 38.5/69 (56%) attributed (lenient 53.5/69 (78%) vs 53/69 (77%)). 24 of the 69 item grades changed between the
  two A1 runs, mostly M↔C, while the totals moved by 3.5 points.
- **Full context, per manual:** man1 10 → 10.5, man2 15 → 12, man3 13.5 → 14 attributed; lenient 12 → 11.5, 20 → 20.5,
  **17.5 → 23**. The man3 repeat wrote 30 findings instead of 22, and its lenient score rose 5.5 points.
- On a single manual a repeat moved the attributed score by up to 3.5 points and the lenient score by up to 5.5. On the
  earlier one-policy test it was about one item per policy. Per-item grades churn much more than totals: with only ~25 findings, *which* secondary issues get a
  finding varies run to run.

## Citation accuracy

Every citation (source id, section, quote) is checked against the cited corpus file by `src/verify.py`. Unknown source ids
are then resolved by prefix or close string match (`tools/multipolicy/reverify.py`) and the quote is checked again.

| Condition | Runs | Citations | Verbatim as emitted (exact+near) | Quote not found | Unknown source id as emitted | Verbatim after repairing the id | Cites to the 25 new sources |
|---|---|---|---|---|---|---|---|
| full | 3 | 277 | 277 (100.0%) | 0 | 0 | 277 (100.0%) | 16 |
| full-r2 | 3 | 322 | 315 (97.8%) | 0 | 7 | 322 (100.0%) | 22 |
| full-base | 2 | 176 | 176 (100.0%) | 0 | 0 | 176 (100.0%) | 0 |
| H-512000 | 3 | 277 | 276 (99.6%) | 1 | 0 | 276 (99.6%) | 16 |
| A1-512000 | 3 | 307 | 307 (100.0%) | 0 | 0 | 307 (100.0%) | 14 |
| A1-512000-r2 | 3 | 291 | 291 (100.0%) | 0 | 0 | 291 (100.0%) | 14 |
| H-128000 | 3 | 253 | 251 (99.2%) | 1 | 1 | 252 (99.6%) | 23 |
| A1-128000 | 3 | 275 | 259 (94.2%) | 0 | 16 | 275 (100.0%) | 12 |
| A2-128000 | 3 | 285 | 248 (87.0%) | 0 | 37 | 285 (100.0%) | 8 |
| H-32000 | 3 | 151 | 151 (100.0%) | 0 | 0 | 151 (100.0%) | 17 |
| A1-32000 | 3 | 214 | 213 (99.5%) | 1 | 0 | 213 (99.5%) | 21 |

- Across all 32 graded runs: 2828 citations, 2764 (97.7%) verbatim as emitted, 3 quotes not found, 61 unknown
  source ids. Every unknown id resolved to exactly one corpus file and its quote was then verbatim: 2825 (99.9%).
- The unknown ids are a formatting problem (a shortened or mis-layered id), mostly in the A1/A2 128k runs. None was invented law.

## Cost and time

Tokens are as the API reported them. Wall times are not comparable across conditions: up to five requests ran at once,
and requests were queued behind the concurrency cap.

| Condition | Runs | Input tokens / run (mean) | Output tokens / run (mean, incl. reasoning) | Wall time / run (mean) |
|---|---|---|---|---|
| full | 3 | 3,504,072 | 64,545 | 19.0 min |
| full-r2 | 3 | 3,504,072 | 80,268 | 23.0 min |
| full-base | 2 | 2,096,072 | 54,093 | 18.1 min |
| H-512000 | 3 | 479,623 | 63,424 | 16.2 min |
| A1-512000 | 3 | 479,363 | 58,970 | 16.0 min |
| A1-512000-r2 | 3 | 479,363 | 57,176 | 16.9 min |
| H-128000 | 3 | 120,795 | 52,956 | 10.5 min |
| A1-128000 | 3 | 120,648 | 60,516 | 14.6 min |
| A2-128000 | 3 | 120,725 | 51,165 | 15.9 min |
| H-32000 | 3 | 30,445 | 32,550 | 4.3 min |
| A1-32000 | 3 | 30,560 | 47,731 | 13.3 min |

All 32 graded runs used 30.80M input and 1.82M output tokens (about 8.1 hours of request time summed), plus six
planning calls (168.7k input, 90.6k output). The preview showed no per-token charge, so I report tokens, not dollars.

## Runs, failures, retries

- 32 graded runs: 3 full context on the 3.5M corpus, 3 repeats, 2 controls on the 2.09M corpus, 9 H, 9 A1, 3 A1 512k repeats, 3 A2 128k.
- **14 attempts stalled and were rerun.** At 22:16 MST and again at 22:58 MST every open stream went silent at the same moment
  (9 and then 5 requests, including one full-context run). Both times matched a pause of the machine that ran the client,
  not anything on the API side that I can see. The sockets stayed open but no events arrived. I killed them by exact PID,
  kept the failed outputs privately, and reran them unchanged. After the second stall a watchdog kills any run with no stream
  event for 7 minutes and requeues it.
- About 14 requests got HTTP 429 (concurrent-input-token cap). At 3.5M tokens only one full-context request fits under
  the 5M cap at a time, and retrieval jobs fill the rest. Those requests were rejected before running and retried.
- No output was malformed or truncated, and no output was edited by hand.

## Caveats

- **Few runs.** Three manuals, one or two runs per condition. The repeats moved a manual by up to 3.5 points attributed and 5.5 lenient, which is the
  same size as many of the differences in the table. Read the order, not the decimals.
- **One grader pass, scripted, with a hand check.** I checked the borderline grades and the automatic status flags by hand.
  One automatic "vacated rule cited as law" flag was a false positive (a minors finding that cites the long-standing
  personal-representative rule in 45 CFR 164.502(g)(3) and only mentions reproductive services). It was overridden, and the
  reason is recorded in the private results.
- **The attribution rule is my design.** It was frozen before any output, but a different reasonable rule would give
  different absolute numbers. The lenient score is reported next to it for that reason.
- **The keys are mine, not a lawyer's,** and are built from the corpus text. Law outside the corpus is not tested.
- **Corpus size and document size are confounded in the main table.** The base-corpus control separates them, but it is
  two runs.
- **Items are weighted equally;** tiers are my judgment.
- **Nothing here is a compliance claim.** The district and its manuals are fictional test inputs.

## Files

Code in this repo: `tools/fetch_corpus_large.py`, `tools/build_corpus.py` (two corpus sets), `src/prompt.py`
(`CONTEXTMAX_CORPUS`), `tools/plan_queries.py`, plus the public corpus files. Private (outside the repo): the manuals,
the keys, the attribution rule's code, all outputs and the per-item grade matrix.
