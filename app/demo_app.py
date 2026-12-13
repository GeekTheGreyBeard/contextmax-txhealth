#!/usr/bin/env python3
"""Local demo app: fictional policy in, cited cross-walk out, every quote checked against the corpus.

    python app/demo_app.py serve              # web UI on http://127.0.0.1:8765 (this machine only)
    python app/demo_app.py run DOC.md --mode saved|checker|live [--html out.html]   # same thing from the command line

Three ways to get a cross-walk for a document:

  saved    Offline. Shows a Savant answer that was already produced for this exact document (the two fictional
           samples ship with their full-context and retrieval-baseline answers in samples/demo-output/). Quotes are
           re-checked against corpus/ every time, so the check is live even when the answer is cached.
  checker  Offline, no model at run time. Runs a standalone policy checker that Savant wrote from the whole corpus
           (see docs/checker-evaluation.md) in a temp dir with no network. Default: the c3 checker generated on 2026-12-12
           from public law only (runs/2026-12-12/checker-c3-gen-repair/checker.py); CONTEXTMAX_CHECKER or --checker overrides.
  live     One full-context SubQ Savant request (~3.5M input tokens, roughly 15-30 minutes). Needs
           SUBQ_CONTEST_API_KEY in the environment; the key is read by src/savant.py only and never printed or saved.
           The answer is cached under out-local/app-runs/, so the next look at the same document is offline.

Optional local settings (environment):
  CONTEXTMAX_CHECKER      path to a Savant-generated checker.py (overrides the committed 2026-12-12 checker)
  CONTEXTMAX_LOCAL_DOCS   extra folder of your own fictional .md documents to list in the picker
  CONTEXTMAX_SAVED_RUNS   extra folder of earlier runs named <document-stem>-<variant>/result.json

Research tool, not legal advice. Makes no compliance or certification claim.
"""
import argparse, hashlib, html, json, os, re, subprocess, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlencode, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from verify import verify_result  # noqa: E402
from render import render, CAT_ORDER, CAT_LABEL  # noqa: E402

SAMPLES = os.path.join(ROOT, "samples")
SAMPLE_OUTPUT = {  # sample document -> folder of saved answers
    "fictional-hospital-district-ai-scribe-rollout-plan.md": "ai-scribe-plan",
    "fictional-hospital-district-records-access-telehealth-policy.md": "records-access-policy",
}
RUNS = os.path.join(ROOT, "out-local", "app-runs")      # gitignored
INPUTS = os.path.join(ROOT, "out-local", "app-inputs")  # gitignored (pasted text)
MAX_DOC = 300_000
JOBS = {}

VARIANT_LABEL = {"full-context": "Full context (whole corpus, one request)", "full": "Full context (whole corpus, one request)",
                 "full-r2": "Full context, repeat run"}


def variant_label(v):
    if v in VARIANT_LABEL:
        return VARIANT_LABEL[v]
    m = re.match(r"(bm25|H|A1)-(\d+)(?:-v2)?$", v)
    if m:
        kind = {"bm25": "BM25 retrieval baseline", "H": "Hybrid retrieval baseline", "A1": "Hybrid retrieval + Savant-planned queries"}[m[1]]
        return f"{kind}, {int(m[2]) // 1000}k budget"
    if v.startswith("live-"):
        return "Full context, live run " + v[5:]
    return v


# ---------------------------------------------------------------- documents and saved answers

def list_docs():
    docs = [os.path.join(SAMPLES, f) for f in sorted(os.listdir(SAMPLES)) if f.endswith(".md")]
    extra = os.environ.get("CONTEXTMAX_LOCAL_DOCS")
    if extra and os.path.isdir(extra):
        docs += [os.path.join(extra, f) for f in sorted(os.listdir(extra)) if f.endswith((".md", ".txt"))]
    return docs


def doc_id(path):
    return os.path.splitext(os.path.basename(path))[0] + "-" + hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]


def saved_variants(path):
    """{variant: (result.json path, stats.json path or None)} for this exact document."""
    out, stem, base = {}, os.path.splitext(os.path.basename(path))[0], os.path.basename(path)
    if base in SAMPLE_OUTPUT and os.path.dirname(os.path.abspath(path)) == SAMPLES:
        d = os.path.join(SAMPLES, "demo-output", SAMPLE_OUTPUT[base])
        for f in sorted(os.listdir(d)):
            if f.endswith(".json") and not f.endswith(".stats.json"):
                v = f[:-5]
                st = os.path.join(d, v + ".stats.json")
                out[v] = (os.path.join(d, f), st if os.path.exists(st) else None)
    extra = os.environ.get("CONTEXTMAX_SAVED_RUNS")
    if extra and os.path.isdir(extra):
        for sub in sorted(os.listdir(extra)):
            r = os.path.join(extra, sub, "result.json")
            if sub.startswith(stem + "-") and os.path.exists(r):
                st = os.path.join(extra, sub, "stats.json")
                out[sub[len(stem) + 1:]] = (r, st if os.path.exists(st) else None)
    did = doc_id(path)
    if os.path.isdir(RUNS):
        for sub in sorted(os.listdir(RUNS)):
            r = os.path.join(RUNS, sub, "result.json")
            if sub.startswith(did + "-") and os.path.exists(r):
                out["live-" + sub[len(did) + 1:]] = (r, os.path.join(RUNS, sub, "stats.json"))
    order = lambda v: (0 if v.startswith(("full", "live")) else 1, v)
    return dict(sorted(out.items(), key=lambda kv: order(kv[0])))


def load_saved(path, variant):
    rp, sp = saved_variants(path)[variant]
    result = json.load(open(rp, encoding="utf-8"))
    stats = json.load(open(sp, encoding="utf-8")) if sp else {}
    return result, stats


# ---------------------------------------------------------------- checker (Savant-written, offline)

# The checker Savant generated on 2026-12-12 from public law only. Default: condition c3 after its one repair round
# (docs/checker-test-spec-c3.md; scored 13.5/19 vs 7.0 for c2 on the same key). The c2 checkers remain as fallbacks.
# CONTEXTMAX_CHECKER or --checker overrides.
DEFAULT_CHECKERS = [os.path.join(ROOT, "runs", "2026-12-12", n, "checker.py")
                    for n in ("checker-c3-gen-repair", "checker-gen-full-repair", "checker-gen-full")]


def checker_path(cli=None):
    p = cli or os.environ.get("CONTEXTMAX_CHECKER")
    if p:
        return p if os.path.isfile(p) else None
    return next((c for c in DEFAULT_CHECKERS if os.path.isfile(c)), None)


def run_checker(code_path, doc_path):
    sys.path.insert(0, os.path.join(ROOT, "tools", "checker"))
    from run_checker import run_once, status_of, sanitize, static_scan
    scan = static_scan(open(code_path, encoding="utf-8", errors="replace").read())
    if scan["forbidden_imports"]:
        raise RuntimeError(f"checker imports {scan['forbidden_imports']}; refusing to run it")
    r = run_once(code_path, doc_path)  # temp dir, `unshare -rn` (no network), python -I, 120 s limit
    st, obj = status_of(r)
    if st != "ok":
        raise RuntimeError(f"checker status {st} (exit {r['exit']}): {r['stderr'][-800:]}")
    obj, _ = sanitize(obj)
    sha = hashlib.sha256(open(code_path, "rb").read()).hexdigest()
    return obj, {"mode": "checker", "checker_sha256": sha, "checker_lines": scan["lines"],
                 "timings": {"total_s": r["t"]}, "usage": {}}


# ---------------------------------------------------------------- live full-context run

def start_live(doc_path):
    if not (os.environ.get("SUBQ_CONTEST_API_KEY") or os.environ.get("SUBQ_API_KEY")):
        raise RuntimeError("SUBQ_CONTEST_API_KEY is not set in this app's environment.")
    out = os.path.join(RUNS, doc_id(doc_path) + "-" + time.strftime("%Y%m%d-%H%M%S"))
    os.makedirs(out, exist_ok=True)
    log = open(os.path.join(out, "run.log"), "w")
    p = subprocess.Popen([sys.executable, os.path.join(ROOT, "src", "analyze.py"), doc_path, "--out", out],
                         stdout=log, stderr=subprocess.STDOUT, cwd=ROOT)
    jid = os.path.basename(out)
    JOBS[jid] = {"proc": p, "out": out, "doc": doc_path, "started": time.time()}
    return jid


# ---------------------------------------------------------------- one call for all modes

def crosswalk(doc_path, mode, variant=None, checker=None):
    """Returns (result, meta). result is annotated in place by verify_result."""
    doc = open(doc_path, encoding="utf-8").read()
    if mode == "saved":
        vs = saved_variants(doc_path)
        if not vs:
            raise RuntimeError("No saved answer for this exact document. Use the checker, or a live run.")
        variant = variant if variant in vs else next(iter(vs))
        result, stats = load_saved(doc_path, variant)
        how = variant_label(variant)
    elif mode == "checker":
        cp = checker_path(checker)
        if not cp:
            raise RuntimeError("No checker configured. Set CONTEXTMAX_CHECKER to a Savant-generated checker.py.")
        result, stats = run_checker(cp, doc_path)
        how = "Savant-written policy checker (runs offline, no model call)"
    else:
        raise ValueError(mode)
    t0 = time.time()
    ver = verify_result(result, doc)  # mechanical quote check, run fresh every time
    meta = {"document_name": os.path.basename(doc_path), "mode": mode, "variant": variant, "how": how,
            "model": stats.get("model", "subq-savant-1.4"), "sources": stats.get("sources"),
            "prompt_tokens": (stats.get("usage") or {}).get("prompt_tokens"), "prompt_version": stats.get("prompt_version", "v2"),
            "retrieval": stats.get("retrieval"), "verification": ver, "verify_s": round(time.time() - t0, 2),
            "stats": stats}
    return result, meta


# ---------------------------------------------------------------- HTML

CSS = """
body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;margin:0;background:#f6f7f9;color:#1d2330}
header{background:#14213d;color:#fff;padding:14px 28px}header h1{margin:0;font-size:20px}
header small{opacity:.8}.wrap{max-width:1100px;margin:0 auto;padding:20px 28px}
.card{background:#fff;border:1px solid #dde1e8;border-radius:8px;padding:16px 20px;margin:14px 0}
.warn{background:#fff8e1;border-color:#f2d27a}.err{background:#fdecec;border-color:#f0a4a4}
label{display:block;margin:6px 0}select,textarea{width:100%;font:inherit}textarea{height:120px}
button{background:#14213d;color:#fff;border:0;border-radius:6px;padding:9px 18px;font-size:15px;cursor:pointer}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-bottom:1px solid #e5e8ee;padding:6px;text-align:left;vertical-align:top}
.b{display:inline-block;border-radius:10px;padding:1px 8px;font-size:12px;font-weight:600}
.exact{background:#dff5e3;color:#176b2c}.near{background:#fff1cc;color:#7a5a00}.absent,.bad_source,.not_verbatim{background:#fbdcdc;color:#9b1c1c}
.empty{background:#eee;color:#555}blockquote{margin:4px 0 4px 0;padding:4px 10px;border-left:3px solid #c5cbd6;color:#333;font-size:14px}
.cat{margin-top:22px}.f{border-left:4px solid #14213d}.f.conflict{border-left-color:#b42318}.f.texas_stricter{border-left-color:#c26b00}
.f.gap{border-left-color:#7a5af8}.f.consistent{border-left-color:#2e7d32}.f.overlap{border-left-color:#0b7285}
.muted{color:#5b6475;font-size:13px}.stat{display:inline-block;margin-right:18px}.stat b{font-size:22px;display:block}
code{background:#eef0f4;padding:1px 4px;border-radius:3px}
"""
BADGE = {"exact": "verbatim in source", "near": "near-verbatim", "absent": "NOT FOUND in source", "bad_source": "unknown source",
         "not_verbatim": "not in document", "empty": "no quote"}


def e(x):
    return html.escape(str(x if x is not None else ""))


def page(title, body):
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>{e(title)}</title><style>{CSS}</style></head><body>"
            f"<header><h1>Texas Hospital District Reg Cross-Walk <small>· local demo · Powered by SubQ</small></h1>"
            f"<small>Research tool, not legal advice. Makes no compliance or certification claim. Fictional documents only.</small></header>"
            f"<div class='wrap'>{body}</div></body></html>")


def cite_html(c):
    chk = c.get("check", {})
    q = chk.get("quote", "unchecked")
    sec = "" if chk.get("section_found") in (True, None) else " <span class='b absent'>section number not in source</span>"
    return (f"<div><b>{e(c.get('section'))}</b> <span class='muted'><code>{e(c.get('source_id'))}</code></span> "
            f"<span class='b {e(q)}'>{e(BADGE.get(q, q))}</span>{sec}<blockquote>{e(c.get('quote'))}</blockquote></div>")


def result_html(result, meta, md_link=None):
    v = meta["verification"]["citations"]
    pn = meta["verification"]["plan_quotes_not_verbatim"]
    s = meta.get("stats") or {}
    u = s.get("usage") or {}
    t = (s.get("timings") or {}).get("total_s")
    prov = [e(meta["how"])]
    if meta["mode"] != "checker":
        prov.append(f"model <code>{e(meta['model'])}</code>")
        if meta.get("prompt_tokens"):
            prov.append(f"{meta['prompt_tokens']:,} input tokens (API-reported)")
        if u.get("completion_tokens"):
            prov.append(f"{u['completion_tokens']:,} output tokens")
        if meta.get("retrieval"):
            prov.append(f"retrieval budget {meta['retrieval'].get('budget_tokens', 0):,} tokens")
    else:
        prov.append(f"checker sha256 <code>{e(s.get('checker_sha256', '')[:12])}</code>, {s.get('checker_lines')} lines, no network")
    if t:
        prov.append(f"{t:,.1f} s" if t < 120 else f"{t / 60:,.1f} min")
    fs = result.get("findings", [])
    flagged = sum(1 for f in fs if f.get("category") != "consistent")
    B = [f"<div class='card'><div class='muted'>{e(meta['document_name'])}</div><h2 style='margin:4px 0'>Cited cross-walk</h2>"
         f"<div class='muted'>{' · '.join(prov)}</div><p>"
         f"<span class='stat'><b>{flagged}</b>issues flagged</span><span class='stat'><b>{len(result.get('attorney_review', []))}</b>for attorney review</span>"
         f"<span class='stat'><b>{v['exact']}/{v['total']}</b>quotes verbatim</span><span class='stat'><b>{v['near']}</b>near-verbatim</span>"
         f"<span class='stat'><b>{v['absent'] + v['bad_source']}</b>not found</span><span class='stat'><b>{pn}</b>document quotes not verbatim</span></p>"
         f"<div class='muted'>Quote check ran just now against <code>corpus/</code> ({meta['verify_s']} s): each quote must appear in the cited source file "
         f"(whitespace, case and punctuation normalized). {'<a href=\"' + md_link + '\">Markdown version</a>' if md_link else ''}</div></div>"]
    B.append(f"<div class='card'><b>Document.</b> {e(result.get('document_summary'))}<p><b>Who is covered.</b> {e(result.get('entity_type_analysis'))}</p></div>")
    rows = "".join(f"<tr><td>{e(r.get('law'))}</td><td>{e(r.get('layer'))}</td><td>{e(r.get('applies'))}</td><td>{e(r.get('status'))}</td>"
                   f"<td>{e(r.get('why'))}{cite_html(r.get('citation') or {})}</td></tr>" for r in result.get("applicable_rules", []))
    B.append(f"<div class='card'><h3>Applicable rules</h3><table><tr><th>Law</th><th>Layer</th><th>Applies</th><th>Status</th><th>Why and citation</th></tr>{rows}</table></div>")
    for cat in CAT_ORDER:
        items = [f for f in fs if f.get("category") == cat]
        if not items:
            continue
        B.append(f"<h3 class='cat'>{e(CAT_LABEL[cat])} ({len(items)})</h3>")
        for f in items:
            pq = f.get("plan_quote_check", "empty")
            att = " · <b>attorney review</b>" if f.get("needs_attorney") else ""
            cites = "".join(cite_html(c) for c in f.get("federal_citations", []) + f.get("texas_citations", []))
            B.append(f"<div class='card f {e(cat)}'><b>{e(f.get('id'))}. {e(f.get('topic'))}</b> <span class='muted'>severity {e(f.get('severity'))}{att}</span>"
                     f"<div style='margin-top:6px'><span class='muted'>Document says</span> <span class='b {e(pq)}'>{e(BADGE.get(pq, pq))}</span>"
                     f"<blockquote>{e(f.get('plan_quote'))}</blockquote></div><p>{e(f.get('analysis'))}</p>{cites}"
                     f"<p><b>Suggested next step:</b> {e(f.get('recommended_action'))}</p></div>")
    ar = "".join(f"<div class='card'><b>{e(a.get('issue'))}</b><p>{e(a.get('why'))}</p>{''.join(cite_html(c) for c in a.get('citations', []))}</div>"
                 for a in result.get("attorney_review", []))
    if ar:
        B.append(f"<h3 class='cat'>Flagged for attorney review</h3>{ar}")
    if result.get("not_in_corpus"):
        B.append("<div class='card'><h3>Not answered by the corpus</h3><ul>" + "".join(f"<li>{e(x)}</li>" for x in result["not_in_corpus"]) + "</ul></div>")
    B.append(f"<div class='card warn'><i>{e(result.get('disclaimer'))}</i></div>")
    return "".join(B)


def md_for(result, meta):
    md = render(result, meta)
    if meta["mode"] == "checker":  # render.py's provenance line describes a model run; replace it
        s = meta.get("stats") or {}
        md = re.sub(r"(?m)^Generated by .*$", f"Generated offline by a Savant-written policy checker (sha256 {s.get('checker_sha256', '')[:12]}, "
                    "no model call). Every quote below was checked mechanically against the cited corpus file.", md, count=1)
    return md


def home_html(msg=""):
    docs = list_docs()
    cp = checker_path()
    opts = "".join(f"<option value='{e(p)}'>{e(os.path.basename(p))}{'' if os.path.dirname(p) == SAMPLES else '  (local)'}"
                   f"{'  · saved answer available' if saved_variants(p) else ''}</option>" for p in docs)
    key = bool(os.environ.get("SUBQ_CONTEST_API_KEY") or os.environ.get("SUBQ_API_KEY"))
    jobs = "".join(f"<li><a href='/job/{e(j)}'>{e(os.path.basename(v['doc']))}</a> (started {time.strftime('%H:%M', time.localtime(v['started']))})</li>"
                   for j, v in JOBS.items())
    return page("Cross-walk demo", (f"<div class='card err'>{e(msg)}</div>" if msg else "") + f"""
<div class='card'><form method='post' action='/run'>
<h3 style='margin-top:0'>1. Document (fictional)</h3>
<label><select name='doc'>{opts}</select></label>
<label class='muted'>…or paste a fictional policy (overrides the list):</label><textarea name='text' placeholder='Paste fictional policy text here'></textarea>
<h3>2. How to get the cross-walk</h3>
<label><input type='radio' name='mode' value='saved' checked> <b>Saved Savant answer</b>: offline. Quotes are re-checked against the corpus now. Choose a variant on the next page.</label>
<label><input type='radio' name='mode' value='checker' {'' if cp else 'disabled'}> <b>Savant-written checker</b>: offline, no model call, under a second.
 {'' if cp else '<span class="muted">(no checker found; set CONTEXTMAX_CHECKER)</span>'}</label>
<label><input type='radio' name='mode' value='live' {'' if key else 'disabled'}> <b>Live full-context Savant request</b>: whole 3.5M-token corpus in one request, about 15-30 minutes.
 {'' if key else '<span class="muted">(set SUBQ_CONTEST_API_KEY to enable)</span>'}</label>
<label class='muted'><input type='checkbox' name='confirm' value='1'> I understand a live run sends about 3.5M input tokens to the SubQ API.</label>
<p><button>Build cross-walk</button></p></form></div>
{('<div class="card"><b>Live runs this session</b><ul>' + jobs + '</ul></div>') if jobs else ''}
<div class='card muted'>Corpus: public federal and Texas law only (see corpus/MANIFEST.md). Results: README.md and docs/. Nothing leaves this machine except a live run's request to the SubQ API.</div>""")


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, body, ctype="text/html; charset=utf-8", code=200):
        b = body.encode("utf-8")
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(b)))
        self.end_headers(); self.wfile.write(b)

    def redirect(self, to):
        self.send_response(303); self.send_header("Location", to); self.end_headers()

    def _doc(self, q):
        p = q.get("doc", [""])[0]
        if p and os.sep not in p:  # a bare file name (scripts, bookmarks) resolves to the listed document of that name
            p = next((d for d in list_docs() if os.path.basename(d) == p), p)
        if p not in list_docs() and not (p.startswith(INPUTS) and os.path.isfile(p)):
            raise RuntimeError("Unknown document.")
        return p

    def do_GET(self):
        u = urlparse(self.path); q = parse_qs(u.query)
        try:
            if u.path == "/":
                return self.send(home_html())
            if u.path in ("/view", "/md"):
                doc, mode = self._doc(q), q.get("mode", ["saved"])[0]
                result, meta = crosswalk(doc, mode, q.get("variant", [None])[0])
                if u.path == "/md":
                    return self.send(md_for(result, meta), "text/markdown; charset=utf-8")
                vs = saved_variants(doc)
                pick = ""
                if mode == "saved" and len(vs) > 1:
                    pick = "<div class='card'><form method='get' action='/view'><input type='hidden' name='mode' value='saved'>" \
                           f"<input type='hidden' name='doc' value='{e(doc)}'>Saved answer: <select name='variant' onchange='this.form.submit()'>" + \
                           "".join(f"<option value='{e(v)}' {'selected' if v == meta['variant'] else ''}>{e(variant_label(v))}</option>" for v in vs) + \
                           "</select> <span class='muted'>Compare full context with the retrieval baselines on the same document.</span></form></div>"
                md = u.path.replace("/view", "/md") + "?" + u.query
                return self.send(page("Cross-walk", "<p><a href='/'>← another document</a></p>" + pick + result_html(result, meta, md)))
            if u.path.startswith("/job/"):
                jid = u.path[5:]
                j = JOBS.get(jid)
                if not j:
                    raise RuntimeError("Unknown job.")
                rc = j["proc"].poll()
                if rc == 0 and os.path.exists(os.path.join(j["out"], "result.json")):
                    return self.redirect(f"/view?mode=saved&variant=live-{jid[len(doc_id(j['doc'])) + 1:]}&doc={quote(j['doc'])}")
                tail = open(os.path.join(j["out"], "run.log"), encoding="utf-8", errors="replace").read()[-2500:]
                mins = (time.time() - j["started"]) / 60
                state = "running" if rc is None else f"finished with exit code {rc}"
                refresh = "<meta http-equiv='refresh' content='20'>" if rc is None else ""
                return self.send(page("Live run", f"{refresh}<div class='card'><b>Live full-context run {state}</b> · {mins:.1f} min · "
                                       f"{e(os.path.basename(j['doc']))}<p class='muted'>The model reads the whole corpus before it writes; "
                                       f"no answer text for 10+ minutes is normal. This page refreshes every 20 s.</p><pre>{e(tail)}</pre></div>"))
            self.send("not found", "text/plain", 404)
        except Exception as ex:
            self.send(home_html(f"{type(ex).__name__}: {ex}"), code=400)

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        if n > MAX_DOC * 2:
            return self.send(home_html("Input too large."), code=413)
        q = parse_qs(self.rfile.read(n).decode("utf-8", "replace"))
        try:
            text = q.get("text", [""])[0].strip()
            if text:
                os.makedirs(INPUTS, exist_ok=True)
                doc = os.path.join(INPUTS, "pasted-" + hashlib.sha256(text.encode()).hexdigest()[:12] + ".md")
                open(doc, "w", encoding="utf-8").write(text + "\n")
            else:
                doc = self._doc(q)
            mode = q.get("mode", ["saved"])[0]
            if mode == "live":
                if q.get("confirm", [""])[0] != "1":
                    raise RuntimeError("Tick the confirmation box to start a live run.")
                return self.redirect("/job/" + start_live(doc))
            if mode == "saved" and not saved_variants(doc):
                raise RuntimeError("No saved answer for this exact document. Use the checker, or a live run.")
            return self.redirect("/view?" + urlencode({"mode": mode, "doc": doc}))
        except Exception as ex:
            self.send(home_html(f"{ex}"), code=400)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8765)
    r = sub.add_parser("run"); r.add_argument("document"); r.add_argument("--mode", choices=["saved", "checker", "live"], default="saved")
    r.add_argument("--variant"); r.add_argument("--checker"); r.add_argument("--html"); r.add_argument("--md")
    a = ap.parse_args()
    if a.cmd == "run":
        if a.mode == "live":
            jid = start_live(a.document)
            print(f"live run started: out-local/app-runs/{jid} (log: run.log). Re-run with --mode saved when it finishes.", file=sys.stderr)
            rc = JOBS[jid]["proc"].wait()
            if rc != 0:
                sys.exit(rc)
            a.mode, a.variant = "saved", "live-" + jid[len(doc_id(a.document)) + 1:]
        result, meta = crosswalk(a.document, a.mode, a.variant, a.checker)
        if a.html:
            open(a.html, "w", encoding="utf-8").write(page("Cross-walk", result_html(result, meta)))
        if a.md:
            open(a.md, "w", encoding="utf-8").write(md_for(result, meta))
        v = meta["verification"]
        print(json.dumps({"document": meta["document_name"], "how": meta["how"], "findings": len(result.get("findings", [])),
                          "attorney_review": len(result.get("attorney_review", [])), "citations": v["citations"],
                          "document_quotes_not_verbatim": v["plan_quotes_not_verbatim"]}, indent=1))
        return
    port = getattr(a, "port", 8765)
    srv = ThreadingHTTPServer(("127.0.0.1", port), H)
    print(f"Cross-walk demo on http://127.0.0.1:{port}  (local only; Ctrl-C to stop)", file=sys.stderr)
    srv.serve_forever()


if __name__ == "__main__":
    main()
