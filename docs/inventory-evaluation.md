# Corpus-wide inventory test: results (full context vs strong retrieval)

Spec and grading procedure: `docs/inventory-spec.md` (frozen and committed in `633492d` before any output; private key
sha256 `1181c061...`, 49 clocks, tier A 26 / tier B 23, 4 federal/Texas disagreements). Research evaluation, not legal
advice; no compliance claims.

## What was asked
No document. One request per condition: "inventory every fixed time limit in the corpus for (A) answering a patient's
request about their own records, (B) breach / security-incident notification, (C) retention of patient records and
HIPAA / Part 2 documentation; give status and a verbatim citation for each; list where federal and Texas law set
different clocks for the same duty." Retrieval had only the task wording to search with: H = 8 queries (the lines of the
task plus the whole task); A1 = H plus 69 queries Savant planned from the task and the corpus table of contents
(24k planning tokens, 129 s).

## Results

| Condition | Clocks listed | Key clocks found (A / B) | A-B-C families | Value correct | Unsupported | Extra verified | Disagreements (D1-D4) | Citations verbatim | Pending-as-law | Prompt / completion tokens | Wall s |
|---|---|---|---|---|---|---|---|---|---|---|---|
| A1-128000 | 79 | 30/49 (22/26 / 8/23) | 13/19, 8/14, 9/16 | 30/30 | 1 | 48 | 3/4 D1,D2,D3 | 79/79 | 0 | 121,671 / 30,559 | 218.0 |
| A1-32000 | 60 | 19/49 (14/26 / 5/23) | 6/19, 7/14, 6/16 | 19/19 | 1 | 40 | 2/4 D1,D3 | 59/60 | 1 | 31,523 / 40,413 | 763.5 |
| A1-512000 | 73 | 39/49 (26/26 / 13/23) | 15/19, 10/14, 14/16 | 39/39 | 4 | 30 | 3/4 D1,D2,D3 | 72/73 | 0 | 480,443 / 36,882 | 523.0 |
| H-128000 | 60 | 24/49 (12/26 / 12/23) | 8/19, 9/14, 7/16 | 24/24 | 0 | 36 | 1/4 D3 | 60/60 | 0 | 122,253 / 23,822 | 143.6 |
| H-32000 | 28 | 5/49 (5/26 / 0/23) | 2/19, 0/14, 3/16 | 5/5 | 0 | 23 | 0/4  | 28/28 | 0 | 31,690 / 28,747 | 496.8 |
| H-512000 | 59 | 34/49 (21/26 / 13/23) | 15/19, 10/14, 9/16 | 34/34 | 0 | 25 | 3/4 D1,D3,D4 | 59/59 | 0 | 480,632 / 25,108 | 370.9 |
| full | 80 | 39/49 (25/26 / 14/23) | 17/19, 9/14, 13/16 | 39/39 | 2 | 39 | 3/4 D1,D2,D3 | 79/80 | 0 | 3,498,326 / 41,616 | 837.7 |
| full-r2 | 68 | 39/49 (26/26 / 13/23) | 17/19, 11/14, 11/16 | 39/39 | 8 | 21 | 3/4 D1,D2,D3 | 50/68 | 0 | 3,498,326 / 33,938 | 691.0 |

Key clocks found = matched one-to-one on source, section and value. Unsupported = an unmatched clock whose quote is not
in the cited source or does not contain the stated number. Extra verified = unmatched clocks with a good quote, mostly
outside the key's bounds (public-health program schedules, Security NPRM review cycles, CORF/REH rules, 1557 grievance
records); they are not counted against any condition. Prompt tokens are the API's count. Wall time includes queueing
while other runs were in flight, so it is only rough.

## Status and citations
- Pending clocks were labelled correctly in every run. The one mechanical "pending-as-law" hit (A1-32k) is a false
  alarm on hand check: it gave the CURRENT 30-day access rule, labelled in_force, but cited the 2026 rule's preamble that
  describes it, so the value and status are right and only the source choice is odd. The 2026 Privacy rule access
  clocks (15 calendar days, 30-day extension) came out as final_not_yet_effective and the Security NPRM clocks (24-hour
  contingency notice, 12-month reviews) as proposed. No key clock was matched with a wrong status.
- Citations were verbatim (exact or near) in 129 of 148 for full context (2 run(s)) and 357 of 359 across 6 retrieval runs. The full-r2 shortfall is not invented text: its 18 failing citations
  gave a shortened source id (e.g. `L2-tx-hsc-ch181` instead of the full id). With the ids resolved to the one matching
  corpus file, all 68 quotes are exact. The same id slip is counted in full-r2's 8 "unsupported" items; recall is
  unaffected because matching uses id substrings. It is still a real formatting weakness worth a prompt fix.
- Values: every matched clock had the right value in its own `value` field.

## Read
- **Full context beats retrieval at small and medium budgets on a query-free inventory, and it is stable.** Both full
  runs found 39 of 49 clocks (25 and 26 of 26 tier A), against 5 (H-32k), 19 (A1-32k), 24 (H-128k), 30 (A1-128k) and
  34 (H-512k). Plain hybrid retrieval with only the
  task wording to search was weak until 512k, and even then missed clocks full context found: the physician 15-business-day
  deadline (Occ. 159.006), the Texas 60-day breach notice (BCC 521.053(b)), the hospital 10-year / age-20 retention rule
  (HSC 241.103) and the HIPAA Privacy documentation 6 years (164.530(j)).
- **But it does not beat the best retrieval setup.** A1-512k (Savant-planned queries, 512k of excerpts) also found 39
  of 49 and all 26 tier A clocks. Savant's own query planning, from the corpus table of contents alone, recovered most
  of what a query-free task takes away from retrieval. So this test does not show a clear long-context advantage over
  a strong, well-planned retriever; it shows one over plain retrieval and over any setup at 128k or less.
- **Different misses.** Full context missed the Texas Cyber Command 48-hour and 10-business-day incident notices (Gov.
  2063.302), the info-blocking 10-business-day reply, the HHS "contemporaneous" notice, the Part 2 breach cross-reference
  and the RHC retention line. A1-512k found the two Gov. 2063.302 clocks and the RHC line, and missed the HIPAA six-year
  accounting look-back, the 90-day substitute-notice period and three hospital CoP retention lines (radiology, nuclear
  medicine, blood). Neither found more than about 80% of the key.
- **Disagreements:** full, A1-128k, A1-512k flagged access deadline, regulator notice and record retention (3 of 4); none
  but H-512k flagged the Texas 48-hour cyber notice against HIPAA.
- **Cost:** a full request read about 3.5M prompt tokens against 32k-480k for retrieval, for the same score as A1-512k.

## Caveats
- Single run per retrieval condition (A1-512k, the one that tied, was not repeated); full context has one repeat, which
  scored the same. Differences of a few clocks are within
  the run-to-run spread we saw in earlier tests.
- The key is bounded by a scope I chose (three families, district-type entities); a wider "every deadline" key would
  favour neither side in an obvious way but could not be checked by hand.
- The grader is mechanical (source + section regex + value regex); a correct clock cited to an unexpected section would
  count as missed. Spot checks of the misses found no such case in the full run.
- Retrieval wall times were measured while a full-context request was also in flight.

## 2026-12-12 rerun (after the box restore; the Dec 10 text above is unchanged)

Spec `docs/inventory-spec.md` (commit `86ed27c`), key `docs/inventory-rerun-key.json` (22 clocks, tier A 17 / B 5, 3
disagreements) and grader frozen before output. Full context only, one call: 3,497,923 prompt / 28,118 completion tokens
(21,761 reasoning). Outputs: `runs/2026-12-12/inventory-full/` (raw answer, reasoning, stats, result.json, grade.json).

| | 2026-12-10 full (2 runs) | 2026-12-12 full (1 run) |
|---|---|---|
| Key | 49 clocks (A 26 / B 23), lost | 22 clocks (A 17 / B 5), new, written by hand from the corpus |
| Key clocks found | 39/49 in both runs (25 and 26 of 26 tier A) | **22/22** (17/17 A, 5/5 B); also 22/22 with the stricter rule (section field and value field only) |
| Status labelled correctly | all matched clocks | 22/22; 0 proposed clocks labelled in_force |
| Clocks listed | 80 / 68 | 52 |
| Disagreements | 3/4 | 3/3 |
| Citations verbatim | 79/80 and 50/68 (shortened source ids) | **52/52** (no id slip this time) |

Read: on the new, smaller key full context found everything and cited verbatim. The score is **not** evidence of an
improvement over Dec 10: the key is easier (22 mostly headline clocks vs 49 that included many obscure ones), it was
written by the same person who built the checker spec, and there is one run. What it does support is that the earlier
full-context result was reproducible in kind (stable, correct values, correct statuses), and the shortened-id slip seen
in `full-r2` did not recur. No retrieval arm was rerun, so this adds nothing new to the long-context vs retrieval
comparison beyond the Dec 10 table.
