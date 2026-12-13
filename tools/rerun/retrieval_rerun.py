#!/usr/bin/env python3
"""Retrieval arms for the Dec 12 tests (docs/retrieval-rerun-spec.md). Same prompts, keys and graders as the
full-context runs; only <CORPUS> changes: it holds the excerpts a retriever picked, packed to a token budget.

    python tools/rerun/retrieval_rerun.py export                     # chunks.jsonl for the GPU machine
    python tools/rerun/retrieval_rerun.py queries TEST               # H query set (no model call)
    python tools/rerun/retrieval_rerun.py plan TEST                  # A1: one Savant planning call -> H + planned queries
    python tools/rerun/retrieval_rerun.py answer TEST ARM BUDGET     # one Savant answer call from ARM's ranking
TEST in inv, s1, s2, c3, c2; ARM in H, A1; BUDGET = corpus-excerpt tokens (32000, 128000, 512000).
Rankings come from tools/gd_retrieve.py on the GPU machine: runs/2026-12-12/retrieval/rank-TEST-ARM.json.
"""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "tools", "checker"), os.path.join(ROOT, "src")]
from common import call, corpus_block, RUNS  # noqa: E402
import strong_retrieval as sr  # noqa: E402
from prompt import load_manifest  # noqa: E402
from savant import scrub  # noqa: E402

RD = os.path.join(RUNS, "retrieval")
IMPACT_CHECKER = os.path.join(RUNS, "checker-gen-full-repair", "checker.py")   # the same checker the full-context S1/S2 runs used
TESTS = ("inv", "s1", "s2", "c3", "c2")


def fixed_text(test):
    """The task-side text a retriever can search with (no answer, no key)."""
    if test == "inv":
        import run_inventory as ri
        return ri.SYSTEM[ri.SYSTEM.index("TASK:"):ri.SYSTEM.index("CITATION RULES")].strip()
    if test in ("s1", "s2"):
        import run_impact as rp
        pols = "\n\n".join(open(p).read() for p in sorted(glob.glob(os.path.join(ROOT, "samples", "synthetic-policies", "*.md"))))
        return f"{pols}\n\n{open(IMPACT_CHECKER).read()}\n\nSCENARIO {test.upper()}: {rp.SCEN[test.upper()]}"
    mod = __import__("checker_prompt_c3" if test == "c3" else "checker_prompt")
    return mod.SCOPE


def h_queries(test):
    t = fixed_text(test)
    if test == "inv":
        lines = [l.strip() for l in t.splitlines() if len(l.split()) >= 4]
        return [{"qid": f"p{i}", "text": l} for i, l in enumerate(lines)] + [{"qid": "doc", "text": t}]
    if test in ("c3", "c2"):
        lines = [re.sub(r"^\s*\d+\.\s*", "", l).strip() for l in t.splitlines() if l.strip()]
        return [{"qid": f"p{i}", "text": l} for i, l in enumerate(lines)] + [{"qid": "doc", "text": t}]
    return sr.paragraph_queries(t)


PLAN_SYS = ("You plan searches for a retrieval system over a corpus of U.S. federal and Texas law. A separate step will "
            "complete the TASK from whatever your searches retrieve, and ONLY that text will be available, so missed law is lost.")
PLAN_ASK = """Read the TASK and the table of contents. Spot every area of law the TASK needs (federal HIPAA/Part 2/CMS/ONC AND
Texas statutes and rules, local-government and records law), then write search queries that would retrieve the
controlling text. Phrase each query like the law itself would be phrased (statutory vocabulary, defined terms, likely
section numbers). Use 1-3 queries per issue, 30-70 queries total. For each query, optionally list up to 4 source ids
from the table of contents where the answer most likely lives (the search also runs across the whole corpus).
Return ONLY JSON: {"queries": [{"issue": "...", "query": "...", "sources": ["id", ...]}]}"""


def plan(test):
    man = load_manifest()
    toc = "\n".join(f'- id={f[:-3]} | {e.get("citation","")} | {e.get("title","")} | {e.get("status","")}'
                    for f, e in sorted(man.items()) if e.get("layer") in (1, 2, 3))
    user = f"<TABLE_OF_CONTENTS>\n{toc}\n</TABLE_OF_CONTENTS>\n\n<TASK>\n{fixed_text(test)}\n</TASK>\n\n{PLAN_ASK}"
    content, rec = call(f"retr-plan-{test}", PLAN_SYS, user, max_tokens=60000, meta={"retrieval": "A1-plan", "test": test})
    qs = json.loads(content[content.index("{"): content.rindex("}") + 1])["queries"][:80]
    ids = {f[:-3] for f in man}
    planned = [{"qid": f"a{i}", "issue": q.get("issue", ""), "text": q["query"], "sources": [s for s in q.get("sources", []) if s in ids]}
               for i, q in enumerate(qs)]
    return planned


def answer(test, arm, budget):
    rank = os.path.join(RD, f"rank-{test}-{arm}.json")
    # excerpt budget = BUDGET: build_from_ranking subtracts SYSTEM + document + 400, so add them back
    from prompt import SYSTEM as ASYS
    enc = sr._enc()
    _, user, sids, info = sr.build_from_ranking("", budget + len(enc.encode(ASYS, disallowed_special=())) + 400, rank)
    corpus = user[user.index("<CORPUS>"): user.index("</CORPUS>") + len("</CORPUS>")]
    info["excerpt_tokens"] = len(enc.encode(corpus, disallowed_special=()))
    name = f"retr-{test}-{arm}-{budget // 1000}k"
    meta = {"retrieval": arm, "budget": budget, "test": test, "retrieval_info": info}
    out = os.path.join(RUNS, name)
    if test == "inv":
        import run_inventory as ri
        content, rec = call(name, ri.SYSTEM, corpus + "\n\nProduce the inventory now as specified.", max_tokens=120000, meta=meta)
        _save_json(content, out)
    elif test in ("s1", "s2"):
        import run_impact as rp
        pols = "\n\n".join(f'<POLICY id="{os.path.basename(p)[:-3]}">\n{open(p).read()}\n</POLICY>'
                           for p in sorted(glob.glob(os.path.join(ROOT, "samples", "synthetic-policies", "*.md"))))
        u = f"{corpus}\n\n{pols}\n\n<CHECKER>\n{open(IMPACT_CHECKER).read()}\n</CHECKER>\n\nSCENARIO {test.upper()}: {rp.SCEN[test.upper()]}\nProduce the JSON now."
        content, rec = call(name, rp.SYSTEM, u, max_tokens=120000, meta=meta)
        _save_json(content, out)
    else:
        import gen_checker as g
        if test == "c3":
            import checker_prompt_c3 as c3
            _, ids = corpus_block()                      # the fixed id table always lists all 83 ids
            system, u = c3.build(corpus, ids)
        else:
            import checker_prompt as c2
            system, u = c2.build(corpus)
        content, rec = call(name, system, u, max_tokens=200000, meta={**meta, "prompt_version": test})
        code = g.extract(content)
        if code:
            open(os.path.join(out, "checker.py"), "w", encoding="utf-8").write(code)
    print(name, rec.get("usage"), info["excerpt_tokens"])


def _save_json(content, out):
    m = re.search(r"\{.*\}", content, re.S)
    try:
        json.dump(json.loads(m.group(0)), open(os.path.join(out, "result.json"), "w"), indent=1, ensure_ascii=False)
    except Exception as e:
        print("unparsed:", scrub(str(e))[:200], file=sys.stderr)


def main():
    cmd = sys.argv[1]; os.makedirs(RD, exist_ok=True)
    if cmd == "export":
        print(sr.export(os.path.join(RD, "chunks.jsonl")))
    elif cmd == "queries":
        t = sys.argv[2]; q = h_queries(t)
        json.dump({"variant": f"{t}-H", "queries": q}, open(os.path.join(RD, f"q-{t}-H.json"), "w"), indent=1); print(t, len(q))
    elif cmd == "plan":
        t = sys.argv[2]; planned = plan(t)
        json.dump({"variant": f"{t}-A1", "queries": h_queries(t) + planned}, open(os.path.join(RD, f"q-{t}-A1.json"), "w"), indent=1)
        print(t, "planned", len(planned))
    elif cmd == "answer":
        answer(sys.argv[2], sys.argv[3], int(sys.argv[4]))


if __name__ == "__main__":
    main()
