#!/usr/bin/env python3
"""Tiny auth/endpoint check against SubQ Savant (a few hundred tokens). Prints no secrets."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from savant import chat, scrub, SavantError, MODEL, BASE_URL

msgs = [
    {"role": "system", "content": "Answer only from the text provided. Quote the exact words you rely on."},
    {"role": "user", "content": "TEXT: \"Sec. 183.002(a). A covered entity shall ensure that electronic health records "
     "... are physically maintained in the United States or a territory of the United States.\"\n\n"
     "QUESTION: In one sentence, where must the records be physically maintained? Include a short quote."},
]
try:
    r = chat(msgs, max_tokens=4000, reasoning_effort="low")
except SavantError as e:
    print("SMOKE FAILED:", scrub(e)); sys.exit(1)
out = {"endpoint": BASE_URL + "/chat/completions", "model": MODEL, "finish_reason": r["finish_reason"],
       "usage": r["usage"], "timings": r["timings"], "answer": r["content"]}
os.makedirs("out-local", exist_ok=True)
json.dump(out, open("out-local/smoke.json", "w"), indent=1)
print(json.dumps(out, indent=1))
