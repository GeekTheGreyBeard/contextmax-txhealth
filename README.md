# Texas Hospital District Reg Cross-Walk (working title)

> **Research tool, not legal advice. Makes no compliance or certification claim.** See [DISCLAIMER.md](DISCLAIMER.md).
> Status: **Draft. Not published yet.**

Powered by SubQ Savant (long-context model, `subq-savant-1.4`). *(Final attribution wording to be confirmed.)*

## What it does

Give it one document from a Texas hospital district: a policy, a vendor contract, or a technology rollout plan. It returns a **cited cross-walk**:

- which rules apply, across four layers of law;
- where federal and Texas rules **overlap**, where Texas is **stricter or different**, and where they **conflict**;
- applicability traps (for example, a definition that includes or *excludes* hospital districts);
- exact citations with short verbatim quotes, plus what the document gets right;
- a clear label for anything **proposed-not-final** or **final-but-not-yet-effective**.

## Why this needs a long context (and not chunk-and-retrieve)

The useful answers live in the *connections between* documents, not in any one passage:

- A federal HIPAA provision, a Texas statute that is stricter, and a definition in a *third* statute that decides whether the district is even covered can sit hundreds of thousands of tokens apart.
- Some rules exist in several versions (current eCFR text, a newly published final rule that is not yet in the eCFR, and an older proposed rule). The model has to see them together to say which one controls.
- Enabling acts for individual districts modify what the general hospital-district chapters and the Public Information and Open Meetings Acts mean for that district.

The whole corpus (about **2.1M tokens, estimated**; see [corpus/MANIFEST.md](corpus/MANIFEST.md)) is placed in **one request** together with the user's document. Savant's documented window is 4M tokens shared between input and output, so the corpus fits with room for the answer. No embeddings, no retrieval step, no chunking.

## Corpus layers (public, official sources only)

1. **Federal:** HIPAA (45 CFR 160/164), 42 CFR Part 2, ASTP/ONC health IT rules (45 CFR 170/171) and the HTI-1 through HTI-5 rulemakings, CMS-0057-F, hospital conditions of participation, and the November 2026 HIPAA Privacy Rule final rule that is not yet in the eCFR.
2. **Texas privacy and AI in health care:** Health & Safety Code ch. 181 and 183 (SB 1188), TRAIGA (HB 149, Bus. & Com. Code ch. 551–554), Ins. Code ch. 4201 (SB 815), Gov't Code ch. 2054 AI provisions for local governments, breach notice, Texas Medical Board record rules, and related enforcement material.
3. **Texas hospital district law:** hospital district chapters, the Public Information Act, the Open Meetings Act, local-government records laws, and the enabling acts for two example districts.
4. **District public material:** the districts' own public pages are **linked, not reproduced** — see [docs/district-links.md](docs/district-links.md). Local copies (`corpus/L4-*`) are gitignored and are not used for the published demo.

Every file carries its citation, official URL, retrieval date and status. See the manifest.

## Layout

```
corpus/          one file per public-law source (layers 1-3), plus MANIFEST.md and manifest.json
samples/         ONE fictional demo document + demo-output/ (the cross-walk Savant produced for it)
src/             prompt.py (builds the single request), savant.py (streaming client), analyze.py (run),
                 verify.py (mechanical quote check), render.py (Markdown), build_prompt.py (offline dry run),
                 smoke.py (tiny auth/endpoint check)
tools/           fetch_corpus.py (download layers 1-3 from official URLs), build_corpus.py, count_tokens.py,
                 grade_demo.py (rough grader for the demo vs. the answer key)
docs/            district-links.md, maintainer-notes.md (verification log + answer key for the demo)
```

## How Savant is used

One document in, one request out. No retrieval, no chunking, no embeddings, no multi-step agent loop.

1. `src/prompt.py` concatenates the instructions, **every corpus source** (each wrapped in
   `<SOURCE id="..." citation="..." status="...">` with a stable id = file name), and the user's document.
   That is about 2.1M tokens (tiktoken estimate; the API reported 2,090,805 input tokens).
2. `src/savant.py` sends it as **one streaming Chat Completions request** to `https://api.subq.ai/v1/chat/completions`
   with `model: "subq-savant-1.4"`, `response_format` = a strict JSON Schema (`src/prompt.py: SCHEMA`), and
   `reasoning_effort: "high"`. Streaming keeps the connection alive while the model reads the whole corpus;
   a stream that ends before `data: [DONE]` is treated as failed, as the docs require.
3. The model returns: applicable rules (with applies yes/no/unclear and final/proposed status), findings
   classified as conflict / Texas-stricter / gap / overlap / consistent / applicability question, each with
   federal and Texas citations (source id + section + a verbatim quote), items for attorney review, what the
   corpus does not answer, and the disclaimer.
4. `src/verify.py` checks **every quote against the cited corpus file** (and every "plan says" quote against
   the document) and marks it verbatim / near-verbatim / not found. `src/render.py` writes the Markdown.

```
export SUBQ_CONTEST_API_KEY=...          # read from the environment only; never printed, logged, or saved
python src/smoke.py                      # ~150-token check of auth + endpoint
python src/analyze.py samples/fictional-hospital-district-ai-scribe-rollout-plan.md --out out-local/run1
python tools/grade_demo.py out-local/run1/result.json
```

### Demo run (fictional plan, one request)

| | |
|---|---|
| Input / output tokens | 2,090,805 in; 46,430 out (30,002 reasoning) |
| Time | 813 s total (first token at 611 s while the model reads the corpus) |
| Output | [samples/demo-output/result.md](samples/demo-output/result.md) (+ `result.json`, `stats.json`) |
| Answer key | 10 of 10 deliberate Texas gaps caught, plus the de-identification item, and the TRAIGA "hospital districts are not a governmental entity" trap flagged for counsel |
| Citations | 97 of 100 quotes verbatim in the cited corpus file, 2 near-verbatim, 1 right quote under the wrong source id |

Details and per-gap table: [docs/demo-grading.md](docs/demo-grading.md). The corpus is law only; the model is told to
use nothing else. This is a research aid, not legal advice.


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
