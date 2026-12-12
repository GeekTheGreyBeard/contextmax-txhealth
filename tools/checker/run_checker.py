#!/usr/bin/env python3
"""Run a generated checker.py UNCHANGED on policy documents, in a sandbox, and verify its citations.

    python tools/checker/run_checker.py CHECKER.py OUTDIR DOC1.md [DOC2.md ...]

Per document: copy checker.py and the document into a fresh empty temp dir, run
`unshare -rn python3 -I checker.py doc.md` (no network namespace, isolated interpreter, cwd = temp dir, hard timeout
120 s), twice (determinism check). Status: ok (exit 0 and stdout is one JSON object) | crash (nonzero exit) |
timeout | bad_json. For ok runs, every citation is checked with src/verify.py against the corpus and plan_quote
against the document. Writes OUTDIR/<doc-stem>/{result.json, stats.json, stdout.txt, stderr.txt} and OUTDIR/summary.json.
Also a static scan of the code for imports outside the allowed standard library use (network, subprocess, ...).

(Restored 2026-12-12 after a box restore lost the original commit; same behaviour as the version used in
docs/checker-evaluation.md.)
"""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "src"))
from verify import verify_result

TIMEOUT = 120
FORBIDDEN_MODS = ("socket", "urllib", "http", "requests", "subprocess", "ftplib", "smtplib", "asyncio", "ssl", "multiprocessing", "ctypes")


def static_scan(code):
    mods = set(re.findall(r"^\s*from\s+([A-Za-z_][\w.]*)\s+import", code, re.M))
    for line in re.findall(r"^\s*import\s+(.+)$", code, re.M):
        mods.update(x.strip().split()[0] for x in line.split(",") if x.strip())
    tops = {m.split(".")[0] for m in mods}
    return {"imports": sorted(mods), "forbidden_imports": sorted(tops & set(FORBIDDEN_MODS)),
            "open_calls": len(re.findall(r"\bopen\(", code)), "lines": code.count("\n")}


def run_once(code_path, doc_path):
    with tempfile.TemporaryDirectory(prefix="chk-") as td:
        shutil.copy(code_path, os.path.join(td, "checker.py"))
        ext = os.path.splitext(doc_path)[1] or ".md"
        shutil.copy(doc_path, os.path.join(td, "doc" + ext))
        cmd = ["unshare", "-rn", os.environ.get("CHECKER_PY", "/usr/bin/python3"),
               "-I", "checker.py", "doc" + ext]
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=td, capture_output=True, timeout=TIMEOUT, env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
            return {"exit": p.returncode, "stdout": p.stdout.decode("utf-8", "replace"), "stderr": p.stderr.decode("utf-8", "replace"),
                    "t": round(time.time() - t0, 2), "timeout": False}
        except subprocess.TimeoutExpired as e:
            return {"exit": None, "stdout": (e.stdout or b"").decode("utf-8", "replace"), "stderr": (e.stderr or b"").decode("utf-8", "replace"),
                    "t": round(time.time() - t0, 2), "timeout": True}


def status_of(r):
    if r["timeout"]: return "timeout", None
    if r["exit"] != 0: return "crash", None
    try:
        obj = json.loads(r["stdout"].strip())
    except Exception:
        return "bad_json", None
    return ("ok", obj) if isinstance(obj, dict) else ("bad_json", None)


def _cite(c):
    return {k: str(c.get(k, "")) for k in ("source_id", "section", "quote")} if isinstance(c, dict) else None


def sanitize(obj):
    """Schema-conforming copy for verification and grading (the raw stdout is kept unchanged). Non-dict entries and
    non-dict citations are dropped; missing string fields become "". Returns (copy, number_of_repairs)."""
    n = [0]
    def lst(x):
        if isinstance(x, list): return x
        n[0] += 1; return []
    def cites(x):
        out = []
        for c in lst(x):
            cc = _cite(c)
            if cc is None: n[0] += 1
            else: out.append(cc)
        return out
    r = {"document_summary": str(obj.get("document_summary", "")), "entity_type_analysis": str(obj.get("entity_type_analysis", "")),
         "applicable_rules": [], "findings": [], "attorney_review": [], "not_in_corpus": [str(x) for x in lst(obj.get("not_in_corpus", []))],
         "disclaimer": str(obj.get("disclaimer", ""))}
    for a in lst(obj.get("applicable_rules", [])):
        if not isinstance(a, dict): n[0] += 1; continue
        c = _cite(a.get("citation"))
        if c is None: n[0] += 1; c = {"source_id": "", "section": "", "quote": ""}
        r["applicable_rules"].append({**{k: str(a.get(k, "")) for k in ("law", "layer", "applies", "status", "why")}, "citation": c})
    for i, f in enumerate(lst(obj.get("findings", []))):
        if not isinstance(f, dict): n[0] += 1; continue
        g = {k: str(f.get(k, "")) for k in ("id", "topic", "plan_quote", "category", "severity", "analysis", "recommended_action")}
        g["id"] = g["id"] or f"F{i + 1}"
        g["federal_citations"] = cites(f.get("federal_citations", [])); g["texas_citations"] = cites(f.get("texas_citations", []))
        g["needs_attorney"] = bool(f.get("needs_attorney", False))
        r["findings"].append(g)
    for a in lst(obj.get("attorney_review", [])):
        if not isinstance(a, dict): n[0] += 1; continue
        r["attorney_review"].append({"issue": str(a.get("issue", "")), "why": str(a.get("why", "")), "citations": cites(a.get("citations", []))})
    return r, n[0]


def main():
    code_path, out, docs = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(out, exist_ok=True)
    code = open(code_path, encoding="utf-8", errors="replace").read()
    summary = {"checker": os.path.abspath(code_path), "code_sha256": hashlib.sha256(open(code_path, "rb").read()).hexdigest(),
               "static": static_scan(code), "python": sys.version.split()[0], "docs": {}}
    for d in docs:
        stem = os.path.splitext(os.path.basename(d))[0]; od = os.path.join(out, stem); os.makedirs(od, exist_ok=True)
        r1 = run_once(code_path, d); r2 = run_once(code_path, d)
        st, obj = status_of(r1)
        open(os.path.join(od, "stdout.txt"), "w").write(r1["stdout"]); open(os.path.join(od, "stderr.txt"), "w").write(r1["stderr"])
        rec = {"status": st, "exit": r1["exit"], "t": r1["t"], "t2": r2["t"], "deterministic": r1["stdout"] == r2["stdout"],
               "stdout_bytes": len(r1["stdout"]), "stderr_tail": r1["stderr"][-3000:]}
        if obj is not None:
            obj, nrep = sanitize(obj); rec["schema_repairs"] = nrep
            ver = verify_result(obj, open(d, encoding="utf-8").read())
            json.dump(obj, open(os.path.join(od, "result.json"), "w"), indent=1, ensure_ascii=False)
            f = obj.get("findings") or []
            rec.update({"findings": len(f), "flags": sum(1 for x in f if x.get("category") != "consistent") + len(obj.get("attorney_review") or []),
                        "consistent": sum(1 for x in f if x.get("category") == "consistent"),
                        "attorney_review": len(obj.get("attorney_review") or []), "applicable_rules": len(obj.get("applicable_rules") or []),
                        "citations": ver["citations"], "plan_quotes_not_verbatim": ver["plan_quotes_not_verbatim"]})
            json.dump({"verification": ver, "timings": {"total_s": r1["t"]}, "usage": {}}, open(os.path.join(od, "stats.json"), "w"), indent=1)
        summary["docs"][stem] = rec
        print(stem, st, rec.get("findings"), rec.get("citations"), f'{r1["t"]}s', "det" if rec["deterministic"] else "NONDET", flush=True)
    summary["all_ok"] = all(v["status"] == "ok" for v in summary["docs"].values())
    json.dump(summary, open(os.path.join(out, "summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
