#!/usr/bin/env python3
"""Offline dry run: assemble the single long-context request and report an estimated token count.

No network calls, no credentials.
    python src/build_prompt.py samples/fictional-hospital-district-ai-scribe-rollout-plan.md > out-local/prompt.txt
    python src/build_prompt.py DOC.md --layers 1 2 3 4     # include local-only district pages if present
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from prompt import build

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("document")
    ap.add_argument("--layers", nargs="*", type=int, default=[1, 2, 3])
    a = ap.parse_args()
    system, user, ids = build(open(a.document, encoding="utf-8").read(), a.layers)
    text = system + "\n\n" + user
    try:
        import tiktoken
        n = len(tiktoken.get_encoding("cl100k_base").encode(text, disallowed_special=()))
        print(f"[estimate] {len(ids)} sources, ~{n:,} tokens (tiktoken cl100k_base; not Savant's tokenizer)", file=sys.stderr)
    except ImportError:
        pass
    sys.stdout.write(text)

if __name__ == "__main__":
    main()
