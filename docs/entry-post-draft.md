# Entry post draft (X): NOT POSTED

Status: draft only. Rodney posts it himself after replacing `[REPO_URL]` and attaching `demo/demo.mp4`.
First draft by Savant (`out-local/savant-tasks/readme-and-post/`); edited by hand for voice and length.

## Short version (fits 280 even after X counts the link as 23 characters)

I put 2.09M tokens of federal + Texas health law in one SubQ Savant request to check a hospital district plan. Full context caught 10/10 planted gaps; BM25 retrieval, same model: 7/10. Demo below. [REPO_URL] @subquadratic #BuiltWithSavant #contest #GreyBeardLabs

(262 characters as written; about 275 once the real link replaces the placeholder.)

## Longer version (for X Premium or a reply thread)

Texas hospital districts sit under HIPAA, 42 CFR Part 2, the ONC rules and a stack of Texas law that HIPAA-only checks miss. So I put all of it, ~2.09M tokens, in one SubQ Savant request with a policy document and asked for a cross-walk with quotes I could check.

On a fictional AI-scribe plan with 10 planted Texas gaps, full context caught 10/10. The same model on BM25 retrieval got 7/10 at 128k and missed Texas's U.S.-only records storage rule. On a second policy: 8/8 vs 4/8. It even corrected my answer key.

About 15 min a run. Research aid, not legal advice. Demo video below.
[REPO_URL]
@subquadratic #BuiltWithSavant #contest #GreyBeardLabs

## Fact check (every number in the post)
- 2.09M tokens: API-reported input 2,090,805 (`samples/demo-output/ai-scribe-plan/full-context.stats.json`).
- 10/10 vs 7/10: `docs/baseline-comparison.md`, document 1 (128k, v1 and v2 both 7 with partial = 1/2).
- 8/8 vs 4/8: same file, document 2 core items. "Corrected my answer key": item A7, Gov't Code 552.002(d).
- ~15 min: full-context runs took 813 s and 1,011 s.
- No product tag added (no room in the short version).
