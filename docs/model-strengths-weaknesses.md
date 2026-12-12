# Savant and SSA on this project: strengths and weaknesses

This is an honest account of what `subq-savant-1.4` did well and badly across everything we ran: two hand-graded
documents (`docs/baseline-comparison.md`), ten single policies on a 2.09M-token corpus (`docs/multipolicy-evaluation.md`),
three combined manuals on a 3.5M-token corpus (`docs/large-corpus-evaluation.md`) and the same manuals split into ten
chapters (`docs/chapter-evaluation.md`). Every number below is either measured in our runs (about 196 graded runs) or
taken from a cited public source. Vendor statements are marked as claims. Nothing here is legal advice or a compliance claim.

All runs: Chat Completions, streaming, `reasoning_effort: high`, prompt v2, the same JSON output format, the same quote
checker. Temperature is fixed at 1 by the API, so runs are not deterministic.

## Summary

| | Strength | Weakness |
|---|---|---|
| Accuracy | Reading the whole corpus beats realistic retrieval budgets (32k, 128k) in every test, by 6 to 29 points of 69 on the chapters and with no chapter lost at 32k. | With a strong retriever and a 512k budget, retrieval ties full context (chapters: 59.5 vs 58.5 of 69). Full context also lost about 6 points of 69 when the corpus grew from 2.09M to 3.5M tokens. |
| Output depth | About 22-28 findings per request, consistently. | The count does not grow with the document, so a four-chapter manual gets about 6 findings per chapter. |
| Citations | 97-100% of quotes verbatim as emitted; 98.8-100% after fixing shortened source ids. | Shortened or wrong-layer source ids in every arm; full context has the most quotes not found (about 1%). |
| Legal status | No run in any test presented a proposed or vacated rule as current law. | On the 3.5M corpus full context labelled the proposed Security Rule changes less often (3.5/7 status items vs 6/7 on 2.09M). |
| Latency | Answers a 3.5M-token request in one pass, about 12-27 minutes end to end. | No streamed token for many minutes in most runs, even at 120k input. Our "first token" times are far above the vendor's TTFT figures (different measurement; see below). |
| Reliability | 0 stalls and 0 server-closed streams in the 76 chapter runs. | Earlier: 5 server-closed streams in 80 attempts, and 14 stalled attempts that coincided with pauses of our client machine. |
| Limits | Rate-limit refusals are clean (429 before running, not charged). | 5M concurrent input tokens means one 3.5M request at a time per organization. |
| Output format | No output truncated; no output ever needed hand repair. | 2 malformed JSON answers (a doubled key; a missing value) and 1 answer with reasoning but no content. Strict `response_format` padded with whitespace instead of JSON. |

## 1. Accuracy: full context vs. retrieval as corpus and document size change

Same 69-item frozen key and the same scripted grader in every row (strict mode; for the manuals, the lenient score is
the like-for-like one). Points of 69, run 1.

| Setup | Full context | A1 512k | H 512k | A1 128k | H 128k | A1 32k | H 32k |
|---|---|---|---|---|---|---|---|
| Ten policies, 2.09M corpus, one policy per request | **64.5 (93%)** | 63 (91%) | 59 (86%) | 55.5 (80%) | 46.5 (67%) | 44 (64%) | 37 (54%) |
| Three manuals, 3.5M corpus, lenient | 49.5 (72%) | 53.5 (78%) | **54 (78%)** | 45.5 (66%) | 44.5 (64%) | 30.5 (44%) | 26.5 (38%) |
| Three manuals, 3.5M corpus, attributed | **38.5 (56%)** | 35 (51%) | 30.5 (44%) | 31 (45%) | 29.5 (43%) | 25.5 (37%) | 20 (29%) |
| Ten chapters, 3.5M corpus, one chapter per request | 58.5 (85%) | **59.5 (86%)** | 55 (80%) | 52.5 (76%) | 44.5 (64%) | 39.5 (57%) | 29.5 (43%) |

H = BGE-M3 + BM25 hybrid with a cross-encoder reranker; A1 = H plus search queries written by Savant.

**Strengths**
- **Full context wins whenever retrieval has to choose.** At 32k and 128k it led in all four setups. On the chapters it
  beat H 128k, H 32k and A1 32k on all 10 chapters. The misses that retrieval adds are mostly Texas rules the document
  never names (U.S.-only EHR storage, the 48-hour cyber-incident report, the cybersecurity-training statute), which a
  paragraph-level search does not pull in (`docs/multipolicy-evaluation.md`, `docs/baseline-comparison.md`).
- **On the first two hand-graded documents** full context caught 10/10 and 8/8 core items, against 7/10 and 4/8 for the
  best BM25 setup.
- **Savant is also a good query planner.** Its planned queries (A1) beat paragraph queries (H) at every budget on the
  chapters (+4.5, +8, +10 points of 69 at 512k, 128k, 32k) and in the ten-policy test (+4, +9, +7).

**Weaknesses**
- **At a generous budget a strong retriever ties it.** On the chapters A1 512k scored 59.5 and full context 58.5; with
  repeats they are within noise (`docs/chapter-evaluation.md`). Earlier, with 2.09M tokens, full context and A1 512k were
  already within 1.5 points. So the claim "full context is better" holds against realistic RAG budgets, not against a
  retriever given about a seventh of the corpus.
- **Accuracy fell as the corpus grew.** Same policies, same grader: 93% at 2.09M → 85% at 3.5M (−6 points of 69).
  A base-corpus control on two manuals gave a similar loss (about 5 of 42). Retrieval at 512k and 128k lost only 2-4 points
  over the same change. This is consistent with a model whose effective recall drops somewhat as the context nears its
  window, but we have one run per chapter and cannot separate that from run-to-run noise item by item.
- **Run-to-run noise is about a point per policy.** Repeats moved single policies or chapters by up to 2 points of 6-8
  (ten-policy: 4 of 23 items changed; chapters: 8 of 46 repeated item grades changed, up to 2 points per chapter). Many differences between arms are this size.

## 2. The findings-per-request limit

The model writes a roughly constant number of findings per request, whatever the document's size:

| Setup | Requests | Findings per request: median (min-max) | Document size |
|---|---|---|---|
| Ten policies (one per request) | 73 | 23 (16-30) | 0.4-4.2k tokens |
| Manuals (2-4 chapters per request) | 32 | 27.5 (21-30) | 2.7-7.7k tokens |
| Chapters (one per request) | 76 | 22 (14-29) | 0.5-4.3k tokens |

Output was never cut off: the largest completion was 91,246 tokens against a 120,000-token cap, and every run ended with
`finish_reason: stop`. So this is the model's choice. Its effect is large: full context on the same items scored 56%
(attributed) and 72% (lenient) as manuals, and 85% as chapters. **Practical rule: send one chapter or policy per request.**
At 3.5M tokens per request that multiplies the input cost by the number of chapters (10 chapter requests = 35M input
tokens), unless prompt caching works (see section 6).

## 3. Citation accuracy

Every quote is checked against the full cited corpus file, in every arm.

| Test | Citations | Verbatim as emitted | Verbatim after repairing the source id |
|---|---|---|---|
| Ten policies, full context | 988 | 98.8% | 98.8% |
| Ten policies, all retrieval arms | 4,885 | 97.9% | 99.8% |
| Manuals, all 32 runs | 2,828 | 97.7% | 99.9% |
| Chapters, full context | 808 | 96.5% | 98.8% |
| Chapters, all retrieval arms | 4,957 | 97.9% | 99.8% |

- **Strength: almost every quote is real.** Over 98.8% of quotes in every arm match the cited corpus file once the source
  id is repaired. In the outputs we read by hand we did not see a fabricated statute or section; the quotes the checker
  could not find (about 1% in full context) are counted as errors, not excused.
- **Weakness: source ids.** The model shortens ids (`L2-tx-hsc-ch181` for the full file name) or uses the wrong layer
  tag. Almost all resolve to one file; five ids in one run (`L3-tx-tslac`) matched two files and could not be resolved.
- **Weakness: full context has the most quotes that are not in the corpus,** about 1% (12 of 988 on 2.09M; 10 of 808 on
  3.5M), against 0-1% in the retrieval arms. Retrieval can only quote what it was given, which may be why.

## 4. Vacated and proposed rules

- **Strength:** across all tests no run presented a proposed rule (the 2025 HIPAA Security Rule proposal) or the vacated
  2024 reproductive-health privacy rule as current law. Every automatic flag (three in total) was checked by hand and was a
  false positive. Retrieval runs that were handed the vacated rule labelled it vacated under *Purl v. HHS*; full-context
  runs did not mention it. No run gave a superseded ADA Title II web compliance date as current.
- **Strength (earlier test):** with both versions present in full, full context kept the 2026 HIPAA final rule
  (effective 2027) apart from current text. The BM25 baselines quoted it as current eCFR text in 3 and 6 citations
  (`docs/baseline-comparison.md`).
- **Weakness:** labelling *as proposed* is less reliable on the larger corpus. On the seven status items (credit only if
  the model itself says a rule is proposed or not yet effective), full context scored 6/7 on 2.09M and 3.5/7 on 3.5M,
  while A1 512k scored 6/7 on both. It did not call the proposals law; it more often did not raise them.
- **Weakness:** the full-context runs did not use the surviving Part 2 notice provision of the otherwise vacated rule
  (supplement item L-2 missed in both man1 full runs).

## 5. Latency and time to first token

Measured on our client, streaming, with several requests in flight on one account (up to about nine at the busiest),
so times include any server-side queueing. "First streamed token" is the first reasoning or answer token.

| Input size | runs | first streamed token: median s (min-max) | runs whose reasoning streamed from the start (<60 s) | whole request: median s (min-max) | output tok/s while streaming, median (runs that streamed from the start) |
|---|---|---|---|---|---|
| ~30k | 51 | 17 (1-525) | 30 | 646 (102-1076) | 57 |
| ~120k | 55 | 555 (206-950) | 0 | 726 (283-1263) | – |
| ~370-480k | 54 | 670 (216-1089) | 0 | 854 (322-1294) | – |
| ~2.09M | 17 | 706 (494-1204) | 0 | 916 (503-1307) | – |
| ~3.5M | 19 | 871 (545-1355) | 0 | 1061 (725-1602) | – |

- **In most runs nothing streamed for minutes.** In 166 of 196 runs no reasoning token arrived early; then the whole output
  (median 49,883 completion tokens, reasoning included) arrived in a median 157 s. Only at about 30k input did
  reasoning usually stream from the start (30 of 51 runs), at a median of 57 tokens/s.
- **This is not comparable with the vendor's figures.** **Claim:** median TTFT 10.28 s at 1M and 45.00 s at 4M tokens, and
  386 output tokens/s [1], [6]. Savant always reasons before answering [3], and the reasoning was usually not streamed to
  us until late, so our first-token time includes most of the reasoning. We cannot measure prefill separately.
- **End to end, a 3.5M-token request took 1061 s (median; 725-1602 s over 19 runs).** Fine for batch review, slow for
  interactive use. Reasoning cannot be turned off; `low` effort is the documented way to go faster [4]. We did not test it.

## 6. Cost and caching

- The preview showed no per-token charge; the models page lists Savant as free during the preview [3]. **Vendor list
  price:** $0.10 per 1M input tokens, $0.01 cached, $0.50 output, at any prompt length [1]. At that price one 3.5M-token
  request is about $0.35 of input.
- **Prompt caching did not trigger for the full corpus.** The corpus is an identical prefix in every full-context request,
  yet all 19 requests at 3.5M reported 0 cached tokens, and only one of 17 at 2.09M reported any (8,192). One 479k
  request did report 479,104 cached tokens, but its first token came later than the uncached run 1 (992 s vs 889 s).

## 7. Stream stalls and failures

| Test | Attempts that failed and were rerun |
|---|---|
| Ten policies (73 graded) | 5 server-closed streams (`ChunkedEncodingError` or no end marker) on 3 full and 2 retrieval runs; 1 malformed JSON; 1 reasoning but no answer |
| Manuals (32 graded) | 14 stalled attempts: at two moments every open stream went silent together (9, then 5). Both matched pauses of the machine running our client; we saw nothing pointing to the API. |
| Chapters (76 graded) | 1 malformed JSON (rerun); 0 stalls; 0 server-closed streams; 0 429 retries |

- **Strength:** the API never returned a truncated or half-written answer as complete; a broken stream either raised an
  error or ended without the `[DONE]` marker, which our client treats as failed, as the docs advise.
- **Weakness:** a silent stream gives no signal. We needed a watchdog that kills a run after 7 minutes without events.
  The two synchronized stalls are most likely on our side, so they are not evidence against the API.

## 8. Concurrency and rate limits

- **Documented defaults** for Savant 1.4: 250 requests/min, 5,000,000 input tokens/min, 500,000 output tokens/min,
  10 concurrent requests and 5,000,000 concurrent input tokens per organization; a refused request returns 429, is not
  charged, and carries no Retry-After header [2].
- **Measured:** two 2.09M requests fit at once; at 3.5M only one fits, plus about 1.3M of retrieval requests. The API
  returned 429 about 93 times in the ten-policy test and about 14 times in the manual test, always before running.
  In the chapter test a queue that reserved room for the next full-context request and capped requests in flight got
  0 refusals.
- **Weakness for products:** a 10-chapter review at 3.5M tokens per chapter is ten sequential requests of 12-27 minutes
  each on default limits.

## 9. Output behaviour

- Strict `response_format` (JSON schema) made the first full run pad its answer with whitespace instead of JSON, so we
  send the schema in the prompt and parse the answer (`docs/savant-contributions.md`).
- 2 malformed JSON answers in about 195 graded runs: a doubled key (ten-policy test) and a missing value
  (`{"id": "F12": "topic", ...}`, chapter test). Both were rerun, not repaired.
- 1 run returned reasoning but no answer (ten-policy test).
- Temperature is fixed at 1 [3], so every result here is one sample. Repeats move single chapters by up to 2 points.

## 10. What is publicly known about SSA

I found no technical paper from Subquadratic on Savant's attention (its SubQ-1.1-Small report covers an earlier model).
What follows is from the vendor's own pages, unless marked otherwise. I could not check any of these figures myself, except where the "Our runs" column says so.

| Topic | What the source says | Source | Our runs |
|---|---|---|---|
| What SSA is | "content-dependent sparse attention": it "dynamically selects which positions to attend to based on content". Selection and attention "scale linearly with sequence length, while retaining the ability to access information from anywhere in the context". Contrasted with fixed patterns and with "quadratically expensive selection mechanisms like DSA". | Vendor launch post [1] | Not observable from the API. |
| Prefill cost | **Claim:** at 4M tokens, 575× fewer FLOPs per attention layer in prefill than dense grouped-query attention; 23× at 128K. | [1] | Not measurable from the API. |
| Trained sparse, not retrofitted | **Claim:** SSA is "natively trainable", so Savant was trained directly on multi-million-token sequences. (The earlier SubQ-1.1-Small report instead describes converting an existing open-weight model by swapping in SSA, so the two models were built differently.) | [1], [5] | – |
| Long-context accuracy | **Claim:** RULER 98.0% at 128K and 92.6% at 4M; AA-LCR 84.5; LongBench V2 68. | [1] | Our task is not a benchmark. Our full-context score fell when the corpus grew from 2.09M to 3.5M tokens (see above). That matches a small decline with length, but our evidence is a few runs. |
| Time to first token | **Claim:** median 10.28 s at 1M tokens and 45.00 s at 4M. Output speed of 386 tokens/s in the vendor chart (as reported by a third-party summary [6]). | [1], [6] | Our first *streamed* token came much later (see the latency section). Savant always reasons first, and in most of our runs no reasoning token streamed until late, so our number is not the same measurement as the vendor's. |
| A known trade-off | **Vendor statement:** the method that cut repetitive reasoning loops "introduced ... an increase in hallucinations"; "the model stopped searching prematurely". The vendor says it added "competence-anchored calibration" to teach abstention. | [1] | Our citation check found about 1% of full-context quotes not in the corpus and no fabricated statute in the outputs we read (see citations). We did see confident answers built on missing context in the retrieval arms (earlier `docs/baseline-comparison.md`). |
| Limits and defaults | Savant 1.4 default limits: 250 requests/min, 5,000,000 input tokens/min, 500,000 output tokens/min, 10 concurrent requests, 5,000,000 concurrent input tokens. 429s are not charged and come with no Retry-After header. Reasoning cannot be turned off; temperature is fixed at 1. The 4M window is shared by input and output; 12M is "a research result that's still in development". Status: preview; the models page lists the preview as free. | [2], [3], [4] | Matches what we saw: one 3.5M request fits at a time; 429s were rejected before running. |
| Independent kernel benchmark | **Third party (Appen, May 2026, about Subquadratic's then-latest model, not Savant 1.4):** SSA kernel 56× faster than FlashAttention-2 at 1M tokens on B200 (381 ms vs 21.4 s), 62.8× fewer FLOPs at 1M; RULER at 128K by task (multi-key 8-needle 68%); MRCR 8-needle at 1M 86.2%. Appen states it ran independently, with access to key algorithm code for the speed tests. | [7] | – |

Not to be confused: a separate public GitHub paper titled "Subquadratic Sparse Attention: Content-Routed Exact Attention
for Long Contexts" (jonsmirl/ssa) is by an unrelated author and is not Subquadratic's method. I do not use it here.

Sources (read on 2026-12-10):
1. Subquadratic, "Introducing SubQ Savant, an Ultra-Long Context Reasoning Model", Dec 2, 2026. https://subq.ai/introducing-subq-savant
2. SubQ docs, Rate limits. https://docs.subq.ai/using-the-api/rate-limits/
3. SubQ docs, Models. https://docs.subq.ai/using-the-api/models/
4. SubQ docs, FAQ. https://docs.subq.ai/using-the-api/faq
5. Subquadratic, SubQ-1.1-Small Technical Report. https://subq.ai/docs/subq-1-1-small-model-card.pdf
6. alteroid.com, "SubQ Savant: 4M-Token Context Reasoning Model", Dec 3, 2026 (summary of the vendor's charts). https://alteroid.com/subq-savant-4m-token-context-model/
7. Appen, "Benchmarking Subquadratic's latest model & SSA Kernel". https://www.appen.com/research/benchmarking-subquadratics-latest-model-ssa-kernel

## Query-free inventory (added 2026-12-10, `docs/inventory-evaluation.md`)

Asked for an exhaustive, cited inventory of patient-records clocks (access, breach notice, retention) across the whole
corpus with no document to search from, full context found 39 of 49 key clocks in both runs (25 and 26 of 26 must-haves) and labelled every
proposed or not-yet-effective clock correctly. That clearly beats plain hybrid retrieval at every budget (5 / 24 / 34 of
49) and Savant-planned retrieval at 32k and 128k (19, 30). It tied Savant-planned retrieval at 512k (39 of 49, all 26 must-haves).
So the long-context advantage on whole-corpus questions is real against weaker or smaller retrieval setups, but a strong
retriever whose queries Savant plans from the table of contents closes the gap, at about a seventh of the input tokens.

## Bottom line

- **Use full context** when the relevant law is not named in the document and the retrieval budget would be 128k or
  less. That is where it clearly wins, and it needs no retrieval stack.
- **Do not claim it beats every RAG setup.** A strong hybrid retriever with Savant-written queries and a 512k budget
  tied it on the 3.5M corpus, and tied it again on the query-free inventory test.
- **Send one chapter per request,** because the output size stays about the same per request.
- **Plan for batch latency and one big request at a time.**
- **Check citations mechanically.** They are very good but not perfect, and full context has the most quotes that are
  not in the corpus.
