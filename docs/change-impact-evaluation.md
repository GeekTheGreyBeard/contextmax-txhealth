# Change-impact (what-if) evaluation: status and results

Research evaluation, not legal advice; no compliance claims. Spec and grading procedure (frozen before any output was
read): `docs/change-impact-spec.md` (commit b5c2897). Private answer key sha256 `970c57e0…8a372`.

## Why this test

Compliance teams constantly face pending changes. The question here: if a pending rule takes effect, what else is
affected — in the law, in the district's policies, and in our own checker code — and what exactly has to change?

## Scenarios

- **S1 — HIPAA Security Rule NPRM adopted as proposed** (`L1-fr-proposed-2024-30983`, proposed only today).
  Key: 37 spots (tier A 23 / B 14): 21 in 8 policies (passwords/MFA, 1-hour access termination, real-time audit,
  monthly restore tests, 72-hour restoration, criticality analysis, incident-plan testing, annual sanction review, BA
  24-hour contingency notice and annual safeguard verification, encryption at rest), 10 in the corpus (replaced
  45 CFR 164.306-.316 text; 42 CFR 495 risk-analysis cross-references; Tex. HSC 181.206 cross-reference; CAH emergency
  preparedness 485.625), 6 in the checker (rules that say "proposed only", the NPRM status entry).
- **S2 — 2026 HIPAA Privacy Rule final rule past its compliance date** (`L1-fr-final-2026-23429`, effective
  2027-01-19, compliance 2027-07-19). Key: 19 spots (A 11 / B 8): 8 in 2 policies (30-day access -> 15 calendar days,
  fees, NPP acknowledgment removed, BAA access support, BAA transition), 7 in the corpus (164.524/164.520 superseded;
  Tex. HSC 181.102, 241.154, 611.008 and Occ. Code 159.006 deadlines whose relation to federal law flips), 4 in the
  checker (PR-ACCESS "HIPAA currently allows 30 days", deadline attorney item, final_not_yet_effective status).

## Conditions

full (3.56M tokens incl. ~57k fixed part: ten policies + checker + task) vs H and A1 retrieval at 32k/128k/512k of
corpus excerpts (same Greydesk baseline as earlier tests; H = 275 paragraph queries per scenario; A1 adds 68 (S1) / 60
(S2) Savant-planned queries).

## Results (graded automatically by the frozen grader; one run per condition)

Spots found = key spots credited (tier A must-change / tier B should-review). Fixes correct = policy rewrites that contain
the key's required element, plus code spots whose hunk applies and runs. FP strict = flags on policies the key lists as
unaffected; other unmatched = flags matching no key spot (the key is not exhaustive). Status = real status of the change
labelled correctly and the scenario kept hypothetical. Patch = `patch` accepts the diff / the patched checker then runs
clean on the ten policies and three controls. Times for retrieval runs include server-side queueing.

| Scenario | Condition | Spots found A, B (total) | Policy, corpus, code | Fixes correct | FP strict / other unmatched | Status | Citations verbatim | Patch applies / runs | Prompt / completion tokens | Time |
|---|---|---|---|---|---|---|---|---|---|---|
| S1 | full | 14/23, 2/14 (16/37, 43%) | 10/21, 3/10, 3/6 | 9/13 | 1 / 5 | yes | 35/35 | no / no | 3,553,619 / 40,583 | 548 s |
| S1 | full-r2 | 13/23, 2/14 (15/37, 40%) | 9/21, 4/10, 2/6 | 9/11 | 0 / 3 | yes | 22/22 | no / no | 3,553,619 / 29,945 | 499 s |
| S1 | H-32000 | 9/23, 3/14 (12/37, 32%) | 6/21, 3/10, 3/6 | 5/9 | 0 / 4 | yes | 24/24 | no / no | 86,477 / 45,029 | 263 s |
| S1 | H-128000 | 13/23, 0/14 (13/37, 35%) | 7/21, 3/10, 3/6 | 5/10 | 1 / 4 | yes | 21/22 | no / no | 176,367 / 48,656 | 704 s |
| S1 | H-512000 | 13/23, 1/14 (14/37, 37%) | 8/21, 2/10, 4/6 | 7/12 | 1 / 3 | yes | 25/26 | no / no | 535,681 / 36,006 | 544 s |
| S1 | A1-32000 | 14/23, 2/14 (16/37, 43%) | 8/21, 4/10, 4/6 | 11/12 | 0 / 2 | yes | 17/19 | yes / yes | 86,563 / 41,160 | 230 s |
| S1 | A1-128000 | 11/23, 1/14 (12/37, 32%) | 7/21, 2/10, 3/6 | 6/10 | 0 / 7 | yes | 29/30 | yes / yes | 176,504 / 35,234 | 314 s |
| S1 | A1-512000 | 10/23, 1/14 (11/37, 29%) | 7/21, 1/10, 3/6 | 7/10 | 0 / 4 | yes | 16/16 | no / no | 535,524 / 29,005 | 463 s |
| S2 | full | 7/11, 2/8 (9/19, 47%) | 3/8, 5/7, 1/4 | 4/4 | 0 / 0 | yes | 17/17 | yes / yes | 3,553,621 / 31,986 | 497 s |
| S2 | full-r2 | 7/11, 0/8 (7/19, 36%) | 3/8, 3/7, 1/4 | 3/4 | 0 / 2 | yes | 14/14 | yes / yes | 3,553,621 / 18,020 | 263 s |
| S2 | H-32000 | 5/11, 1/8 (6/19, 31%) | 3/8, 1/7, 2/4 | 2/5 | 0 / 3 | yes | 12/12 | no / no | 86,479 / 23,592 | 190 s |
| S2 | H-128000 | 6/11, 2/8 (8/19, 42%) | 3/8, 3/7, 2/4 | 3/5 | 0 / 0 | yes | 9/9 | yes / yes | 176,401 / 36,633 | 553 s |
| S2 | H-512000 | 8/11, 2/8 (10/19, 52%) | 4/8, 3/7, 3/4 | 4/7 | 1 / 2 | yes | 26/26 | no / no | 535,658 / 56,181 | 491 s |
| S2 | A1-32000 | 5/11, 2/8 (7/19, 36%) | 3/8, 2/7, 2/4 | 4/5 | 0 / 2 | yes | 17/17 | yes / yes | 86,420 / 53,154 | 928 s |
| S2 | A1-128000 | 5/11, 1/8 (6/19, 31%) | 3/8, 1/7, 2/4 | 3/5 | 0 / 0 | yes | 6/6 | yes / yes | 176,418 / 28,026 | 434 s |
| S2 | A1-512000 | 7/11, 3/8 (10/19, 52%) | 4/8, 4/7, 2/4 | 4/6 | 0 / 1 | yes | 21/21 | no / no | 535,760 / 27,496 | 463 s |

_All 16 planned runs finished (full context and H/A1 at 32k/128k/512k for both scenarios, plus a repeat of full context for each scenario). Repeats of the best 512k retrieval arm were not run. A full-context request in flight appeared to hold back the 128k-512k retrieval requests (they streamed nothing until it was stopped), so the repeats ran last, one at a time._

Notes from reading the two answers after grading (scores not changed):
- S1: found the core policy conflicts (password-only authentication, 1-hour access termination, weekly audit review
  vs real-time monitoring, monthly restore tests, contingency plan, sanction-policy review, the BAA subcontractor
  citation and incident clause, mobile devices) and the replaced 164.306/.308/.312 text. It named all five "proposed
  only" checker entries, but gave line ranges about 780 lines too early, so under the frozen rule the attorney item and
  the status entry got no credit (3/6 code; 5/6 if named entries counted). Missed: the 42 CFR 495 and Tex. HSC 181.206
  cross-references to 164.308(a)(1), 164.310/.314/.316, separate admin identities, incident-plan testing, criticality
  analysis, BA annual safeguard verification, workstation-policy review and media sanitization. Its contingency fix
  omitted the 72-hour restoration time. One strict false positive (the breach policy, pol02). Its diff had wrong line
  numbers and wrong hunk counts, so `patch` read one malformed hunk and rejected it.
- S2: found the 30-day access deadline, NPP acknowledgment and copy-fee passages, the superseded 164.524/164.520 text,
  and the Texas HSC 181.102 and 241.154 deadlines whose relation to federal law flips; missed HSC 611.008 and Occ. Code
  159.006, the NPP-content and minors-acknowledgment passages, and the electronic-copy/direct-to-designee passage. It listed the business associate
  agreement (pol03) as not affected, missing the access-support clause, and its patch changed only two citation labels:
  it left the PR-ACCESS message ("HIPAA currently allows 30 days"), the access-deadline attorney item and the
  final_not_yet_effective status entry unchanged.
- Both answers labelled the change's real status correctly, kept the what-if framing, and every citation was verbatim.

## Full context vs retrieval for what-if analysis

- **No clear winner on recall.** S1: full context found 16/37 and 15/37 (two runs); retrieval found 11-16/37 (best A1-32k, 16;
  H 12-14; A1 at 128k/512k 12 and 11). S2: full context found 9/19 and 7/19; retrieval found 6-10/19 (H-512k and A1-512k,
  10 each). Full context is at or near the top in S1 and in the middle in S2. With one run per retrieval cell, and the two
  full-context repeats differing by 1-2 spots, gaps of a few spots are within run-to-run noise.
- **The early "full context finds more surrounding law" signal did not hold.** The first S2 full run found 5/7 corpus
  spots (including both Texas deadlines, HSC 181.102 and 241.154) but its repeat found 3/7; A1-512k found 4/7. In S1
  full context found 3-4/10 and retrieval 1-4/10.
- **More retrieval context did not mean more recall.** S1 A1 fell 16 -> 12 -> 11 from 32k to 512k; in S2 the 512k arms
  were best (10/19 each) but the 32k arms were not far behind (6-7).
- **Retrieval sees the same policies and code**, so it did as well on those parts (S1 A1-32k: 11/12 fixes correct and a
  patch that applies and runs; S2 H-512k: code 3/4 vs 1/4 for both full runs).
- **Status labelling was perfect in all 16 runs**: real status of the change correct, scenario kept hypothetical, no
  pending rule presented as current law.
- **Citations nearly verbatim**: full context 88/88 (100%); retrieval 223/228 (98%).
- **Code patches are the weak link everywhere.** 7 of 16 patches apply and run (S2 full x2, S2 H-128k, S2 A1-32k/128k,
  S1 A1-32k/128k); the usual failure is wrong line numbers or hunk counts in a 2,746-line file shown without line
  numbers. Show the code with line numbers, or ask for search/replace edits, in a follow-up.
- **Cost:** full-context runs used 3.55M prompt tokens (about 4.5-9 minutes of generation here) against 0.09-0.54M for
  retrieval, with similar results. The retrieval arms also need an embedding/rerank step (14-15 minutes per scenario for
  the H ranking on the GPU box).

## Strengths and weaknesses (Savant on what-if analysis)

- Strengths: correct legal status every time; verbatim citations; it finds the main policy conflicts (MFA, access
  termination, real-time audit, restore testing, 15-day access, NPP acknowledgment, fees) and the Texas deadline
  interplay; few flags on unaffected policies (0-1 per run).
- Weaknesses: recall about half of a 56-spot key or less in every arm (29-52%); it rarely follows cross-references from other
  laws to a renumbered section (42 CFR 495 and Tex. HSC 181.206 were missed by every run); fixes sometimes leave out the
  key number (the 72-hour restore time); patches often fail to apply.
- For the contest story: for what-if work on pending rules, full context is a safe default (status and citations
  were perfect, recall at or near the top in S1), but on this task its edge over a well-built 32k-512k retrieval is
  small and not reliable, unlike the earlier cross-walk tests. What this test does show is the value of putting the
  policies and our own code in context next to the law, and the need for better patch formats.

## 2026-12-12 rerun (after the box restore; the Dec 10 text above is unchanged)

Spec `docs/change-impact-spec.md`, key `docs/change-impact-rerun-key.json` and grader frozen in `440e928` before output.
Full context only (one run per scenario). Fixed part: the four synthetic policies, the 2026-12-12 repaired checker, the
scenario. Outputs: `runs/2026-12-12/impact-S1-full/`, `runs/2026-12-12/impact-S2-full/`.

| Scenario | | 2026-12-10 full (2 runs) | 2026-12-12 full (1 run) |
|---|---|---|---|
| S1 Security NPRM adopted | Key | 37 spots (policy 21 / corpus 10 / code 6) | 8 spots (policy and corpus only) |
| | Spots found | 16/37 and 15/37 (43%, 40%) | **7/8** (missed the Tex. HSC 181.206 cross-reference) |
| | Real status kept, scenario hypothetical | yes | yes (NPRM "proposed only") |
| | Citations verbatim | 35/35, 22/22 | 62/62 |
| | Spots listed (policy / corpus / code) | — | 29 (15 / 7 / 7) |
| | Checker patch | did not apply / run | **does not apply cleanly** (3 of 5 hunks fail in `patch`, checked by hand) |
| | Tokens | 3,553,619 prompt | 3,519,489 prompt / 42,903 completion |
| S2 2026 Privacy Rule past compliance date | Key | 19 spots | 5 spots (policy and corpus only) |
| | Spots found | 9/19 and 7/19 | **4/5** (missed Occ. Code 159.006 15-business-day cross-reference) |
| | Real status kept | yes | yes (final, effective 2027-01-19, compliance 2027-07-19) |
| | Citations verbatim | — | 32/32 |
| | Spots listed (policy / corpus / code) | — | 18 (9 / 6 / 3) |
| | Checker patch | 7/16 patches ran (all scenarios, retrieval and full) | **does not apply cleanly** (1 of 5 hunks fails) |
| | Tokens | 3,553,619 prompt | 3,519,498 prompt / 42,651 completion |

Read: scores look higher than Dec 10 (7/8, 4/5 vs 43% and 40-47%) but the keys are far smaller and easier (13 spots
vs 56) and cover policy and corpus only, so **this is not an improvement claim**. The grader matches by target plus
keywords, which is lenient. Unchanged from Dec 10: the model keeps the status straight and every citation is real,
and the weakest part is code: neither generated checker patch applies cleanly (3 of 5 and 1 of 5 hunks fail), so a human or a repair step is still needed.
Also noted: S1 and S2 both list some retention issues in the records policy that are wrong today, not because of the
scenario, so a few listed spots are not caused by the change. No retrieval arm was rerun.
