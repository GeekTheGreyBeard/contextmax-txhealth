"""Minimal streaming client for SubQ Savant (OpenAI-compatible Chat Completions).

Docs: https://docs.subq.ai/using-the-api/generate-text/  (base URL https://api.subq.ai/v1,
POST /chat/completions, model subq-savant-1.4, 4M-token window shared by input and output).

Key handling: the API key is read ONLY from the environment (SUBQ_CONTEST_API_KEY, else
SUBQ_API_KEY). It is never printed, logged, written to disk, or included in exceptions;
every error string passes through scrub() first.
"""
import json, os, time
import requests

BASE_URL = os.environ.get("SUBQ_BASE_URL", "https://api.subq.ai/v1")
MODEL = "subq-savant-1.4"
ENV_KEYS = ("SUBQ_CONTEST_API_KEY", "SUBQ_API_KEY")


def _key():
    for k in ENV_KEYS:
        v = os.environ.get(k)
        if v:
            return v.strip()
    raise SystemExit(f"Set one of {', '.join(ENV_KEYS)} in the environment (the key is never read from files).")


def scrub(text):
    """Remove the API key (and anything that looks like a bearer token) from text."""
    s = str(text)
    for k in ENV_KEYS:
        v = os.environ.get(k)
        if v:
            s = s.replace(v.strip(), "[REDACTED]")
    import re
    return re.sub(r"(?i)bearer\s+\S+", "Bearer [REDACTED]", s)


class SavantError(RuntimeError):
    pass


def chat(messages, max_tokens=None, reasoning_effort=None, metadata=None, timeout=3600, on_progress=None,
         response_format=None):
    """Stream one chat completion. Returns dict(content, reasoning, usage, finish_reason, timings)."""
    body = {"model": MODEL, "messages": messages, "stream": True}
    if max_tokens:
        body["max_tokens"] = max_tokens
    if reasoning_effort:
        body["reasoning_effort"] = reasoning_effort
    if metadata:
        body["metadata"] = metadata
    if response_format:
        body["response_format"] = response_format
    headers = {"Authorization": "Bearer " + _key(), "Content-Type": "application/json",
               "Accept": "text/event-stream"}
    t0 = time.time()
    t_first = t_first_content = None
    content, reasoning = [], []
    usage, finish, done, resp_id = None, None, False, None
    try:
        with requests.post(f"{BASE_URL}/chat/completions", headers=headers, data=json.dumps(body),
                           stream=True, timeout=(60, timeout)) as r:
            if r.status_code != 200:
                raise SavantError(f"HTTP {r.status_code}: {scrub(r.text[:2000])}")
            for raw in r.iter_lines(decode_unicode=False):
                if not raw:
                    continue
                line = raw.decode("utf-8", "replace")
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    done = True
                    break
                ev = json.loads(data)
                if "error" in ev:
                    raise SavantError(scrub(json.dumps(ev["error"])[:2000]))
                resp_id = ev.get("id", resp_id)
                if ev.get("usage"):
                    usage = ev["usage"]
                for ch in ev.get("choices") or []:
                    d = ch.get("delta") or {}
                    if t_first is None and (d.get("reasoning") or d.get("content")):
                        t_first = time.time()
                    if d.get("reasoning"):
                        reasoning.append(d["reasoning"])
                    if d.get("content"):
                        if t_first_content is None:
                            t_first_content = time.time()
                        content.append(d["content"])
                    if ch.get("finish_reason"):
                        finish = ch["finish_reason"]
                if on_progress:
                    on_progress(len(reasoning), len(content))
    except requests.RequestException as e:
        raise SavantError(scrub(f"{type(e).__name__}: {e}")) from None
    t1 = time.time()
    if not done:
        # Docs: a stream that ends before data: [DONE] must be treated as failed.
        raise SavantError(f"stream ended before [DONE] (finish_reason={finish}); treat as failed")
    return {
        "id": resp_id,
        "content": "".join(content),
        "reasoning": "".join(reasoning),
        "usage": usage,
        "finish_reason": finish,
        "timings": {
            "total_s": round(t1 - t0, 2),
            "first_token_s": round(t_first - t0, 2) if t_first else None,
            "first_answer_token_s": round(t_first_content - t0, 2) if t_first_content else None,
        },
    }
