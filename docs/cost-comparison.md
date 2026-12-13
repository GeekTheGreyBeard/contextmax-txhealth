# Cost comparison: 3.5M-token full context vs. retrieval (RAG), across providers

Draft, 2026-12-13. Research tool, not legal advice. The corpus is public law; the test policies are synthetic.

**Labels used below.** MEASURED = read from an API response (token counts, cached tokens, xAI's billed cost) or a grader.
COMPUTED = list price × token counts. Anthropic numbers are COMPUTED estimates only (no account, no live test).

## Bottom line

- **Only SubQ Savant can take the whole 3.5M-token corpus in one prompt.** Every other model tops out at 1M or below
  (GPT-6.x 922k input, Claude 1M, Grok 4.3 1M, Grok 4.7 500k). For everyone else, retrieval (RAG) is the only option.
- **Cold, one-off questions: RAG on SubQ is cheapest at the same quality.** On Dec 12, SubQ full context averaged $0.376 per
  question at 85% of the answer keys. SubQ with planned retrieval at 512k (A1 512k) averaged $0.075 at 86%. That is 5x cheaper,
  but it adds a retrieval stack (index, GPU or embedding API, reranker, planning call).
- **Repeat questions on the same corpus: full context catches up.** With the 3.5M prefix cached ($0.01 per 1M), a warm
  SubQ full-context question costs about $0.06. That is in line with SubQ A1 512k and cheaper than every non-SubQ RAG option
  except GPT-6 Luna. RAG gets little help from caching, because each new question retrieves different excerpts.
- **Other providers cost far more for the same retrieved prompts.** At A1 512k, a cold question costs $0.159 on GPT-6 Luna,
  $1.47 on Grok 4.3, $1.81 on Sonnet 5.5 (est.), $3.18 on GPT-6.2 Sol and $12.70 on GPT-6.3 Astra, against $0.075 on SubQ.
  Above 272k (OpenAI) or 200k (xAI), long-context surcharges double the input rate for the whole request.
- **At clinic scale none of this matters; at hospital scale it does.** 20 questions a month cost $1–8 on SubQ in any mode.
  500 questions a month cost $36–188 on SubQ full context (warm vs. cold), $38 on SubQ A1 512k, and $730–$6,350 on
  Grok 4.3, Sol or Astra at 512k.
- **Measured live: cheaper models with RAG can match the quality, but only Luna does it for less money (MEASURED).**
  - GPT-6 Luna with planned 512k retrieval scored 84% vs. Savant's 88% on the same cells, for $0.14 a question cold or
    $0.025 cached. That is below SubQ full context at list price ($0.38 cold, ~$0.06 cached), but above SubQ's own
    A1 512k ($0.075).
  - GPT-6.2 Sol with planned 512k retrieval scored best of all: 97% (22/22, 8/8, 5/5, checker 17.0 of 19), above Savant
    full context (85%). But it costs $2.94 a question, about 8x SubQ full context. Equal or better job: yes. Lower or
    equal expense: no.
  - Grok 4.7 at A1 128k scored 81% vs. Savant's 74% on those cells, for $0.78 a question.
  - Grok 4.3 at 512k scored 27–32% and is not a substitute.
- **SubQ pricing caveat.** Savant is a preview. subq.ai/pricing lists $0.10 input / $0.01 cached / $0.50 output per 1M with
  "Free until December 13", and docs.subq.ai still listed every rate as "Free" on Dec 13. The Dec 12 runs cost $0. Every SubQ
  dollar figure here is what those runs would cost at the posted list price.

Live OpenAI and xAI results (same prompts, same graders) are in [cost-live.md](cost-live.md), with a summary [below](#live-results-measured).

## Charts

![Cost vs. score per question](img/cost-vs-score.png)

Cold cost per question (log scale) against score. SubQ dots: list-price cost, Dec 12 measured score; the hollow dot is
SubQ full context with the corpus cached. OpenAI/xAI dots: measured live Dec 13. Anthropic lines: cost estimate only, not tested.
GPT-6.2 Sol scored highest (97%) at about 8x the cost of SubQ full context.

![Cold vs. cached cost for the same inventory question](img/cold-vs-cached.png)

Same inventory prompt sent twice. SubQ bars are COMPUTED from list prices (cache-read rate on the repeat); the others
are MEASURED from the providers' cached-token counts.

![Monthly cost by volume](img/monthly-cost.png)

20 questions a month (clinic) vs. 500 (hospital), list prices, from `runs/2026-12-12/cost/scenarios.json`.

## Summary table (COMPUTED, cold, per question, averaged over the four tasks)

Quality is SubQ Savant's MEASURED Dec 12 score (mean of score/key size over inventory, S1, S2 and checker c3). Other
models' measured scores on the same prompts are in [cost-live.md](cost-live.md).

| Approach | Quality (Savant) | SubQ Savant | GPT-6 Luna | Grok 4.3 | Grok 4.7 | Sonnet 5.5 (est.) | GPT-6.2 Sol | Opus 5.5 (est.) | GPT-6.3 Astra |
|---|---|---|---|---|---|---|---|---|---|
| Full context (3.5M) | 85% | $0.376 (warm: ~$0.06) | won't fit | won't fit | won't fit | won't fit | won't fit | won't fit | won't fit |
| RAG A1 32k | 54% | $0.026 | $0.028 | $0.177 | $0.364 | $0.562 | $0.556 | $1.12 | $2.22 |
| RAG A1 128k | 74% | $0.040 | $0.044 | $0.316 | $0.606 | $0.900 | $0.885 | $1.80 | $3.54 |
| RAG A1 512k | 86% | $0.075 | $0.159 | $1.47 | won't fit (500k) | $1.81 | $3.18 | $3.61 | $12.70 |
| RAG H 512k (no planning) | 82% | $0.071 | $0.155 | $1.44 | won't fit | $1.71 | $3.10 | $3.42 | $12.41 |

Per-task, per-cell costs for every model are in `runs/2026-12-12/cost/cells.json`. The full scenario matrix is in
[cost-tables.md](cost-tables.md).

## When full context beats RAG on cost, and when it doesn't

**Full context wins (SubQ only):**
- Many questions hit the same corpus while the cache is warm (a busy hospital day, an audit session, drill-down questions).
  The warm cost is about $0.035 of cached input plus output, roughly $0.06 a question.
- You'd otherwise run RAG on a premium model. Cold full context on SubQ ($0.38) already costs less than A1 512k on Grok 4.3,
  Sonnet, Sol, Opus or Astra.
- You count the cost of building and running a retrieval stack (GPU or embedding API, index refreshes, planning, tuning),
  or you can't afford its recall losses. At 32k and 128k, RAG lost a lot of quality: inventory scored 2–17 of 22 vs. 22 of
  22 for full context.

**RAG wins:**
- Questions are sporadic, so every call is cold, and retrieval can run at 512k with planning. On SubQ, A1 512k costs 5x less
  than full context at the same Savant quality.
- You need a provider other than SubQ: RAG is the only way in, and 512k is where quality holds up.
- Cheapest of all is RAG on the low tier. In the live runs, GPT-6 Luna with planned 512k retrieval scored 84% (Savant: 88% on
  the same cells) at $0.14 a question cold. It is the only tested option that comes near full-context quality for less than
  SubQ full context at list price. It still costs about twice SubQ's own A1 512k. GPT-6.2 Sol at A1 512k beat full context on
  quality (97%) but costs about 8x as much.
  the same cells) at $0.14 a question. That is near Savant's full-context quality for about a third of its list price.

## Scenario details (all COMPUTED unless labeled)

Full tables are in [cost-tables.md](cost-tables.md), generated by `tools/cost/scenarios.py`. In short:

**(a) Cached vs. uncached.** Cold first query, then N follow-ups that change only ~2,000 tokens at the end of the prompt.

| Provider / model | Caching | Write cost | Read cost | Lifetime / minimum |
|---|---|---|---|---|
| SubQ Savant | Automatic (implicit); `prompt_cache_key` or `x-session-id` helps | none | $0.01 (0.1x) | not published |
| OpenAI GPT-6.x | Automatic (implicit) by default; explicit breakpoints in the Responses API | 1.25x input (30-min default); 2.5x for 12 h | 0.05x (Astra, Sol, Terra), 0.1x (Luna) | 30 min default minimum, 12 h optional, max 24 h; min 1,024 tokens |
| Anthropic Opus/Sonnet 5.5 | Explicit opt-in (`cache_control`) | 1.25x (5 min) or 2x (1 h) | 0.05x | 5 min or 1 h; min 512 tokens |
| xAI Grok 4.x | Automatic; `prompt_cache_key` or `x-grok-conv-id` header recommended | none | $0.50 of $2 (Grok 4.7), $0.20 of $1.25 (Grok 4.3) | not published; entries can be evicted at any time |

| N follow-ups (total incl. cold) | N=1 | N=10 | N=100 | N=100, no cache |
|---|---|---|---|---|
| SubQ full context | $0.44 | $0.98 | $6.39 | $37.96 |
| SubQ A1 512k (same excerpts) | $0.09 | $0.31 | $2.50 | $6.90 |
| GPT-6 Luna A1 512k | $0.19 | $0.54 | $4.06 | (always on) |
| Grok 4.3 A1 512k | $1.81 | $5.35 | $40.70 | $143.41 |
| Sonnet 5.5 A1 512k (est.) | $2.43 | $6.50 | $47.17 | $167.77 |
| GPT-6.2 Sol A1 512k | $3.72 | $9.87 | $71.45 | (always on) |

Follow-ups keep their full output size here, so output dominates warm calls. OpenAI's implicit caching means a cold call
pays the 1.25x write rate whether or not the prefix is ever reused. This is included above.

**(b) Batch.** OpenAI and Anthropic take 50% off; xAI takes 20% off Grok 4.x (results typically within 24 h); SubQ publishes
no batch discount. Batch Sol A1 512k is $1.59 and batch Grok 4.3 is $1.17, still 15–20x SubQ realtime.

**(c) Long-context tiers.** OpenAI: above 272k prompt tokens, input and cache rates double and output rises 1.5x, for the
whole request. xAI: from 200k, all rates double for the whole request (cached tokens count toward the threshold). Anthropic
Opus and Sonnet 5.5: flat across the 1M window, but the newer tokenizer produces ~30% more tokens for the same text (applied
as ×1.3 to input). SubQ: flat to 4M.

**(d) Output-heavy vs. output-light.** Output share of a cold A1 128k call: checker c3 (87k output tokens) 59–78%;
S1 what-if (39k) 36–58%; inventory (16k) and S2 (20k) 21–41%. The checker is output-dominated on every provider, so caching
and smaller prompts save little there. Reasoning-token volume varies by model; the live runs measure it (xAI reports
reasoning tokens outside `completion_tokens`, and the harness adds them back).

**(e) Retries and failures.** Dec 12: 41 SubQ calls, 6 failed. Five were HTTP 429 rate limits (rejected before processing;
assumed unbilled). One stream dropped mid-answer (c3 H 128k). A dropped call that bills its prompt costs $0.012 at 124k on
SubQ, $0.31 on Sol, $0.25 on Grok 4.7; a dropped 3.5M full-context call costs $0.35 on SubQ. A1's planning call adds about
16% to an A1 128k question on every provider (SubQ $0.007, Sol $0.14, Grok 4.3 $0.05).

**(f) Full context vs. RAG including the index.** Embedding the 9,254 chunks (4,529,202 tokens with overlap) costs $0 on
the local Greydesk GPU (BGE-M3; electricity only), $0.09 with text-embedding-3-small, or $0.59 with text-embedding-3-large.
Spread over 20 questions that is $0.005–$0.03 each; over 500 it is under $0.002. A hosted reranker is not priced here (ours
ran locally). The index is not where the money goes.

**(g) Monthly.** Equal mix of the four tasks. Clinic: 20 spread-out questions (all cold). Hospital: 500 questions in
working-day bursts. RAG rows include a monthly re-index with text-embedding-3-large ($0.59).

| Monthly | Clinic 20/mo | Hospital 500/mo |
|---|---|---|
| SubQ full context | $7.52 | $187.90 cold / $36.38 with a warm prefix (1 cold + 24 warm a day) |
| SubQ A1 128k / 512k | $1.40 / $2.09 | $20.83 / $38.12 |
| GPT-6 Luna A1 128k / 512k | $1.47 / $3.76 | $22.72 / $79.99 |
| Grok 4.3 A1 128k / 512k | $6.90 / $29.93 | $158.36 / $734.22 |
| Grok 4.7 A1 128k | $12.72 | $303.82 |
| Sonnet 5.5 A1 128k / 512k (est.) | $18.59 / $36.73 | $450.66 / $904.07 |
| GPT-6.2 Sol A1 128k / 512k | $18.29 / $64.11 | $443.11 / $1,588.56 |
| GPT-6.3 Astra A1 512k | $254.66 | $6,352.46 |

## Assumptions

- Token counts are the ACTUAL SubQ usage from `runs/2026-12-12/*/stats.json`. Other tokenizers differ, and Anthropic is scaled
  ×1.3. The live OpenAI and xAI runs report their own counts.
- Output size for other models is assumed equal to Savant's (reasoning included). The live runs show the real numbers.
- A1 retrieval reuses Savant's planned queries. The cost tables price the planning call on each model; the live runs reuse
  Savant's rankings, so the prompts are identical.
- Local GPU retrieval (embedding, BM25, reranker on Greydesk) is treated as $0 marginal cost.
- The checker's H 128k cell borrows A1 128k token counts because Savant's H 128k stream dropped.
- Grok 4.7 cells must leave ~32k tokens of room for output inside its 500k window, so 512k cells go to Grok 4.3.
- No regional premiums are applied: the xAI US endpoint is 1.1x; Anthropic data residency is not used.

## Prices and sources (read 2026-12-13, standard tier, USD per 1M tokens)

| Model | Input | Cached | Output | Context | Source |
|---|---|---|---|---|---|
| subq-savant-1.4 | $0.10 | $0.01 | $0.50 | 4M, flat | https://subq.ai/pricing ; https://docs.subq.ai/using-the-api/models/ (Preview, "Free") |
| gpt-6.3-astra (flagship) | $8 ($16 >272k) | $0.40 | $40 ($60 >272k) | 922k input | https://developers.openai.com/api/docs/pricing ; /api/docs/models/gpt-6.3-astra |
| gpt-6.2-sol | $2 ($4 >272k) | $0.10 | $10 ($15 >272k) | 922k input, 128k output | https://developers.openai.com/api/docs/models/gpt-6.2-sol |
| gpt-6-luna (low tier) | $0.10 ($0.20 >272k) | $0.01 | $0.50 ($0.75 >272k) | 922k assumed | https://developers.openai.com/api/docs/models/gpt-6-luna |
| claude-opus-5-5 | $4 | $0.20 hit; $5 / $8 write | $20 | 1M, flat | https://platform.claude.com/docs/en/about-claude/pricing |
| claude-sonnet-5-5 | $2 | $0.10 hit; $2.50 / $4 write | $10 | 1M, flat | same; caching: https://platform.claude.com/docs/en/build-with-claude/prompt-caching |
| grok-4.7 (flagship) | $2 ($4 ≥200k) | $0.50 ($1) | $6 ($12) | 500k | https://x.ai/docs/developers/pricing (updated Dec 8, 2026) |
| grok-4.3 | $1.25 ($2.50 ≥200k) | $0.20 ($0.40) | $2.50 ($5) | 1M | same |
| text-embedding-3-small / -large | $0.02 / $0.13 | — | — | — | https://developers.openai.com/api/docs/models/text-embedding-3-small |

OpenAI caching: https://developers.openai.com/api/docs/guides/prompt-caching. xAI caching:
https://x.ai/docs/developers/advanced-api-usage/prompt-caching. "SXSI" is xAI: its docs are now branded "SpaceXSI Docs".
xAI lists no public "fast" Grok API model (Grok 4.7 Fast is Grok Build only). Machine-readable prices are in
`tools/cost/prices.json`.

## Live results (MEASURED)

Sent 2026-12-13 (America/Denver morning) with `tools/rerun/provider_rerun.py`. The prompts are byte-identical to SubQ's Dec 12
retrieval cells, graded with the same graders. Costs are MEASURED: xAI's billed `cost_in_usd_ticks`, and OpenAI usage ×
list price, including the 1.25x cache-write rate the API reported on every cold call. Full per-cell table:
[cost-live.md](cost-live.md). Models: OpenAI GPT-6 Luna (all 24 cells) and GPT-6.2 Sol (32k and 128k, plus A1 512k);
xAI Grok 4.7 (32k and 128k) and Grok 4.3 (512k, because Grok 4.7's 500k window can't hold the 512k cells).

| Model | Cell | Tests run | Avg $ per question (measured) | Avg score, this model | Savant on the same tests |
|---|---|---|---|---|---|
| gpt-6-luna | A1 128k | 4 (c3, inv, s1, s2) | $0.029 | 73% | 74% |
| gpt-6-luna | A1 32k | 4 (c3, inv, s1, s2) | $0.013 | 51% | 54% |
| gpt-6-luna | A1 512k | 4 (c3, inv, s1, s2) | $0.142 | 84% | 88% |
| gpt-6-luna | H 128k | 4 (c3, inv, s1, s2) | $0.029 | 47% | 52% |
| gpt-6-luna | H 32k | 4 (c3, inv, s1, s2) | $0.014 | 28% | 47% |
| gpt-6-luna | H 512k | 4 (c3, inv, s1, s2) | $0.146 | 64% | 84% |
| gpt-6.2-sol | A1 128k | 4 (c3, inv, s1, s2) | $0.528 | 64% | 74% |
| gpt-6.2-sol | A1 32k | 4 (c3, inv, s1, s2) | $0.265 | 52% | 54% |
| gpt-6.2-sol | A1 512k | 4 (c3, inv, s1, s2) | $2.936 | 97% | 86% |
| gpt-6.2-sol | H 128k | 4 (c3, inv, s1, s2) | $0.568 | 68% | 52% |
| gpt-6.2-sol | H 32k | 4 (c3, inv, s1, s2) | $0.317 | 49% | 47% |
| grok-4.3 | A1 512k | 4 (c3, inv, s1, s2) | $1.229 | 27% | 86% |
| grok-4.3 | H 512k | 4 (c3, inv, s1, s2) | $0.922 | 32% | 84% |
| grok-4.7 | A1 128k | 4 (c3, inv, s1, s2) | $0.775 | 81% | 74% |
| grok-4.7 | A1 32k | 4 (c3, inv, s1, s2) | $0.611 | 58% | 54% |
| grok-4.7 | H 128k | 4 (c3, inv, s1, s2) | $0.706 | 50% | 52% |
| grok-4.7 | H 32k | 4 (c3, inv, s1, s2) | $0.532 | 40% | 47% |

Scores are the mean of score/key size over the tests in the row. For the checker, a `*` in [cost-live.md](cost-live.md) means
the generated checker crashed on some inputs; no repair call was made for other providers.

**Final spend (MEASURED, including the repeat calls used as cache probes):** OpenAI $20.79 at list price (GPT-6 Luna $1.52 +
GPT-6.2 Sol $19.27). xAI $19.76 billed (Grok 4.3 $8.83 + Grok 4.7 $10.93). Both are under the $25 per-provider cap. The
four one-line smoke tests are not in these totals (well under $0.01). The harness's four stopped in-flight calls from the
first launch may also have been billed; that is not visible here.

**Grok 4.3 inventory H 512k:** the answer arrived (293 KB) but was cut off mid-string, so the JSON does not parse. The API
returned no usage block and no finish reason. It is counted as a 0, and whether xAI billed it is unknown. Even with a
perfect inventory score this cell could only lift Grok 4.3 H 512k from 32% to about 57%, still far below Savant's 84%.

**Per-cell scores for the groups that finished last:**

| Model | Cell | Inventory (of 22) | S1 (of 8) | S2 (of 5) | Checker c3 (of 19) | Avg $ per question |
|---|---|---|---|---|---|---|
| GPT-6.2 Sol | A1 512k | 22 | 8 | 5 | 17.0 | $2.936 |
| SubQ Savant | A1 512k | 21 | 7 | 4 | 15.5 | $0.075 (list) |
| Grok 4.7 | H 128k | 5 | 7 | 2 | 11.5 | $0.706 |
| SubQ Savant | H 128k | 6 | 7 | 2 | failed (stream dropped) | $0.034 (list) |
| Grok 4.7 | A1 128k | 17 | 8 | 4 | 13.0 | $0.775 |
| SubQ Savant | A1 128k | 17 | 7 | 4 | 10.0 | $0.040 (list) |

**Caching, MEASURED.** The same request sent again a few minutes later:

| Model | Cell | Cached on repeat | First call $ | Repeat $ |
|---|---|---|---|---|
| GPT-6 Luna | inventory A1 512k | 477,085 of 477,088 | $0.136 | $0.025 |
| GPT-6.2 Sol | inventory A1 128k | 120,336 of 120,339 | $0.576 | $0.252 (output-dominated) |
| GPT-6.2 Sol | inventory A1 512k | 477,085 of 477,088 | $2.827 | $0.562 |
| Grok 4.3 | inventory A1 512k | 470,016 of 470,085 (~10 min after the first call) | $1.198 | $0.223 |
| Grok 4.7 | inventory A1 128k | 115,840 of 122,979 (~9 min after the first call) | $0.563 | $0.434 |

OpenAI reported `cache_write_tokens` equal to the prompt on every cold call, so the 1.25x write charge is real and automatic.
Two Luna cells (S1 and S2 at 32k) show cache hits on their first logged call. An earlier, stopped launch of the harness had
already sent the same prompts. Grok's first calls show a small fixed cached prefix (128 or 1,152 tokens), probably xAI's
own system prompt.

**What the live runs say about "can a cheaper model do as well with RAG?"**
- **GPT-6 Luna: nearly, and cheaper than SubQ full context but not cheaper than SubQ RAG.** With planned retrieval (A1) it
  scored within a few points of Savant at every budget. Without planning (H) it fell further behind.
- **GPT-6.2 Sol at A1 512k: better quality than Savant full context (97% vs. 85%), at about 8x the cost.** At 32k and 128k it
  was close to Savant at 10–20x the price.
- **Grok 4.7 at 32k and 128k:** at or somewhat above Savant's level on the same cells, at $0.53–$0.78 a question.
- **Grok 4.3 at 512k: no.** It averaged 27–32%. It wrote very short answers (2–8k output tokens vs. Savant's 20–90k), and its
  generated checkers ran but flagged nothing (0 of 19).

## Reproduce

```
python tools/cost/cells.py                         # per-cell tokens + list-price cost (all models)
python tools/cost/scenarios.py                     # scenario matrix -> docs/cost-tables.md
python tools/rerun/provider_rerun.py estimate      # live-test estimate, no calls
OPENAI_API_KEY=... python tools/rerun/provider_rerun.py run openai --cap 24   # keys from env only
XAI_API_KEY=...    python tools/rerun/provider_rerun.py run xai --cap 24
python tools/rerun/provider_rerun.py grade && python tools/cost/live_table.py
```
