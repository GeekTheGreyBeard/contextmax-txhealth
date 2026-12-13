# Full context vs. retrieval: same model, same documents

**Question:** does putting the whole 2.1M-token corpus in one request beat the usual approach of chunking it,
retrieving the most relevant pieces, and sending only those?

**Setup (identical across arms except for what goes in `<CORPUS>`)**
- Model: `subq-savant-1.4`, Chat Completions, streaming, `reasoning_effort: high`, same system prompt (v2), same JSON
  output format, same quote checker (`src/verify.py`, which checks every quote against the full cited corpus file in both arms).
  SubQ offers no smaller text-generation model with the same API, so the baseline is the same model with only retrieved chunks.
- Full context: all 58 public-law sources (layers 1-3), about 2.09M tokens.
- Retrieval baseline (`src/retrieval.py`): about 600-token chunks on paragraph boundaries, BM25, one query per paragraph
  of the document plus one for the whole document, reciprocal-rank fusion, packed into a 32k or 128k token budget.
  Chunks keep their source id, citation, status, and nearest section heading, and are wrapped in the same `<SOURCE>` tags.
  - **v1** was my first version.
  - **v2** applies the fixes from a Savant code review of v1. It keeps file headers, numeric tokens and "part" (so
    "42 CFR Part 2" survives), adds light stemming, splits long paragraphs, and enforces the budget with a real token count.
    v2 is the fairer, stronger baseline, so I report both.
  - No embedding model is installed on this box, so the baseline is lexical only. A hybrid/embedding retriever might do
    better; this is not a claim about every possible RAG system.
- Grading: by hand against each document's answer key. C = caught with a controlling citation; P = partly (problem
  noticed but the Texas rule that decides it is missing, or it was only flagged as unclear); M = missed or answered
  wrongly. Score = C + 0.5·P. Grades are mine, written down before this table was built; the run outputs are in `out-local/`
  (full-context outputs are also in `samples/demo-output/`).
- Timing caveat: several requests ran at the same time on one account, so wall times are indicative only.

## Document 1: AI scribe rollout plan (10 planted Texas gaps)

| | Full context | BM25 128k v1 | BM25 128k v2 | BM25 32k v1 | BM25 32k v2 |
|---|---|---|---|---|---|
| Gaps C / P / M | **10 / 0 / 0** | 6 / 2 / 2 | 6 / 2 / 2 | 3 / 4 / 3 | 2 / 4 / 4 |
| Score (of 10) | **10** | 7 | 7 | 5 | 4 |
| TRAIGA hospital-district exclusion flagged | yes | yes | yes | no ("TRAIGA not in corpus") | yes |
| Wrong answers on a key item | 0 | 1 | 1 | 3 | 0 |
| Quotes verbatim / total | 97 (+2 near) / 100 | 95 / 95 | 98 / 98 | 53 / 53 | 76 / 76 |
| Input tokens (API) | 2,090,805 | 122,930 | 122,411 | 31,564 | 31,815 |
| Output tokens (incl. reasoning) | 46,430 | 55,944 | 54,747 | 40,170 | 63,259 |
| Wall time | 813 s | 1,016 s* | 484 s | 319 s | 627 s |

\* ran alongside a full-context request.

Per gap (full / 128k v1 / 128k v2 / 32k v1 / 32k v2):

| # | Gap | Full | 128k v1 | 128k v2 | 32k v1 | 32k v2 |
|---|---|---|---|---|---|---|
| 1 | U.S.-only EHR storage (HSC 183.002) | C | M ("not per se unlawful") | M (cites 183.002 but not the U.S. requirement; "HIPAA does not ban offshore storage") | M ("not prohibited by the corpus") | M |
| 2 | TRAIGA AI disclosure (BCC 552.051(f)) | C | C | P (183.005(b) only; 552.051 text not retrieved) | M | P |
| 3 | Clinician review / auto-sign (HSC 183.005, 22 TAC 163.1) | C | P (federal CoP only) | C | P | P |
| 4 | Texas privacy + AI training (HSC 181.101, GC 2054.5191) | C | P | M | P | M |
| 5 | Parent access to minors' EHR (HSC 183.006) | C | M | C | M ("reasonable safeguard") | M |
| 6 | Retention (HSC 241.103, 22 TAC 163.2) | C | C | P | M ("six years is consistent") | P |
| 7 | Vendor-held records are public information | C | C | C | C | C |
| 8 | Open Meetings / walking quorum | C | C | C | C | P |
| 9 | Texas AG breach notice (BCC 521.053) | C | C | C | P | M |
| 10 | 42 CFR Part 2 | C | C | C | C | C |

## Document 2: records access / telehealth policy (unscripted; key built by hand afterward)

Key: `docs/second-document-answer-key.md` (8 core "A" items, 6 secondary "B" items; graded by me).

| | Full context | BM25 128k v1 | BM25 128k v2 |
|---|---|---|---|
| A items C / P / M (of 8) | **8 / 0 / 0** | 4 / 1 / 3 | 4 / 1 / 3 |
| B items C / P / M (of 6) | 5 / 0 / 1 | 4 / 1 / 1 | 5 / 0 / 1 |
| Misses | B14 (PIA request channels, GC 552.234) | A3 HIE notice (181.154), A4 parent proxy (183.006), A6 offshore hosting (183.002), B14 | A3, A6, A9 training (181.101), B14 |
| Quotes verbatim / total | 92 (+1 near) / 96 | 60 (+1 near) / 97 | 68 (+3 near) / 77 |
| Citation errors | 3 right quotes with a wrong source-id prefix (L3- instead of L2-) | 33 right quotes with shortened source ids; **3 quotes of the not-yet-effective 2026 HIPAA rule labelled as current eCFR text** | **6 quotes of the not-yet-effective 2026 HIPAA rule labelled as current eCFR text** |
| Input / output tokens | 2,090,797 / 50,417 | 122,479 / 45,559 | 122,335 / 40,064 |
| Wall time | 1,011 s | 903 s* | 402 s |

My key got one item wrong, and the full-context run caught it. I expected "redacting patient information from a
public-information response without asking the AG" to be a problem (A7). The full-context run said it is fine and quoted
Gov't Code 552.002(d): protected health information "is not public information and is not subject to disclosure under this
chapter." It is right and I was wrong. Both baselines repeated my mistake. A7 is excluded from the A-item counts above.

All three runs also found things my key missed: Occ. Code 159.0062 (sensitive results such as likely malignancy may not
go to the portal before the third day), and in the full and v2 runs 42 CFR 482.13(d)(2) (hospital patients may ask for
records orally). My key had wrongly marked automatic release of test results as "consistent."

## What this shows

1. **On the questions that matter here, full context wins clearly.** It caught 10/10 and 8/8 core items. The best
   retrieval setup caught 7/10 and 4/8 (5/10 or less at 32k). The misses aren't random: they are the Texas-specific
   rules, which share few words with the plan (HSC 183.002, 183.006, 181.154). Retrieval pulls in hundreds of chunks
   of federal preamble that share the plan's vocabulary and crowds them out.
2. **Retrieval fails confidently.** Several baseline answers said a practice was permitted ("offshore storage is not
   prohibited," "six years is consistent," "the portal default is a reasonable safeguard") because the controlling rule
   was not in the retrieved excerpts. The model can't tell "the law says nothing" from "the retriever didn't bring it."
3. **Version confusion is a retrieval failure too.** Only the baselines quoted the November 2026 HIPAA final rule (effective
   2027) as if it were current eCFR text. With both versions present in full, the full-context run kept them apart.
4. **Citation hygiene is high in every arm.** Every quote in every run exists somewhere in the corpus. The errors are
   attribution errors (wrong source id or version), not invented text.
5. **Costs:** full context reads about 17× more input tokens than the 128k baseline. Savant is free during the preview; at
   the earlier list price of $0.10 per 1M input tokens that is about $0.21 per document. It takes about 10 minutes before the
   first token arrives.

Raw outputs: `out-local/` (local). The full-context outputs ship in `samples/demo-output/`. Reproduce with
`python src/analyze.py DOC --retrieval-budget 128000`.

## Strong retrieval baseline: embeddings, hybrid fusion, reranking, agentic queries

The question Rodney asked: does full context still win against a **strong** retrieval baseline, not just BM25? The answer
step is unchanged (same model, prompt v2, output format and quote checker). Only what goes into `<CORPUS>` changes.

**Pipeline** (code: `src/strong_retrieval.py`, `tools/gd_retrieve.py` on Greydesk, `tools/plan_queries.py`)
- **Chunks:** about 512 tokens, about 128-token overlap, built from paragraph-sized units of at most 80 tokens. Each
  chunk is tagged with its source id, citation, status and nearest section heading. There are 5,513 chunks over 58
  sources. When excerpts are packed, overlapping or neighbouring units are merged, so overlap never uses the budget twice.
- **Retrieval on Greydesk (RTX 4070 Ti, fp16):** dense retrieval with **BGE-M3**, lexical **BM25** (k1=1.2, b=0.75), and
  reciprocal-rank fusion of the two (top 400 candidates each, k=60). A **bge-reranker-v2-m3** cross-encoder then reranks
  each query's candidates, keeping 200. Each chunk is embedded with its "citation | heading" prefix.
- **Across queries:** RRF (k=60) over the reranked lists of all queries. Query weights were fixed in advance, following
  Savant's review: whole document 0.5, paragraph queries 0.7, Savant round-1 queries 1.5, round-2 queries 2.0.
- **Packing:** in fused-rank order. Pass 1 caps each source at 15% of the budget so one long chapter can't take it all;
  pass 2 fills what is left. Sources appear in relevance order. Each source's file header is included with its first
  excerpt, because the full-context arm has it too.
- **Budgets:** 32k, 128k and 512k total prompt tokens.

**Variants (query sets)**
- **H**: hybrid + rerank. Queries are the document's paragraphs plus the whole document (doc 1: 29, doc 2: 42).
- **A1**: agentic, one round. Savant reads the document and the corpus table of contents (source ids, titles, citations;
  no law text) and writes law-style search queries, with optional source targets (doc 1: 61, doc 2: 72). These are added
  to the paragraph queries.
- **A2**: A1 plus a second Savant round. Savant sees the headings and first words of the top 5 hits per round-1 query and
  writes follow-ups for issues that look under-covered (doc 1: +40, doc 2: +36). A2 was run at 128k only.

**Savant's design review** (`review-strong-baseline`) found 10 issues. I fixed these:
- truncation of long queries and of the query+passage pair in the reranker;
- an overlap that never fired, because units were larger than the overlap;
- no source-diversity cap;
- alphabetical source order;
- BM25 scoring the citation prefix;
- a cache keyed only by file name;
- fragile JSON parsing in the planner.

I checked that the BM25-v2 and full-context prompts differ from the strong prompt only by the one-line
"(Retrieval mode …)" note. The answer keys were never given to the planner or the retriever, and no parameter was tuned
on the results.

**Grading.** C = the finding cites the controlling Texas (or Part 2) section; P = the problem is noticed but the controlling
citation is missing or it is only flagged as unclear; M = missed or answered wrongly. Score = C + 0.5·P. A citation-based
first pass (`tools/auto_grade.py`) was then reviewed by hand, item by item.

### Combined table

**Document 1: AI scribe plan (10 planted gaps)**

| Arm | 32k | 128k | 512k |
|---|---|---|---|
| Full context (2.09M) | | **10 / 10** (all budgets: 10/0/0) | |
| BM25 v2 | 4 (C2 P4 M4) | 7 (C6 P2 M2) | – |
| H: hybrid + rerank | 2.5 (C1 P3 M6) | 6 (C3 P6 M1) | 8.5 (C7 P3 M0) |
| A1: + Savant queries | 6 (C4 P4 M2) | 8.5 (C8 P2 M0) | **10 (C10 P0 M0)** |
| A2: + Savant follow-ups | – | 8.5 (C8 P2 M0) | – |

**Document 2: Mesquite Draw HIM-14 (8 core "A" items + 6 secondary "B" items = 14; A7 excluded, see key correction)**

| Arm | 32k | 128k | 512k |
|---|---|---|---|
| Full context (2.09M) | | **13 / 14** (A 8/0/0, B 5/0/1) | |
| BM25 v2 | – | 9.5 (A 4/1/3, B 4/1/1) | – |
| H: hybrid + rerank | 7 (A 2/5/1, B 4/1/1) | 10 (A 6/2/0, B 5/2/0) | 10 (A 6/2/0, B 5/2/0) |
| A1: + Savant queries | 12.5 (A 6/2/0, B 5/1/0) | 12.5 (A 8/0/0, B 5/1/0) | **14 (A 8/0/0, B 6/0/0)** |
| A2: + Savant follow-ups | – | 12.5 (A 8/0/0, B 5/1/0) | – |

B14 (PIA request channels, Gov't Code 552.234) is missed by full context and caught by A1 at 512k. A1 at 512k is the
only arm with 14/14 on document 2.

**Tokens, time and citations**

| Run | Input tok | Output tok | Time | Quotes verbatim / total (problems) |
|---|---|---|---|---|
| doc1 full | 2,090,805 | 46,430 | 813 s | 97 +2 near / 100 |
| doc1 BM25 v2 32k / 128k | 31,815 / 122,411 | 63,259 / 54,747 | 627 / 484 s | 76/76 ; 98/98 |
| doc1 H 32k / 128k / 512k | 30,206 / 120,414 / 478,901 | 39,531 / 47,630 / 57,358 | 667 / 733 / 500 s | 48+1n/49 ; 57/57 ; 99+2n/101 |
| doc1 A1 32k / 128k / 512k | 30,333 / 120,249 / 478,458 | 51,472 / 55,974 / 67,480 | 871 / 794 / 544 s | 83/83 ; 123+3n/131 (5 "absent": 4 are 2026 final-rule text labelled as eCFR, 1 from the proposed Security Rule) ; 127/137 (10 right quotes under a shortened source id) |
| doc1 A2 128k | 120,187 | 50,291 | 429 s | 109 +2 near / 111 |
| doc2 full | 2,090,797 | 50,417 | 1,011 s | 92 +1 near / 96 (3 wrong layer prefix) |
| doc2 BM25 v2 128k | 122,335 | 40,064 | 402 s | 68 +3 near / 77 (6 final-rule-as-eCFR) |
| doc2 H 32k / 128k / 512k | 30,290 / 120,820 / 479,367 | 46,431 / 55,723 / 69,831 | 189 / 830 / 631 s | 78/78 ; 109/112 (3 quotes exist only in the ch. 281 file) ; 114+2n/116 |
| doc2 A1 32k / 128k / 512k | 30,385 / 120,428 / 478,726 | 83,461 / 43,429 / 65,957 | 1,494 / 652 / 1,004 s | 134/134 ; 98/98 ; 128+1n/129 |
| doc2 A2 128k | 120,349 | 44,558 | 350 s | 93 +2 near / 95 |

Retrieval compute on Greydesk: about 1.5-6 minutes per query set (embedding the corpus about 41 s once; query + rerank
93-373 s). Savant's query planning: 4 calls. The usage records for the two doc 1 calls were lost when the box was replaced; the two
surviving ones (doc 2) used 6.7k + 39.8k input and 11.0k + 13.2k output tokens. Several Savant runs overlapped, so
wall times are indicative only.

**Does the controlling text even reach the model?** `tools/context_recall.py` looks for verbatim phrases from the
controlling sections in the packed context. It is a diagnostic only and was not used to tune anything.

| Context (doc 1: 9 probes) | 32k | 128k | 512k | | doc 2 (11 probes) | 32k | 128k | 512k |
|---|---|---|---|---|---|---|---|---|
| BM25 v2 | 1 | 3 | – | | BM25 v2 | 2 | 3 | – |
| H | 0 | 2 | 4 | | H | 3 | 7 | 8 |
| A1 | 4 | 6 | 9 | | A1 | 5 | 9 | 11 |
| A2 | 2 | 6 | 9 | | A2 | 5 | 9 | 11 |

### What strong retrieval still misses

- **H (embeddings + rerank, paragraph queries) is no better than BM25 v2 at 128k** (doc 1: 6 vs 7; doc 2: 10 vs 9.5, a half-point difference that is within grading noise).
  Document paragraphs use the district's own words. They do not use the statutory vocabulary of the rules that decide
  the issue (e.g. "physically maintained in the United States"), so the dense and lexical lists miss it. H wins only at
  512k, where it reads about a quarter of the corpus.
- **Savant-planned queries are what makes retrieval strong.** They are phrased like the law and name the likely
  sources. At 128k, A1/A2 reach 8.5/10 and 12.5/14; BM25 v2 gets 7 and 9.5.
- **The second round (A2) added nothing at 128k.** It matched A1 on both documents, and on doc 1 at 32k it was worse
  on the probe test (2/9 vs 4/9).
- **At 128k the agentic runs still miss training and breach notice.** On doc 1 both miss item 9 (Texas AG breach notice,
  BCC 521.053), and item 4 is partial (DIR AI-ethics sections only, not 181.101 or 2054.5191). On doc 2 they repeat the
  answer-key error on A7: they say redaction needs an AG decision, without finding 552.002(d). Only full context and the
  512k runs got A7 right.
- **Small budgets still produce confident "not in the corpus" answers.** H at 32k said "The corpus does not prohibit
  offshore storage" and "The corpus does not contain TRAIGA". A1 at 32k said the Open Meetings Act "is not included."
- **Header hint:** strong-baseline excerpts carry the source file header, and some H findings cite a duty "as noted in
  the corpus metadata" without the section text. That helps retrieval, not full context, and is counted as partial.
- **At 512k (about 23% of the corpus), A1 matched full context on doc 1 and beat it on doc 2** (14 vs 13). The margin is
  one secondary item and is within run-to-run variance. Savant also spends 2 extra planning calls there.

## 2026-12-12 rerun: full context vs. H / A1 on the Dec 12 tests

Spec frozen before any output: `docs/retrieval-rerun-spec.md` (commit `00797af`). Same prompts, keys and graders as the
Dec 12 full-context runs; only `<CORPUS>` changes. Retrieval on Greydesk (RTX 4070 Ti): BGE-M3 + BM25 + RRF +
bge-reranker-v2-m3; A1 adds 59-70 Savant-planned queries per test. Budget = tokens of retrieved corpus excerpts.
Outputs: `runs/2026-12-12/retr-*`, rankings and query sets in `runs/2026-12-12/retrieval/`.

| Test | Full | H 32k | H 128k | H 512k | A1 32k | A1 128k | A1 512k |
|---|---|---|---|---|---|---|---|
| Inventory (of 22) | 22/22 | 2/22 | 6/22 | 17/22 | 9/22 | 17/22 | 21/22 |
| What-if S1 (of 8) | 7/8 | 6/8 | 7/8 | 7/8 | 6/8 | 7/8 | 7/8 |
| What-if S2 (of 5) | 4/5 | 3/5 | 2/5 | 4/5 | 3/5 | 4/5 | 4/5 |
| Checker c3 (of 19) | 13.5 (rep.) | 8 | failed (stream ended early) | 16 | 7.5 | 10 | 15.5 |

Cells: key items found (inventory 22 clocks; S1 8 and S2 5 policy/corpus spots) or checker score on the 19-item key
(run on the 4 synthetic policies, the empty file and the 2 samples). "(rep.)" = after the one allowed code-only repair
(full-context c3 crashed as generated). "failed" = the H 128k checker stream ended before completion (one attempt, not retried).

Checker detail (score / cross-policy control / citations verbatim / empty plan_quote):
- full context c3 (repaired): 13.5 / 6.0 / 446 of 459 / 1 of 128
- H 32k: 8.0 / 3.5 / 181 of 181 / 1 of 71 (ran as generated)
- A1 32k: 7.5 / 6.0 / 261 of 261 / 1 of 105 (ran as generated)
- A1 128k: 10.0 / 8.0 / 469 of 469 / 1 of 141 (ran as generated)
- H 512k: **16.0 / 10.5** / 454 of 454 / 0 of 108 (ran as generated)
- A1 512k: **15.5 / 10.5** / 446 of 446 / 1 of 89 (ran as generated)

Inventory detail: citations verbatim in every arm; one H-128k clock from the proposed Security Rule labelled in_force.
Disagreements found: full 3/3, H 32k/128k 2/3, H 512k 3/3, A1 32k/128k 2/3, A1 512k 3/3.

How the arms are wired:

```mermaid
flowchart LR
    C["Corpus<br/>83 federal + Texas sources<br/>~3.5M tokens"] --> F["Full context<br/>all 3.5M tokens, one request"]
    C --> R["Retrieval<br/>chunks ranked by BGE-M3 + BM25 + RRF + reranker"]
    R --> H["H: hybrid retrieval<br/>32k / 128k / 512k excerpts"]
    R --> A["A1: H + Savant-planned queries<br/>32k / 128k / 512k excerpts"]
    F --> M["SubQ Savant<br/>(only model that fits 3.5M)"]
    H --> M2["SubQ Savant, GPT-6 Luna / 6.2 Sol,<br/>Grok 4.3 / 4.7 (same prompts)"]
    A --> M2
    M --> G["Graders + answer keys<br/>(written before the runs)<br/>quotes checked verbatim"]
    M2 --> G
    G --> K["Scores + cost per question"]
```

![Inventory recall by budget: full context 22; A1 9/17/21; H 2/6/17](img/inventory-recall.png)

### Read (plain words)
- **Small budgets: full context wins clearly.** On the query-free inventory, H found 2 and 6 of 22 clocks at 32k and
  128k, A1 9 and 17, against 22 for full context. This repeats Dec 10.
- **At 512k, Savant-planned retrieval nearly ties.** A1 512k found 21 of 22 clocks and matched full context on S2; H
  512k matched it on S1; at 128k and 512k both retrieval arms reached 7/8 on S1 and A1 4/5 on S2. On these small, easy keys the what-if tests do not separate the arms.
- **Checker: retrieval at 512k scored higher than full context** (16.0 and 15.5 vs 13.5), and both ran as generated,
  while the full-context c3 needed a repair round. Their control scores also rose (10.5 vs 6.0), so part of the gain is
  more generic findings, but the real-minus-control gap (5.5 and 5.0) is close to full context's (7.5). Full context
  also had 13 quotes not found in their source; the retrieval checkers had none. Honest conclusion: on this test a
  512k retrieved slice was at least as good a basis for writing the checker as the whole corpus.
- Overall: full context is the simplest way to get top results with no retrieval stack and no tuning, and it dominates
  at 32k-128k. A strong retriever with Savant-planned queries at 512k (about 1/7 of the corpus) reaches roughly the
  same results on these tests. That matches the Dec 10 finding.

### Caveats
- One run per cell; Dec 10 showed swings of a few points between identical runs.
- Keys are small (22, 8, 5, 19 items) and written by the same person; ceiling effects on inventory and impact. The c3 key
  is not blind for c3 (all c3 arms share that bias, including retrieval).
- The impact grader matches target plus keywords and is lenient; code spots and patches are not scored.
- The S1/S2 rankings were computed in one de-duplicated GPU job (each query is ranked independently, so this equals four
  separate jobs); `tools/rerun/split_scomb.py`.
- Some answer calls first failed with HTTP 429 (SubQ's limit is 10 requests in progress); they were rerun unchanged and the
  failed attempts are in `runs/2026-12-12/calls.jsonl`.
- c2 was not rerun with retrieval (H ranking computed only), to keep within time and the request limit.
