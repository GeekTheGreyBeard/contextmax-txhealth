#!/usr/bin/env python3
"""Generate (or repair) a checker with one Savant request; extract the longest fenced python block byte for byte.

    python tools/checker/gen_checker.py gen  NAME                # full context, prompt c2
    python tools/checker/gen_checker.py gen3 NAME                # full context, prompt c3 (checker_prompt_c3.py)
    python tools/checker/gen_checker.py repair NAME FROM_NAME     # one repair round from a failing run's report
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "rerun")); sys.path.insert(0, HERE)
from common import call, corpus_block, RUNS  # noqa: E402
import checker_prompt as cp  # noqa: E402


def extract(text):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    return max(blocks, key=len) if blocks else None


def main():
    mode, name = sys.argv[1], sys.argv[2]
    if mode == "gen":
        corpus, ids = corpus_block()
        system, user = cp.build(corpus)
        content, rec = call(name, system, user, max_tokens=200000, meta={"prompt_version": cp.PROMPT_VERSION, "sources": len(ids)})
    elif mode == "gen3":
        import checker_prompt_c3 as c3
        corpus, ids = corpus_block()
        system, user = c3.build(corpus, ids)
        content, rec = call(name, system, user, max_tokens=200000, meta={"prompt_version": c3.PROMPT_VERSION, "sources": len(ids)})
    else:
        src = sys.argv[3]
        code = open(os.path.join(RUNS, src, "checker.py"), encoding="utf-8").read()
        report = open(os.path.join(RUNS, src, "repair_request_report.txt"), encoding="utf-8").read()
        system = ("You fix Python programs. Return the complete corrected program in ONE fenced ```python block and nothing "
                  "after it. Keep all data and behaviour; fix only what makes it fail. Standard library only.")
        user = f"This checker.py fails when run as `python3 checker.py POLICY.md`.\n\nFAILURE REPORT\n{report}\n\nPROGRAM\n```python\n{code}\n```"
        content, rec = call(name, system, user, max_tokens=200000, meta={"repair_of": src})
    code = extract(content)
    if code is None:
        print("no python block in answer", file=sys.stderr); sys.exit(2)
    open(os.path.join(RUNS, name, "checker.py"), "w", encoding="utf-8").write(code)
    print(json.dumps({"name": name, "lines": code.count("\n"), "usage": rec.get("usage"), "timings": rec.get("timings")}))


if __name__ == "__main__":
    main()
