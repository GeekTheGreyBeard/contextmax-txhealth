# Entry post draft (X): ready to post, NOT POSTED yet

Status: refreshed 2026-12-13 with the Dec 12 runs on the 83-source, 3.5M-token corpus and the Dec 13 cost comparison. Posted
from Rodney's X account after his approval, once `[REPO_URL]` is replaced with the public repo link
(https://github.com/GeekTheGreyBeard/contextmax-txhealth) and the demo video is attached
(`demo/demo-x.mp4`, the 2:19 narrated X cut, 139.4 s, made only from the Dec 12 runs; the long narrated version is
`demo/demo-v6.mp4`, and `demo/demo-v5.mp4` stays in the repo). First draft by Savant, edited by hand since.
No product tag: none of Rodney's product tags fits this project, and the short version has no room.

## Short version (one post; 279 characters with X counting the link as 23)

3.5M tokens of federal + Texas health law in one SubQ Savant request: all 22 deadlines found, quotes verified. ~38¢/question, ~6¢ cached. Tuned 512k RAG tied it for 8¢; GPT-6.2 Sol beat it at 8x cost. [REPO_URL] @subquadratic #BuiltWithSavant #contest #GreyBeardLabs

## Thread version (4 posts, each under 280 with the link counted as 23; attach the video to post 1)

1/ Texas hospital districts answer to HIPAA and to Texas law that HIPAA-only checks miss. I gave SubQ Savant all of it, 83 sources and ~3.5M tokens, in ONE request and asked for every compliance deadline, with quotes. It found all 22, and every quote checked out. @subquadratic

2/ Retrieval instead? Same model, hybrid retrieval at 32k-128k tokens of excerpts: 2-17 of the 22 deadlines (with Savant-planned queries, 9-17). At 512k, planned retrieval found 21. Full context won at small budgets; a tuned 512k RAG nearly tied it. Here's where it ties.

3/ Cost per question (SubQ at list price): full context ~38¢ cold, ~6¢ with the corpus cached. Planned 512k RAG on SubQ: ~8¢ for the same score (86% vs 85%). Only SubQ fits all 3.5M tokens. GPT-6 Luna: 14¢, 84%. GPT-6.2 Sol scored 97% but cost ~$2.94, about 8x.

4/ At 500 questions a month: SubQ $36-188 vs $730-6,350 for Grok 4.3, Sol or Astra at 512k. Research aid, not legal advice. Code, evals, demo app: [REPO_URL] #BuiltWithSavant #contest #GreyBeardLabs

(Lengths: 277, 271, 261, 211 characters.)

## Fact check (every number in the posts)

- **3.5M tokens, 83 sources:** 83 files in layers 1-3 (`corpus/MANIFEST.md`); API-reported prompt tokens 3,499,323 for a
  full-context request (`docs/checker-evaluation.md`); the Dec 12 inventory run used the same corpus (`runs/2026-12-12/inventory-full/stats.json`).
- **All 22 deadlines found, quotes verified:** Dec 12 inventory, full context, 22/22 key deadlines, 52/52 citations verbatim
  (`runs/2026-12-12/inventory-full/grade.json`; README "2026-12-12 rerun" table). The Dec 12 key is smaller and easier than
  the Dec 10 one (39/49 clocks); the two are not like-for-like.
- **2-17 of 22 with hybrid retrieval at 32k-128k; with Savant-planned queries 9-17; 21 at 512k:** H 2/6 and A1 9/17 at 32k/128k,
  H 17 and A1 21 at 512k (`docs/baseline-comparison.md`, "2026-12-12 rerun"). "Nearly tied" is the inventory (21 vs 22);
  over the four tasks A1 512k scored 86% vs 85% for full context.
- **~38¢ cold, ~6¢ cached; ~8¢ for 512k RAG:** $0.376 and about $0.06 per question for SubQ full context, $0.075 for
  SubQ A1 512k, averaged over four tasks (`docs/cost-comparison.md`). These are COMPUTED at SubQ's posted list price: the
  Savant runs themselves were free, and the cached figure is computed, not measured.
- **GPT-6 Luna 14¢, 84%; GPT-6.2 Sol 97% at $2.94, about 8x:** measured live Dec 13 on the same retrieved prompts
  (`docs/cost-live.md`, `docs/cost-comparison.md`): Luna $0.142 / 84%, Sol $2.936 / 97% (7.8x $0.376). Sol's score is with
  planned 512k retrieval, not full context.
- **500 questions a month, $36-188 vs $730-6,350:** SubQ full context $36 (warm cache) to $188 (cold); Grok 4.3 $734, Sol $1,589,
  Astra $6,352, all at A1 512k, list prices (`docs/cost-comparison.md`, `runs/2026-12-12/cost/scenarios.json`).
- **Only SubQ fits all 3.5M tokens:** every other model's window is 1M or less (`docs/cost-comparison.md`, "Bottom line").

## Superseded (earlier drafts)

The Dec 10 draft quoted the 3.5M-token policy-review results and the first draft the 2.09M corpus (10/10 planted gaps vs
7/10 for BM25 at 128k). Those numbers remain true in `docs/baseline-comparison.md` but are no longer the headline.
