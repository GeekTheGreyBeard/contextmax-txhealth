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

Model outputs are never edited by hand. `src/render.py` only reformats them and adds the quote-check marks.

## 2. Engineering help

| Task | Input tok | Output tok | Result | Used |
|---|---|---|---|---|
| review-retrieval: review my v1 BM25 baseline for unfairness | 4,373 | 17,945 | Found 6 real problems: file headers dropped, "part" treated as a stopword, numbers dropped (so "Part 2" was lost), no stemming, oversized chunks, budget never measured. Sent corrected functions. | **Adopted almost as-is** in `src/retrieval.py` v2 (I added a small `_stem`); all baselines re-run |
| review-verify: review the quote checker | 1,361 | 13,342 | Stricter normalisation, word-boundary matching, minimum quote length, 5-gram "near" test, safer section check. | **Used with edits.** I rejected the "ordered coverage" idea, because a subsequence test over a whole file means nothing. All runs re-verified. |
| review-video: review `demo/make_video.py` | 4,334 | 11,830 | Font caching, data-driven numbers instead of hard-coded ones, layout clamps, ffmpeg error check, better scene order. | **Most patches applied, with edits** |
| readme-and-post: draft the README baseline section and the X post | 2,925 | 8,917 | Section + table, and 280-char and long posts | **Edited**: reworded for accuracy ("found more of the problems", not "citations") and rewrote the post in my voice. Savant's short post was too long once X counts the link as 23 characters. |

## 3. Who did the rest

I wrote the corpus pipeline, the prompt, the two fictional documents, both answer keys, all the grading, and
`docs/baseline-comparison.md`. The second answer key was written and committed before any model output was read
(commits 73e8ab1/f759f66).

Totals: the engineering-help calls used about 13.0k input and 52.0k output tokens. The analysis calls used about 6.8M input
(three full-context requests, counting the failed run1, plus six baselines) and about 400k output, not counting run1.

## 4. Strong retrieval baseline (Greydesk GPU retrieval, Savant answers and planning)

| Task | Input tok | Output tok | Result | Used |
|---|---|---|---|---|
| review-strong-baseline: review the design and code of the embedding/hybrid/rerank/agentic baseline for unfairness | 5,643 | 21,191 | 10 ranked issues: long-query truncation in the embedder and reranker, overlap that never fired, no source-diversity cap, alphabetical source order, BM25 scoring the citation prefix, cache keyed by file name, fragile planner JSON, paragraph queries outvoting agentic ones | **Used with edits.** Fixed the truncation, overlap, cap, ordering, BM25 text, cache hash, planner parsing and added a priori query weights. Rejected nothing material; did not add a dense-only arm. |
| plan queries round 1, doc 2 | 6,683 | 11,035 | 72 law-style queries with source targets | as-is (A1 query set) |
| plan queries round 2, doc 2 | 39,844 | 13,239 | 36 follow-up queries | as-is (A2 query set) |
| plan queries rounds 1 and 2, doc 1 | (usage files lost in box replacement) | | 61 + 40 queries | as-is |
| answer runs: doc1 H/A1/A2 and doc2 H/A1/A2 at 32k/128k/512k | see table in `docs/baseline-comparison.md` | | graded by me | as-is |

The retrieval itself (BGE-M3, BM25, bge-reranker-v2-m3) ran on Greydesk and made no Savant calls. Grading was mine.
