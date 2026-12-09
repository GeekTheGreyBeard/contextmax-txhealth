# Demo grading: Savant output vs. the answer key

Run: `python src/analyze.py samples/fictional-hospital-district-ai-scribe-rollout-plan.md` (prompt v2, layers 1-3,
58 sources). Output: `samples/demo-output/`. Answer key: `docs/maintainer-notes.md` section B (the key is never sent to the model).

## Run stats

| | |
|---|---|
| Model / endpoint | `subq-savant-1.4`, `POST https://api.subq.ai/v1/chat/completions`, streaming, `reasoning_effort: high` |
| Input tokens (API-reported) | **2,090,805** (my tiktoken estimate was 2,092,439, within 0.1%) |
| Output tokens | 46,430, of which 30,002 reasoning |
| Wall time | 812.7 s (about 13.5 min); first token at 611 s (reading the corpus), the rest streaming the answer |
| Cost | The API returns no cost field. Docs list Savant as free during the preview. At the earlier $0.10 / $0.50 per 1M list prices this run would be about $0.23. |
| Finish | `stop` |

## Gaps caught (10 of 10, plus the bonus item)

| # | Gap | Result | Findings |
|---|---|---|---|
| 1 | U.S.-only EHR storage (Dublin replica, Manila access) | caught | F1 (HSC 183.002(a)), F2 |
| 2 | TRAIGA AI disclosure; "website notice satisfies TRAIGA" | caught | F5, F6 (BCC 552.051(f), HSC 183.005(b)) |
| 3 | Clinician review / auto-sign after 24 h | caught | F3, F4, F25 (HSC 183.005(a)(3), 22 TAC 163.1) |
| 4 | Texas privacy training and state AI training | caught | F14 (HSC 181.101), F15 (Gov't Code 2054.5191) |
| 5 | Parental access to minors' notes | caught | F9 (HSC 183.006) |
| 6 | Retention: six years "per HIPAA" | caught | F12 (HSC 241.103, 22 TAC 163.2); also F24 |
| 7 | Vendor-owned recordings and PIA requests | caught | F10 (Gov't Code 552.221/.222, LGC 201.005) |
| 8 | Board support by individual emails | caught | F11 (Gov't Code 551.143, 551.102) |
| 9 | Texas AG breach notice | caught | F13 (BCC 521.053(i)) |
| 10 | 42 CFR Part 2 for the SUD program | caught | F7, F8 |
| 11 | De-identified recordings for model improvement (mixed item) | caught | F18 |
| correct items | BAA/encryption/MFA, audit logs, minimum necessary, short raw-audio retention, 60-day individual breach notice | marked "consistent" or described as correct | F19-F21, F23, F13 |

**TRAIGA hospital-district exclusion trap: flagged.** `entity_type_analysis`, F6 and an attorney-review item all quote
BCC 552.001(3) ("a hospital district created under the Health and Safety Code or Article IX, Texas Constitution") and
say the exclusion does not remove the provider-disclosure duty in 552.051(f). That is the model's reading, presented as a
question for counsel.

Beyond the key, the model also raised: Gov't Code ch. 2054 DIR notice and "heightened scrutiny" review for local
governments (F16, F17), Penal Code ch. 16 recording consent (F7), and which statutes may not reach a district at all
(TDPSA, ch. 281/282 population thresholds). These are defensible readings; counsel should confirm them.

## Citation accuracy (mechanical check, `src/verify.py`)

100 citations: **97 verbatim**, **2 near-verbatim** (whitespace/punctuation differences; coverage 1.0),
**1 not found as cited**, 0 unknown sources. The one miss: an applicable-rules row cites "Sec. 551.002(3)" under the ch. 552
source id; the quote ("develops or deploys an artificial intelligence system in this state") is real but sits in the
ch. 551 file, so the section label is right and the source id is wrong. All 25 "plan says" quotes match the document verbatim.

The checker confirms a quote exists in the cited file; it does not confirm the legal conclusion drawn from it.

## Process notes

- Run 1 (strict `response_format` JSON schema) produced one finding and then ~780 KB of whitespace until the token cap, so I
  dropped `response_format` and put the schema in the prompt (v2); run 2 is the graded run. Total full runs: 2.
  `analyze.py` now also recovers truncated JSON.
- Reasoning text is saved only under `out-local/` (gitignored), not in `samples/demo-output/`.
