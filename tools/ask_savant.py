#!/usr/bin/env python3
"""Send a small task (instructions + attached files) to SubQ Savant and save the answer + usage.

    python tools/ask_savant.py NAME "instructions..." file1 [file2 ...] [--effort high]
Writes out-local/savant-tasks/NAME/{answer.md,usage.json}. Key read from env only (see src/savant.py).
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from savant import chat, scrub, SavantError

ap = argparse.ArgumentParser()
ap.add_argument("name"); ap.add_argument("instructions"); ap.add_argument("files", nargs="*")
ap.add_argument("--effort", default="high"); ap.add_argument("--max-tokens", type=int, default=60000)
a = ap.parse_args()
parts = [f'<FILE path="{f}">\n{open(f, encoding="utf-8").read()}\n</FILE>' for f in a.files]
msgs = [{"role": "system", "content": "You are a careful senior engineer and editor helping build an open-source research tool. Be concrete and brief."},
        {"role": "user", "content": "\n\n".join(parts + [a.instructions])}]
out = os.path.join("out-local", "savant-tasks", a.name); os.makedirs(out, exist_ok=True)
try:
    r = chat(msgs, max_tokens=a.max_tokens, reasoning_effort=a.effort)
except SavantError as e:
    print("FAILED:", scrub(e)); sys.exit(1)
open(os.path.join(out, "answer.md"), "w").write(r["content"])
json.dump({"task": a.name, "files": a.files, "usage": r["usage"], "timings": r["timings"], "finish": r["finish_reason"]},
          open(os.path.join(out, "usage.json"), "w"), indent=1)
print(json.dumps({"usage": r["usage"], "timings": r["timings"]}))
