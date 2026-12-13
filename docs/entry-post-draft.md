# Entry post draft (X): NOT POSTED

Status: draft only, refreshed 2026-12-10 with the 3.5M-token results. Rodney posts it himself after replacing
`[REPO_URL]` and attaching the demo video (`demo/demo-x.mp4`, the 2:19 narrated X cut (139.4 s, voice-over plus charts, cost findings included) made only from the Dec 12 runs on the 3.5M-token corpus; the long narrated version is `demo/demo-v6.mp4`, and `demo/demo-v5.mp4` stays in the repo). First draft by Savant
(`out-local/savant-tasks/readme-and-post/`, written for the early 2.09M result); edited by hand since.
No product tag: none of Rodney's product tags fits this project, and the short version has no room.

## Short version (one post; 277 characters with X counting the link as 23)

3.5M tokens of federal + Texas health law in one SubQ Savant request. Vs RAG at 32k-128k, full context led every policy review and a corpus-wide inventory. A tuned 512k RAG tied it. Quotes verified. [REPO_URL] @subquadratic #BuiltWithSavant #contest #GreyBeardLabs

## Thread version (4 posts, each under 280 with the link counted as 23; attach the video to post 1)

1/ Texas hospital districts answer to HIPAA, 42 CFR Part 2, ONC rules and a stack of Texas law HIPAA-only checks miss. I put all of it, 83 sources and ~3.5M tokens, in one SubQ Savant request with a fictional policy and asked for a cross-walk with checkable quotes. @subquadratic

2/ Vs the same model on hybrid retrieval: at 32k and 128k full context led every policy review and a corpus-wide deadline inventory; what-if tests were close. A strong retriever with Savant-planned queries at 512k (~1/7 of the corpus) tied it. Better I say it than you find it.

3/ 97-100% of quotes verbatim in the cited source, checked mechanically. No run passed off a proposed or vacated rule as current law. Savant also wrote a standalone checker from the whole corpus: 80% of my answer key after one self-repair, 925/928 quotes verbatim.

4/ Weak spots, measured: accuracy slipped ~6 pts going from 2.09M to 3.5M tokens, ~25 findings per request whatever the size, 12-27 min per run. Research aid, not legal advice. Code, evals and a local demo app: [REPO_URL] #BuiltWithSavant #contest #GreyBeardLabs

(Lengths: 279, 277, 264, 275 characters.)

## Fact check (every number in the posts)

- 3.5M tokens, 83 sources: API-reported prompt tokens 3,499,323 for a full-context request on the layers 1-3 corpus
  (`docs/checker-evaluation.md`, `docs/chapter-evaluation.md`); 83 files in layers 1-3 (`corpus/MANIFEST.md`).
- "Led every policy review at 32k-128k": ten policies 64.5 vs best 128k 55.5; chapters 58.5 vs 52.5; manuals (attributed)
  38.5 vs 31; first two documents 10/10 and 8/8 vs 7/10 and 4/8 (`README.md` table, `docs/model-strengths-weaknesses.md`).
- "Corpus-wide inventory": 39/49 (both runs) vs 30 (A1 128k), 24 (H 128k) (`docs/inventory-evaluation.md`).
- "What-if tests were close": `docs/change-impact-evaluation.md` (e.g. A1 32k 16/37 = full context 16/37; H 128k 8/19 vs full 9/19 and 7/19).
- "A tuned 512k retriever tied it": chapters A1 512k 59.5 vs full 58.5; inventory A1 512k 39/49 = full 39/49.
- "~1/7 of the corpus": 512k of ~3.5M.
- 97-100% of quotes verbatim: `docs/model-strengths-weaknesses.md` section 3.
- No proposed or vacated rule passed off as current law: same doc, summary table, and every change-impact and inventory run.
- Checker 80% after one self-repair, 925/928 verbatim: full-context repeat checker, 55/69 strict (`docs/checker-evaluation.md`).
- ~6 points lost going from 2.09M to 3.5M: 64.5 → 58.5 of 69 (`docs/model-strengths-weaknesses.md` section 1).
- ~25 findings per request: medians 22-27.5 (same doc, section 2). 12-27 min per run: same doc, summary table.

## Superseded (first draft, 2.09M corpus only)

The earlier draft quoted only the first demo: 2.09M tokens, 10/10 planted gaps vs 7/10 for BM25 at 128k, 8/8 vs 4/8 on a
second policy. Those numbers are still true (`docs/baseline-comparison.md`) but no longer the headline.
