# Recovery notes (2026-12-12)

On 2026-12-12 the working machine that holds this repository was restored from a snapshot taken on the evening of
2026-12-09. Nothing had been pushed, so the local commits made after that point were lost (the inventory, change-impact
and checker tests, the 3.5M-token corpus files, the demo app and the finalized README). This file records what was
recovered, how, and what is still missing, so every claim in the repo can be traced.

## Recovered

| Item | How | Fidelity |
|---|---|---|
| 25 sources added for the 3.5M-token corpus (`corpus/`, manifest set `large`) | Rebuilt from the retrieval chunks of the full corpus, which were exported by `src/strong_retrieval.py` and kept on the GPU machine. Overlapping chunk windows were merged and the chunker's splits undone. | The same method reproduces all 58 surviving sources **byte for byte**. The rebuilt 83-file corpus gives a full-context prompt of exactly 16,913,251 characters, the same as a request logged on 2026-12-10, and a tiktoken total of 3,498,210 tokens for layers 1-3, the same as the earlier manifest. |
| Evaluation write-ups: inventory, change-impact, checker, multi-policy, large corpus, chapters, strengths and weaknesses, Savant contributions, scaling notes | Copies attached to status messages when each test finished | As attached; the strengths-and-weaknesses doc is the latest version (with the inventory section) |
| Entry post draft, `demo/demo-v2.mp4`, app screenshots | Copies attached to the 2026-12-10 status message | Byte-identical (same size and content as reported then) |
| `app/demo_app.py`, `tools/checker/run_checker.py`, the corpus-set switch in `src/prompt.py` | Re-entered from the exact text written on 2026-12-10 | Re-tested end to end (see below) |

## Rebuilt

- `README.md` (final version for the 3.5M corpus and all tests).
- `demo/demo-v3.mp4` and `demo/make_video_v3.py` (new: the demo with the 3.5M-token title, corpus and results scenes).

## Still missing (not needed for the demo; numbers in the docs come from the runs at the time)

- The frozen specs: `docs/inventory-spec.md`, `docs/change-impact-spec.md`, `docs/checker-test-spec.md`. The evaluation docs
  quote their answer-key hashes, but the commits they cite (for example `633492d`, `c13dd43`) no longer exist.
- The harness code for the multi-policy, manual, chapter, checker-generation, change-impact and inventory tests, and the
  raw model outputs of those runs.
- The Savant-written policy checker itself (`checker.py`, 2,746 lines). The demo app's checker mode works with any checker
  file but cannot show this one until a copy turns up.

## Verification after recovery

- `python app/demo_app.py run <sample> --mode saved`: same quote-check counts as before (AI-scribe plan 97/100 verbatim,
  records policy 92/96).
- Live mode, end to end against a local stand-in for the API (dummy key, no real request): the app built and streamed a
  83-source, 16,913,251-character request, cached the answer, redirected and rendered it; the key appeared in no log or file.
- Checker mode wiring: tested with a one-finding synthetic checker (not Savant's).

## 2026-12-12 redo (afternoon)
- Specs rewritten and frozen before output: checker `8c27a2f` (+ key/policies `55776e5`), inventory `86ed27c`,
  change-impact `440e928`.
- Checker regenerated from public law only and self-repaired once: `runs/2026-12-12/checker-gen-full-repair/checker.py`
  (commit `5aa96e4`); results in `docs/checker-evaluation.md` (2026-12-12 section). The app's checker mode now uses it
  by default.
- Inventory full-context rerun: see `docs/inventory-evaluation.md` / `runs/2026-12-12/inventory-full/` if present.
- Change-impact S1/S2 reruns done (`301300d`, `7f5d0d7`); inventory rerun `fb714c5`; checker condition c3 `4a41b5d`, `ba31fc4`, `5057a95` (app default).
- Retrieval arms (H, A1) cannot be rerun (they needed the GPU ranking machine).
- Every API call is logged in `runs/2026-12-12/calls.jsonl`.

## 2026-12-13 demo video v5
`demo/demo-v5.mp4` (`demo/make_video_v5.py`): slower pacing with reading holds; earlier-corpus scenes removed or replaced.
Cause of the ~2M mentions in v4: v3/v4 reused the original demo scenes, which replayed the first demo run on the
58-source, 2.09M-token set (saved stats: `samples/demo-output/*/full-context.stats.json`, 2,090,805 and 2,090,797 prompt
tokens, 58 sources). All Dec 12 runs used the 83-source corpus (3,497,923 to 3,519,498 prompt tokens for full context).
