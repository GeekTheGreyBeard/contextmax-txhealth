#!/usr/bin/env python3
"""Grade every retrieval arm with the unchanged Dec 12 graders and write runs/2026-12-12/retrieval/summary.json.
    python tools/rerun/grade_retrieval.py [--repair]
--repair: for checker arms that crash or give no output on any input, run the ONE code-only repair the spec allows
(tools/checker/gen_checker.py repair) and grade the repaired checker too. Full-context rows come from the Dec 12 runs."""
import glob, json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RUNS = os.path.join(ROOT, "runs", "2026-12-12"); PY = os.path.join(ROOT, ".venv", "bin", "python")
DOCS = sorted(glob.glob(os.path.join(ROOT, "samples", "synthetic-policies", "*.md"))) + ["/dev/null"] + sorted(glob.glob(os.path.join(ROOT, "samples", "*.md")))


def sh(*a):
    return subprocess.run([PY, *a], cwd=ROOT, capture_output=True, text=True)


def last_json(out):
    for l in reversed(out.strip().splitlines()):
        if l.startswith("{"): return json.loads(l)
    return None


def usage(d):
    try:
        s = json.load(open(os.path.join(d, "stats.json"))); return s["usage"]["prompt_tokens"], s["usage"]["completion_tokens"], s["timings"].get("total_s")
    except Exception: return None, None, None


def patch_fail(d):
    import re, tempfile, shutil
    try: diff = json.load(open(os.path.join(d, "result.json"))).get("checker_patch", "")
    except Exception: return None
    if not diff.strip(): return "none"
    with tempfile.TemporaryDirectory() as td:
        shutil.copy(os.path.join(RUNS, "checker-gen-full-repair", "checker.py"), os.path.join(td, "checker.py"))
        p = subprocess.run(["patch", "--dry-run", "-p1"], cwd=td, input=diff + "\n", capture_output=True, text=True)
        m = re.search(r"(\d+) out of (\d+) hunks? FAILED", p.stdout)
        return "applies" if p.returncode == 0 else (f"{m.group(1)}/{m.group(2)} hunks fail" if m else "malformed")


def checker_eval(code, exec_dir):
    sh("tools/checker/run_checker.py", code, exec_dir, *DOCS)
    s = json.load(open(os.path.join(exec_dir, "summary.json")))
    g = last_json(sh("tools/rerun/grade.py", "docs/checker-rerun-key.json", exec_dir).stdout)
    gx = last_json(sh("tools/rerun/grade.py", "docs/checker-rerun-key.json", exec_dir, "--cross").stdout)
    m = last_json(sh("tools/checker/c3_metrics.py", exec_dir).stdout)
    ran = sum(v["status"] == "ok" for v in s["docs"].values())
    nonempty_fail = [k for k, v in s["docs"].items() if v["status"] != "ok"]
    return {"ran": f"{ran}/{len(s['docs'])}", "all_ok": s["all_ok"], "failing": nonempty_fail, "score": g["score"], "cross": gx["score"],
            "C": g["C"], "P": g["P"], "M": g["M"], "empty_plan_quote": m["empty_plan_quote"], "findings": m["findings"],
            "bad_source": m["bad_source"], "citations": m["citations"],
            "verbatim": sum(v.get("citations", {}).get("exact", 0) + v.get("citations", {}).get("near", 0) for v in s["docs"].values() if v["status"] == "ok"),
            "proposed_as_law": sum(g["proposed_as_law"].values())}


def grade_one(name, test, repair):
    d = os.path.join(RUNS, name); row = {"run": name}
    row["prompt_tokens"], row["completion_tokens"], row["seconds"] = usage(d)
    if test == "inv":
        row.update(last_json(sh("tools/rerun/grade_inventory.py", d).stdout) or {"error": "ungraded"})
    elif test in ("s1", "s2"):
        if os.path.exists(os.path.join(d, "result.json")):
            row.update(last_json(sh("tools/rerun/grade_impact.py", test.upper(), d).stdout) or {}); row["patch"] = patch_fail(d)
        else: row["error"] = "no result.json"
    else:
        code = os.path.join(d, "checker.py")
        if not os.path.exists(code): row["error"] = "no checker.py"; return row
        row["as_generated"] = checker_eval(code, d.replace(name, name + "-exec"))
        if not row["as_generated"]["all_ok"]:
            rname = name + "-repair"; rc = os.path.join(RUNS, rname, "checker.py")
            if repair and not os.path.exists(rc):
                ex = d.replace(name, name + "-exec"); s = json.load(open(os.path.join(ex, "summary.json"))); out = []
                for k, v in s["docs"].items():
                    if v["status"] != "ok":
                        err = open(os.path.join(ex, k, "stderr.txt")).read().splitlines()[-40:]
                        out.append(f"INPUT {k}: status {v['status']}, exit code {v['exit']}\n" + "\n".join(err))
                open(os.path.join(d, "repair_request_report.txt"), "w").write("\n\n".join(out) + "\n")
                sh("tools/checker/gen_checker.py", "repair", rname, name)
            if os.path.exists(rc):
                row["repaired"] = checker_eval(rc, os.path.join(RUNS, rname + "-exec"))
    return row


def main():
    repair = "--repair" in sys.argv
    rows = {}
    for d in sorted(glob.glob(os.path.join(RUNS, "retr-*"))):
        name = os.path.basename(d)
        if name.startswith("retr-plan") or name.endswith(("-exec", "-repair", "-repair-exec")): continue
        test = name.split("-")[1]
        if not os.path.exists(os.path.join(d, "stats.json")): continue
        rows[name] = grade_one(name, test, repair); print(name, json.dumps(rows[name])[:300], flush=True)
    full = {"inv": grade_one("inventory-full", "inv", False), "s1": grade_one("impact-S1-full", "s1", False),
            "s2": grade_one("impact-S2-full", "s2", False)}
    json.dump({"retrieval": rows, "full": full}, open(os.path.join(RUNS, "retrieval", "summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
