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
