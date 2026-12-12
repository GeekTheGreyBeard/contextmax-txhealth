"""Shared helpers for the 2026-12-12 reruns: corpus block, one streaming Savant call, scrubbed output files.

The API key is read by src/savant.py from the environment only. Every text written here passes through scrub(),
which removes the key value and any bearer token. Outputs go to runs/2026-12-12/<name>/ (committed).
"""
import json, os, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "src"))
from prompt import load_manifest, source_files, _attr  # noqa: E402
from savant import chat, scrub, SavantError, MODEL  # noqa: E402

RUNS = os.path.join(ROOT, "runs", "2026-12-12")
CALL_LOG = os.path.join(RUNS, "calls.jsonl")


def corpus_block(layers=(1, 2, 3)):
    man = load_manifest(); parts, ids = ["<CORPUS>"], []
    for f in source_files(layers):
        fn = os.path.basename(f); sid = fn[:-3]; m = man.get(fn, {}); ids.append(sid)
        parts.append(f'<SOURCE id="{sid}" citation="{_attr(m.get("citation", ""))}" status="{_attr(m.get("status", ""))}">\n'
                     f'{open(f, encoding="utf-8").read()}\n</SOURCE>')
    parts.append("</CORPUS>")
    return "\n\n".join(parts), ids


def toc(layers=(1, 2, 3)):
    man = load_manifest()
    return "\n".join(f'- {os.path.basename(f)[:-3]}: {man.get(os.path.basename(f), {}).get("citation", "")} '
                     f'[{man.get(os.path.basename(f), {}).get("status", "")}]' for f in source_files(layers))


def _w(path, text):
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(scrub(text))


def call(name, system, user, max_tokens=120000, effort="high", meta=None):
    out = os.path.join(RUNS, name); os.makedirs(out, exist_ok=True)
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    rec = {"name": name, "model": MODEL, "started": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "prompt_chars": len(system) + len(user),
           "max_tokens": max_tokens, "reasoning_effort": effort, **(meta or {})}
    last = [0.0]
    def prog(nr, nc):
        if time.time() - last[0] > 60:
            last[0] = time.time(); print(f"{name}: streaming reasoning={nr} answer={nc}", file=sys.stderr, flush=True)
    t0 = time.time()
    try:
        r = chat(msgs, max_tokens=max_tokens, reasoning_effort=effort, on_progress=prog,
                 metadata={"app": "contextmax-txhealth", "run": name})
    except SavantError as e:
        rec.update({"ok": False, "error": scrub(e)[:2000], "elapsed_s": round(time.time() - t0, 1)})
        _w(os.path.join(out, "error.json"), json.dumps(rec, indent=1))
        with open(CALL_LOG, "a") as fh: fh.write(scrub(json.dumps(rec)) + "\n")
        raise
    _w(os.path.join(out, "raw_content.txt"), r["content"])
    _w(os.path.join(out, "reasoning.txt"), r["reasoning"])
    rec.update({"ok": True, "finish_reason": r["finish_reason"], "usage": r["usage"], "timings": r["timings"], "id": r.get("id")})
    _w(os.path.join(out, "stats.json"), json.dumps(rec, indent=1))
    with open(CALL_LOG, "a") as fh: fh.write(scrub(json.dumps(rec)) + "\n")
    return r["content"], rec
