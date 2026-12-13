# Texas Hospital District Reg Cross-Walk (working title)

> **Research tool, not legal advice. Makes no compliance or certification claim.** See [DISCLAIMER.md](DISCLAIMER.md).
> Status: **Entry for the SubQ Savant contest (#BuiltWithSavant).** Public law and fictional or synthetic documents only; no patient data.

Powered by SubQ

**How Savant was used, in short.** `subq-savant-1.4` (SubQ Savant) reads the whole 83-source, ~3.5M-token corpus plus one
document in a **single request** and returns the cited cross-walk. Savant also planned the search queries for the retrieval
baselines, wrote the standalone policy checker from the full corpus, and reviewed and drafted parts of this project.
Details, with every call logged: [How Savant is used](#how-savant-is-used) and [docs/savant-contributions.md](docs/savant-contributions.md).

## What it does

Give it one document from a Texas hospital district: a policy, a vendor contract, or a technology rollout plan. It returns a **cited cross-walk**:

- which rules apply, across four layers of law;
- where federal and Texas rules **overlap**, where Texas is **stricter or different**, and where they **conflict**;
- applicability traps (for example, a definition that includes or *excludes* hospital districts);
- exact citations with short verbatim quotes, plus what the document gets right;
- a clear label for anything **proposed-not-final** or **final-but-not-yet-effective**.

Every quote is then checked mechanically against the cited corpus file, so a reader can see at a glance which citations
are word for word, which are close, and which were not found.

## Why a long context

The useful answers live in the *connections between* documents, not in any one passage:

- A federal HIPAA provision, a Texas statute that is stricter, and a definition in a *third* statute that decides whether the district is even covered can sit hundreds of thousands of tokens apart.
- Some rules exist in several versions (current eCFR text, a newly published final rule that is not yet in the eCFR, an older proposed rule, a rule a court vacated). The model has to see them together to say which one controls.
- Enabling acts for individual districts modify what the general hospital-district chapters and the Public Information and Open Meetings Acts mean for that district.

The whole corpus, **83 public-law sources and about 3.5M tokens** (the API counted 3,499,323 prompt tokens per request;
see [corpus/MANIFEST.md](corpus/MANIFEST.md)), goes into **one request** together with the user's document. Savant's
documented window is 4M tokens shared between input and output, so it fits with room for a ~120k-token answer.
No embeddings, no retrieval step, no chunking. (`CONTEXTMAX_CORPUS=base` selects the earlier 2.09M-token set of 58 sources.)

## Corpus layers (public, official sources only)

1. **Federal:** HIPAA (45 CFR 160/164), 42 CFR Part 2, ASTP/ONC health IT rules (45 CFR 170/171) and the HTI-1 through HTI-5 rulemakings, CMS-0057-F, hospital conditions of participation, the November 2026 HIPAA Privacy Rule final rule that is not yet in the eCFR, and (added for the 3.5M corpus) the full hospital, CAH, provider-agreement and Promoting Interoperability parts of 42 CFR, the HIPAA Omnibus and 2024 Part 2 preambles, Section 1557 and 45 CFR Part 92, the ADA Title II web rule and its 2026 compliance-date extensions, 45 CFR Part 162, the FTC Health Breach Notification Rule, and the 2024 reproductive-health privacy rule that a court vacated (a status trap).
2. **Texas privacy and AI in health care:** Health & Safety Code ch. 181 and 183 (SB 1188), TRAIGA (HB 149, Bus. & Com. Code ch. 551–554), Ins. Code ch. 4201 (SB 815), Gov't Code ch. 2054 AI provisions for local governments, breach notice, Texas Medical Board record rules, and related enforcement material; for the 3.5M corpus also minor consent (Fam. Code ch. 32), telehealth (Occ. Code ch. 111), medical peer review, mental-health patient rights and communicable-disease reporting.
3. **Texas hospital district law:** hospital district chapters, the Public Information Act, the Open Meetings Act, local-government records laws, and the enabling acts for two example districts; for the 3.5M corpus also contracting rules (Gov't Code ch. 2252, Loc. Gov't Code ch. 262) and the TSLAC records retention schedules for hospitals and for records common to all local governments.
4. **District public material:** the districts' own public pages are **linked, not reproduced** — see [docs/district-links.md](docs/district-links.md). Local copies (`corpus/L4-*`) are gitignored and are not used for the published demo.

Every file carries its citation, official URL, retrieval date and status. See the manifest.

## The honest result

We tested full context against two retrieval setups that use the same model, prompt, output format and quote checker:
**H**, a hybrid retriever (BGE-M3 + BM25, rank fusion, bge-reranker-v2-m3), and **A1**, the same retriever with
search queries that Savant plans first from the corpus table of contents. Retrieval got 32k, 128k or 512k tokens of excerpts.

- **At realistic retrieval budgets (32k and 128k), full context wins every policy-review test and the corpus-wide inventory**,
  and it needs no retrieval stack at all. On the what-if tests the results were close at every budget.
  What retrieval misses is mostly Texas rules the document never names (U.S.-only EHR storage, the 48-hour cyber-incident
  report, the cybersecurity-training statute).
- **A strong hybrid retriever with Savant-planned queries at 512k (about a seventh of the corpus) ties it.** We say this
  up front rather than claim full context beats every RAG setup.
- **Citations hold up:** 97-100% of quotes are verbatim in the cited source as emitted, and no run in any test presented a
  proposed or vacated rule as current law.
- **Weak spots:** accuracy fell about 6 points of 69 when the corpus grew from 2.09M to 3.5M tokens; the model writes about
  22-28 findings per request whatever the document's size (so send one chapter or policy per request); a 3.5M-token
  request takes about 12-27 minutes and the rate limits allow one at a time.

| Test (frozen answer key, written before any model output) | Full context | A1 512k | H 512k | A1 128k | H 128k | A1 32k | H 32k |
|---|---|---|---|---|---|---|---|
| [Ten fictional policies](docs/multipolicy-evaluation.md), 2.09M corpus, points of 69 | **64.5** | 63 | 59 | 55.5 | 46.5 | 44 | 37 |
| [Same policies as ten manual chapters](docs/chapter-evaluation.md), 3.5M corpus, points of 69 | 58.5 | **59.5** | 55 | 52.5 | 44.5 | 39.5 | 29.5 |
| [Three combined manuals](docs/large-corpus-evaluation.md), 3.5M corpus, attributed, points of 69 | **38.5** | 35 | 30.5 | 31 | 29.5 | 25.5 | 20 |
| [Corpus-wide deadline inventory](docs/inventory-evaluation.md) (no document; 49 deadlines) | **39** (both runs) | **39** | 34 | 30 | 24 | 19 | 5 |
| [What-if: proposed Security Rule adopted](docs/change-impact-evaluation.md) (37 affected spots) | **16** and 15 | 11 | 14 | 12 | 13 | **16** | 12 |
| [What-if: 2026 Privacy Rule in effect](docs/change-impact-evaluation.md) (19 affected spots) | 9 and 7 | **10** | **10** | 6 | 8 | 7 | 6 |

Run-to-run noise is about a point per policy, so differences of a point or two are not meaningful. The full write-up of
strengths and weaknesses, with vendor claims kept separate from our measurements, is
[docs/model-strengths-weaknesses.md](docs/model-strengths-weaknesses.md).

Other tests:

- **[First two hand-graded documents](docs/baseline-comparison.md)** (2.09M corpus): full context caught 10/10 planted gaps
  in a fictional AI-scribe plan and 8/8 core items in a records/telehealth policy, against 7/10 and 4/8 for the best BM25 setup at 128k.
  Grading: [docs/demo-grading.md](docs/demo-grading.md), [docs/second-document-grading.md](docs/second-document-grading.md).
- **[Savant writes a policy checker](docs/checker-evaluation.md).** Given the whole 3.5M corpus and *no policy text*, Savant
  wrote a standalone Python checker (about 2,700 lines, standard library only, every rule backed by a verbatim quote) that
  runs offline in under a second per policy. Neither full-context checker ran as generated; after one self-repair round
  the best one scored 55/69 (80%) on the ten policies with 925 of 928 citations verbatim, ahead of every retrieval-built checker.
- **[Change-impact what-ifs](docs/change-impact-evaluation.md):** all 16 runs labelled the pending rule's real status correctly
  and kept the scenario hypothetical. No setup found more than about half the affected spots, and only 7 of 16 code patches applied and ran.

The ten policies, three manuals and ten chapters are fictional district documents built on commercially licensed
templates, so they are **not in this repository**; the docs describe them by topic only. Each evaluation doc records the
answer-key hash. Some specs and test harnesses were lost in a box restore before they were published; see
[docs/recovery-notes.md](docs/recovery-notes.md).

## How Savant is used

`subq-savant-1.4` does the core work and several supporting jobs. Every call, its token counts and whether its output was
used as-is or edited is logged in [docs/savant-contributions.md](docs/savant-contributions.md).

**1. The cross-walk (the product).** One document in, one request out:

1. `src/prompt.py` concatenates the instructions, **every corpus source** (each wrapped in
   `<SOURCE id="..." citation="..." status="...">` with a stable id = file name), and the user's document.
2. `src/savant.py` sends it as **one streaming Chat Completions request** to `https://api.subq.ai/v1/chat/completions`
   with `model: "subq-savant-1.4"` and `reasoning_effort: "high"`. The output JSON schema is given in the prompt
   (`src/prompt.py: SCHEMA`); strict `response_format` is optional (`--schema`), because in our first run it produced
   whitespace instead of JSON. A stream that ends before `data: [DONE]` is treated as failed, as the docs require.
3. The model returns applicable rules (applies yes/no/unclear, final/proposed status), findings classified as conflict /
   Texas-stricter / gap / overlap / consistent / applicability question, each with federal and Texas citations (source id +
   section + verbatim quote), items for attorney review, what the corpus does not answer, and the disclaimer.
4. `src/verify.py` checks **every quote against the cited corpus file** (and every "document says" quote against the
   document) and marks it verbatim / near-verbatim / not found. `src/render.py` writes Markdown. Model output is never edited by hand.

**2. Query planner for the retrieval baselines (A1).** Savant reads the document and the corpus table of contents and writes
the searches; this made the retrieval baseline much stronger (+4.5 to +10 points of 69 over paragraph queries), which is
what makes the comparison fair.

**3. Code generation.** Savant wrote the standalone policy checker from the whole corpus (above), and repaired it once from its own error output.

**4. Reviewer and first drafts.** Savant reviewed the retrieval baseline, the quote checker and the video script (its fixes
are marked in the code), and wrote first drafts of the README results section and the entry post, which I then edited.

```
export SUBQ_CONTEST_API_KEY=...          # read from the environment only; never printed, logged, or saved
python src/smoke.py                      # ~150-token check of auth + endpoint
python src/analyze.py samples/fictional-hospital-district-ai-scribe-rollout-plan.md --out out-local/run1
python tools/grade_demo.py out-local/run1/result.json
```

### 2026-12-12 rerun
After a box restore the specs, keys and the original checker were lost. The tests were re-specified and frozen before
any output (`docs/checker-test-spec.md`, `docs/checker-test-spec-c3.md`, `docs/inventory-spec.md`,
`docs/change-impact-spec.md`) and rerun on synthetic policies, full context only. Smaller, easier keys than Dec 10, so these
are not like-for-like and not an improvement claim.

| Test | Dec 10 | Dec 12 |
|---|---|---|
| Inventory (full context) | 39/49 clocks | 22/22 on the new key, 52/52 citations verbatim |
| Change-impact S1 / S2 | 16/37 and 9/19 | 7/8 and 4/5; generated checker patches still do not apply cleanly |
| Checker c2 (Savant-written, offline) | 80% on the licensed-template set | 7.0/19 on the synthetic set |
| Checker c3 (adds records type, source-id table, quote per finding) | not run | **13.5/19**, control 6.0/19, 1 of 128 findings without a quote, 0 wrong source ids, 13 of 459 quotes not found in their source; needed one repair round; the key was not blind for c3 |

**Retrieval rerun (Dec 12, Greydesk GPU):** with the same keys, hybrid retrieval found 2-6 of 22 inventory clocks at 32k-128k (Savant-planned A1: 9-17) vs 22 for full context; at 512k A1 found 21. Checkers written from a 512k retrieved slice scored 16.0 (H) and 15.5 (A1) vs 13.5 for full context, with higher control scores too. Full table and caveats: `docs/baseline-comparison.md`. Demo video: `demo/demo-v4.mp4`.

**Cost (Dec 13):** only SubQ fits the 3.5M corpus. Cold full context costs about $0.38 a question at list price (warm cache: about $0.06); SubQ RAG at 512k costs $0.075. On the same retrieved prompts, measured live, GPT-6 Luna scored 84% vs Savant's 88% for $0.14; GPT-6.2 Sol at 512k scored 97% vs Savant full context's 85%, but for $2.94; Grok 4.3 scored 27-32% for $1.2. Cached vs. uncached, batch, long-context tiers, retries, index cost and monthly volume: `docs/cost-comparison.md`.

#### Pipeline and results at a glance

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

![Inventory recall by retrieval budget: full context 22 of 22; A1 9/17/21; H 2/6/17](docs/img/inventory-recall.png)

![Cost vs. score per question](docs/img/cost-vs-score.png)

![Monthly cost by volume](docs/img/monthly-cost.png)

Charts are drawn from committed results by `tools/charts/make_charts.py` (no model calls). SubQ costs are list price
(the runs were free); OpenAI and xAI costs and scores were measured live on Dec 13; Anthropic is an estimate only.


The app's checker mode defaults to c3. Details: `docs/checker-evaluation.md`, `docs/inventory-evaluation.md`,
`docs/change-impact-evaluation.md`; raw outputs in `runs/2026-12-12/`.

## Local demo app

`app/demo_app.py` is a small web page that runs only on your own machine (standard library only, bound to 127.0.0.1).
Pick a fictional document or paste one, then choose how to get the cross-walk:

- **Saved Savant answer (offline).** The two fictional samples ship with their full-context and retrieval-baseline answers,
  so the demo works with no key and no network. The quote check runs fresh against `corpus/` every time.
- **Savant-written checker (offline).** Runs a checker Savant wrote, in a temp dir with no network access, and checks its
  quotes. The checker code is not in this repository; set `CONTEXTMAX_CHECKER=/path/to/checker.py` to enable it.
- **Live full-context request.** Sends the document with the whole corpus to Savant (about 3.5M input tokens, 15-30 minutes).
  Needs `SUBQ_CONTEST_API_KEY` and a confirmation tick; the answer is cached under `out-local/app-runs/` for offline viewing.

```
python app/demo_app.py serve             # then open http://127.0.0.1:8765
python app/demo_app.py run samples/fictional-hospital-district-ai-scribe-rollout-plan.md --mode saved --html out-local/xwalk.html
```

Screenshots: [docs/app-screenshots/](docs/app-screenshots/). The saved sample answers were produced on the earlier
2.09M-token corpus; their quotes still check against today's corpus, which contains those sources unchanged.

## Demo video

[demo/demo-v3.mp4](demo/demo-v3.mp4) (92 s, 1920x1080, no audio) is rendered by `demo/make_video_v3.py` with no network and no
keys. It opens on the 3.5M-token corpus, replays the first demo run (a fictional AI-scribe plan on the earlier 2.09M-token
core, from `demo/video_data.json`), and closes with the 3.5M-token results table above. Earlier cuts: `demo/demo-v2.mp4`
(the first demo with a 1.7-second near-black stretch removed) and `demo/demo.mp4` (original). Fictional documents only; no keys shown.

## Layout

```
app/             demo_app.py (local demo app)
corpus/          one file per public-law source (layers 1-3), plus MANIFEST.md and manifest.json
samples/         two fictional demo documents + demo-output/ (the cross-walks the model produced, full-context and baseline)
src/             prompt.py (builds the single request), savant.py (streaming client), analyze.py (run),
                 verify.py (mechanical quote check), render.py (Markdown), retrieval.py / strong_retrieval.py (baselines),
                 build_prompt.py (offline dry run), smoke.py (tiny auth/endpoint check)
tools/           corpus fetch/build, token counts, graders, query planning, checker/run_checker.py (sandboxed checker runner)
docs/            every evaluation and its grading notes, savant-contributions.md, district-links.md, recovery-notes.md
demo/            demo video and the script that renders it
```

## Rebuilding the corpus

```
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python tools/fetch_corpus.py     # layers 1-3 from eCFR, Federal Register, Texas Legislature, TDI, OAG, LII
.venv/bin/python tools/build_corpus.py     # writes corpus/ + MANIFEST.md
```

eCFR text is pinned to 2026-12-07 (`--ecfr-date`). In testing, the fetcher reproduced the raw inputs used for this corpus
byte-for-byte except the Texas OAG press-release page, whose HTML wrapper changes between requests.

## Token counts

All token counts in this repo are **estimates** from `tiktoken` `cl100k_base`. Savant's own tokenizer will differ.

## License

MIT for code and original documentation (see [LICENSE](LICENSE)). The text under `corpus/` reproduces public government texts and stays subject to its sources' terms.

### Demo video v5 (2026-12-13)
[demo/demo-v5.mp4](demo/demo-v5.mp4) (about 6 min 56 s, 1920x1080, no audio) is rendered by `demo/make_video_v5.py`.
It answers the review of v4: every slide is held after it finishes building (at least 4 s, about 1 s per 3.5 words,
at least 10 s for tables), and the 3.5M-token corpus (83 sources, 3,498,210 tokens) is the only corpus shown. The scenes
that replayed the first demo run on the earlier 58-source, 2.09M-token set (the run, comparison and Dec 10 results scenes)
are replaced by a "One request" scene from the Dec 12 full-context inventory run on the 3.5M corpus, or dropped. The
cross-walk findings shown come from the saved first-demo answer for the fictional AI-scribe plan; that run used the
earlier 58-source set, and the slides do not state a corpus size.

### Narrated videos (2026-12-13, with voice-over)
Rodney asked for voice-over so viewers read less. Both videos below are rendered by `demo/make_video_narrated.py`
(`x` or `v6`): slides carry short headlines, numbers and charts, and a narrator carries the explanation. The narration is
an ElevenLabs stock voice (Brian, `eleven_v4`; stock voice, not a clone), script in
`demo/narration/script.json`, clips in `demo/narration/*.mp3`. Each slide lasts its clip plus a short pause; the audio is
normalized to -16 LUFS and muxed as AAC (48 kHz stereo). Charts come from `tools/charts/make_charts.py` (no model calls).

- **X cut:** [demo/demo-x.mp4](demo/demo-x.mp4), 2:19 (139.4 s), 1920x1080 H.264 + AAC. Dec 12 runs on the 83-source,
  3.5M-token corpus only: title, the problem, the corpus, one full-context request (22/22 deadlines, quotes verified),
  HIPAA 30 days vs Texas 15 business days, inventory recall chart, cost vs. score chart, monthly cost chart, close.
- **Long demo v6:** [demo/demo-v6.mp4](demo/demo-v6.mp4), 4:18 (257.7 s). Adds the pipeline diagram, a second finding
  (Texas Cyber Command 48 hours; parent access to a minor's EHR), the checker scores, the cold vs. cached chart and a
  "when does full context win" summary.

The earlier silent cuts stay as history: [demo/demo-v5.mp4](demo/demo-v5.mp4) (unchanged). The previous silent X cut
(131 s) was replaced in place by the narrated one; it is still in git history.

### X cut, first silent version (2026-12-13, superseded by the narrated cut above)
The first `demo/demo-x.mp4` (131 s, 1920x1080, H.264 High, yuv420p, no audio, about 2.4 MB), rendered by
`demo/make_video_x.py`, was the first cut for the X post (still in git history; the script is kept). It uses only the Dec 12 runs on the 83-source, 3.5M-token corpus:
title, the problem, the corpus, one full-context request (the Dec 12 inventory run), one finding from that run's output
(HIPAA 30 days vs Texas 15 business days for electronic records; both quotes checked verbatim at render time), the Dec 12
full-context vs retrieval table, and the close. Same reading holds as v5. The long version [demo/demo-v5.mp4](demo/demo-v5.mp4)
is unchanged.
