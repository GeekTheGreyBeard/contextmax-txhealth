#!/usr/bin/env python3
"""Print estimated token counts (tiktoken cl100k_base) for every file under corpus/. Estimate only."""
import glob, os, tiktoken
enc = tiktoken.get_encoding("cl100k_base")
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
total = 0
for f in sorted(glob.glob(os.path.join(root, "corpus", "*.md"))):
    if os.path.basename(f) == "MANIFEST.md":
        continue
    n = len(enc.encode(open(f, encoding="utf-8").read(), disallowed_special=()))
    total += n
    print(f"{n:>10,}  {os.path.basename(f)}")
print(f"{total:>10,}  TOTAL (estimate)")
