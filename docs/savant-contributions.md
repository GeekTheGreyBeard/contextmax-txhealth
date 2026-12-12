# What Savant did on this project

All calls go to `subq-savant-1.4` through Chat Completions with `reasoning_effort: high`. Token counts are as the API
reported them; output includes reasoning tokens. Small tasks go through `tools/ask_savant.py`, and their prompts and
answers are kept locally in `out-local/savant-tasks/NAME/`. Every piece of code Savant wrote was read, tested, and
re-run by me before it was committed.

## 1. Analysis (the product itself)

| Run | What | Input tok | Output tok | Time | Used |
|---|---|---|---|---|---|
| smoke | auth/endpoint check | 101 | 42 | – | as-is |
| schema test | mini JSON-schema check | 3,440 | 2,911 | – | informed the prompt-v2 switch |
| run1 | doc 1, full context, strict `response_format` | ~2.09M | (whitespace) | – | **failed**: produced whitespace instead of JSON; led to prompt v2 + repair |
| run2 | doc 1, full context | 2,090,805 | 46,430 | 813 s | as-is → `samples/demo-output/ai-scribe-plan/full-context.*` |
| doc2-full | doc 2, full context | 2,090,797 | 50,417 | 1,011 s | as-is → `samples/demo-output/records-access-policy/full-context.*` |
| baselines v1 | doc 1 32k / 128k, doc 2 128k | 31,564 / 122,930 / 122,479 | 40,170 / 55,944 / 45,559 | 319 / 1,016 / 903 s | graded (local only) |
| baselines v2 | doc 1 32k / 128k, doc 2 128k | 31,815 / 122,411 / 122,335 | 63,259 / 54,747 / 40,064 | 627 / 484 / 402 s | graded; shipped in `samples/demo-output/` |
| multipolicy-plan ×10 | query planning for 10 policy documents (A1 arm; reads the policy + corpus table of contents, writes 44-68 searches each) | 70,004 total | 145,842 total | 44-403 s each | 555 queries; used as-is by the retrieval step |
| multipolicy runs | 73 graded analysis runs on 10 policies: 10 full context, 30 hybrid-retrieval, 30 hybrid + Savant queries, 3 repeat full runs | 39.65M total | 3.51M total | ~13.7 h summed (up to 5 in parallel) | graded against frozen keys → `docs/multipolicy-evaluation.md` |
| manual-plan ×3 | query planning for the three district manuals on the 3.5M corpus (A1 arm) | 39,405 total | 56,986 total | 120-442 s each | 197 planned queries (40 aimed at the new sources); used as-is |
| manual-plan round 2 ×3 | follow-up queries after reading the first retrieval results (A2 arm, 128k only) | 129,343 total | 33,620 total | 36-239 s each | 118 follow-up queries; used as-is |
| large-corpus runs | 32 graded analysis runs on 3 manuals: full context on the 3.5M corpus (+ repeats), a 2.09M-corpus control, H/A1 at 32k/128k/512k, A2 at 128k, A1 512k repeats | 30.80M | 1.82M | ~8.1 h summed (up to 5 in parallel) | graded against frozen keys → `docs/large-corpus-evaluation.md` |
| chapter-plan ×10 | query planning for the 10 manual chapters on the 3.5M corpus (A1 arm) | 95,374 total | 142,210 total | 46-445 s each | 591 queries; used as-is |
| chapter runs | 76 graded analysis runs, one chapter per request: 10 full context on the 3.5M corpus, 30 H, 30 A1, 3 full and 3 A1 512k repeats | 59.55M | 3.64M | ~17.2 h summed | graded against the frozen ten-policy key → `docs/chapter-evaluation.md` |

Model outputs are never edited by hand. (A full run whose JSON was malformed was rerun, not repaired.) `src/render.py` only reformats them and adds the quote-check marks.

## 2. Engineering help

| Task | Input tok | Output tok | Result | Used |
|---|---|---|---|---|
| review-retrieval: review my v1 BM25 baseline for unfairness | 4,373 | 17,945 | Found 6 real problems: file headers dropped, "part" treated as a stopword, numbers dropped (so "Part 2" was lost), no stemming, oversized chunks, budget never measured. Sent corrected functions. | **Adopted almost as-is** in `src/retrieval.py` v2 (I added a small `_stem`); all baselines re-run |
| review-verify: review the quote checker | 1,361 | 13,342 | Stricter normalisation, word-boundary matching, minimum quote length, 5-gram "near" test, safer section check. | **Used with edits.** I rejected the "ordered coverage" idea, because a subsequence test over a whole file means nothing. All runs re-verified. |
| review-video: review `demo/make_video.py` | 4,334 | 11,830 | Font caching, data-driven numbers instead of hard-coded ones, layout clamps, ffmpeg error check, better scene order. | **Most patches applied, with edits** |
| readme-and-post: draft the README baseline section and the X post | 2,925 | 8,917 | Section + table, and 280-char and long posts | **Edited**: reworded for accuracy ("found more of the problems", not "citations") and rewrote the post in my voice. Savant's short post was too long once X counts the link as 23 characters. |

## 2b. Multi-policy evaluation (`docs/multipolicy-evaluation.md`)

Savant wrote the search queries for the A1 retrieval arm of the ten-policy test and answered all 73 analysis runs. It did not
write the answer keys or the grader. The keys are mine, written from the corpus text and frozen before
any output was opened. Savant's query planning helped most at small budgets (+7 points of 69 at 32k, +9 at 128k, +4 at
512k over the same retriever without it).

## 2c. Large corpus and district manuals (`docs/large-corpus-evaluation.md`)

Savant planned the A1 and A2 search queries for the three manuals and answered every analysis run. It did not choose the
new corpus sources, build the manuals, write the supplement key or the attribution rule, or grade anything. The key
supplement and the attribution rule were frozen and hashed before the first manual run. Its planned queries helped at
32k and 512k (+5.5 and +4.5 points of 69 attributed over paragraph queries) and roughly tied at 128k; the round-2
follow-up queries did not help.

## 2d. One chapter per request and the strengths/weaknesses review (`docs/chapter-evaluation.md`, `docs/model-strengths-weaknesses.md`)

Savant planned the A1 queries for each chapter and answered every analysis run. It did not split the manuals, choose the
budgets, grade anything, or write either document. Its planned queries beat paragraph queries at every budget (+4.5, +8
and +10 points of 69 at 512k, 128k and 32k). The strengths and weaknesses document is built from our measured runs and
from public sources; vendor numbers in it are marked as claims.

## 2e. Policy-checker generation (`docs/checker-evaluation.md`)

Savant wrote every checker program from the corpus (full context or retrieved excerpts) and a scope that names only the
ten policy types, and it wrote every self-repair. It saw no policy text and nothing from the answer key. I wrote the spec,
the scope, the sandbox runner, the repair tool and the grading, all frozen before any checker was read, and I did not
edit any generated code. Code was extracted mechanically. Full context wrote the best checker (53.5 of 69 after one repair; its repeat scored 55),
but most checkers did not run as generated (6 of 10 requests, counting repeats).

## 3. Who did the rest

I wrote the corpus pipeline, the prompt, the two fictional documents, both answer keys, all the grading, and
`docs/baseline-comparison.md`. The second answer key was written and committed before any model output was read
(commits 73e8ab1/f759f66).

Totals: the engineering-help calls used about 13.0k input and 52.0k output tokens. The analysis calls used about 6.8M input
(three full-context requests, counting the failed run1, plus six baselines) and about 400k output, not counting run1.

The ten-policy evaluation (section 2b) adds about 39.7M input and 3.5M output tokens for the 73 graded runs, plus 70k input and 146k
output for query planning. Discarded failed attempts are not counted.

The large-corpus evaluation (section 2c) adds 30.80M input and 1.82M output tokens for 32 graded runs, plus 168.7k input and
90.6k output for the six planning calls. 14 attempts that stalled and were rerun are not counted.

The chapter evaluation (section 2d) adds 59.55M input and 3.64M output tokens for 76 graded runs, plus 95.4k input and
142.2k output for the ten planning calls. One attempt with malformed JSON that was rerun is not counted.

The checker test (section 2e) adds 9.16M input and 810k output tokens for 10 completed generation requests (7 conditions and 3 repeats) plus 178k input and 243k output for 6 self-repair rounds. Stalled or cut-off attempts and the ten A1 planning calls are not counted.
