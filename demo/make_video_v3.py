#!/usr/bin/env python3
"""Render demo-v3.mp4: the original demo (first 2.09M-token run on a fictional plan) plus the 3.5M-token results.

    python demo/make_video_v3.py          # writes demo/demo-v3.mp4 (no network, no keys)

Reuses the scenes in make_video.py; changes the title and corpus scenes to the 3.5M corpus, shows the problem
scene's first lines at once (the old cut had a ~1.6 s near-black stretch there), and adds a results scene with the
numbers from README.md ("The honest result").
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_video as mv
from make_video import W, H, FPS, BG, FG, MUTED, ACC, GOOD, WARN, base, ease, wrap, SANS, SANSB, SANSM

ROOT = mv.ROOT
MAN = json.load(open(os.path.join(ROOT, "corpus", "manifest.json"), encoding="utf-8"))
API_TOKENS_35 = 3_499_323   # API-reported prompt tokens of a full-context request on layers 1-3 (docs/checker-evaluation.md)


def s_title(t, s):
    im, d = base()
    a = ease(t * 6)
    c = tuple(int(BG[i] + (FG[i] - BG[i]) * a) for i in range(3))
    d.text((W / 2, 380), "Texas Hospital District Reg Cross-Walk", font=SANSB(84), fill=c, anchor="mm")
    d.text((W / 2, 490), "One document in. The whole rulebook in one request. A cited cross-walk out.", font=SANS(42), fill=c, anchor="mm")
    d.text((W / 2, 600), f"{API_TOKENS_35:,} tokens of federal + Texas law in a single SubQ Savant call", font=SANSM(36), fill=ACC if a > .5 else c, anchor="mm")
    return im


_orig_problem = mv.s_problem
def s_problem(t, s):
    return _orig_problem(min(1, 0.25 + t), s)   # start with several lines visible


def s_corpus(t, s):
    im, d = base("The corpus: public law only", "2 / 7")
    names = {1: "Federal: HIPAA, Part 2, ONC HTI-1..5, CMS, CoPs, 1557, ADA", 2: "Texas privacy, AI in health care, consent, telehealth",
             3: "Texas hospital-district, open-government, contracting, records law"}
    layers = [(names[L], sum(e["tokens"] for e in MAN if e["layer"] == L), sum(1 for e in MAN if e["layer"] == L)) for L in (1, 2, 3)]
    mx = max(l[1] for l in layers); x0, y0, wmax = 110, 230, 1300
    for i, (name, tok, files) in enumerate(layers):
        y = y0 + i * 150
        frac = ease(t * 2 - i * 0.2)
        d.text((x0, y), name, font=SANSM(36), fill=FG)
        d.rounded_rectangle((x0, y + 52, x0 + max(8, int(wmax * tok / mx * frac)), y + 100), 10, fill=ACC)
        d.text((x0 + wmax + 40, y + 56), f"{tok:,} tokens · {files} files", font=SANS(32), fill=MUTED)
    tot = sum(l[1] for l in layers)
    d.text((x0, y0 + 460), f"Total ≈ {tot:,} tokens (estimate; API: {API_TOKENS_35:,}) · window {mv.D['context_window']:,} · no chunking",
           font=SANSM(34), fill=GOOD)
    d.text((x0, y0 + 520), "The next scenes replay the first demo run, on the earlier 2.09M-token core of this corpus.", font=SANS(30), fill=MUTED)
    return im


ROWS = [  # README.md, "The honest result"
    ("Ten policies, 2.09M corpus (of 69)", "64.5", "63", "55.5", "46.5", "44", "37"),
    ("Ten chapters, 3.5M corpus (of 69)", "58.5", "59.5", "52.5", "44.5", "39.5", "29.5"),
    ("Three manuals, 3.5M, attributed (of 69)", "38.5", "35", "31", "29.5", "25.5", "20"),
    ("Deadline inventory, no document (of 49)", "39", "39", "30", "24", "19", "5"),
    ("What-if: Security Rule adopted (of 37)", "16 / 15", "11", "12", "13", "16", "12"),
    ("What-if: Privacy Rule in effect (of 19)", "9 / 7", "10", "6", "8", "7", "6"),
]


def s_results(t, s):
    im, d = base("At 3.5M tokens: full context vs. strong retrieval")
    cols = ["Test", "Full context", "A1 512k", "A1 128k", "H 128k", "A1 32k", "H 32k"]
    x = [110, 860, 1060, 1240, 1410, 1580, W - 110]
    y = 190
    for i, c in enumerate(cols):
        d.text((x[i], y), c, font=SANSB(30), fill=ACC if i == 1 else FG, anchor="ra" if i == len(cols) - 1 else "la")
    y += 64
    n = int(len(ROWS) * min(1, 0.2 + t * 1.8)) + 1
    for r in ROWS[:n]:
        d.line((110, y - 12, W - 110, y - 12), fill=(50, 58, 74), width=2)
        for i, v in enumerate(r):
            d.text((x[i], y), v, font=SANSM(30) if i else SANS(30), fill=GOOD if i == 1 else FG, anchor="ra" if i == len(r) - 1 else "la")
        y += 62
    y = wrap(d, (110, y + 16), "H = hybrid retrieval (BGE-M3 + BM25 + reranker). A1 = H with search queries Savant plans first.", SANS(28), MUTED, W - 220)
    y = wrap(d, (110, y + 10), "At 32k-128k budgets full context leads every policy review and the inventory, with no retrieval stack. "
             "A Savant-planned 512k retriever (about 1/7 of the corpus) ties it. What-if tests were close.", SANSM(32), WARN, W - 220)
    return im


SCENES = [(3, s_title), (10, s_problem), (7, s_corpus), (8, mv.s_run), (12, mv.s_trap), (12, mv.s_output), (12, mv.s_compare),
          (9, mv.s_second), (14, s_results), (5, mv.s_close)]


def main():
    out = os.path.join(ROOT, "demo", "demo-v3.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for secs, fn in SCENES:
        n = int(secs * FPS); last = None
        for i in range(n):
            t = i / max(1, n - 1)
            if i % 2 == 0 or last is None:
                last = fn(t, secs)
            fade = min(1, i / 8, (n - 1 - i) / 8)
            im = last if fade >= 1 else mv.Image.blend(mv.Image.new("RGB", (W, H), BG), last, max(0, fade))
            p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg failed with exit code {p.returncode}")
    print("wrote", out, "duration", sum(s for s, _ in SCENES), "s")


if __name__ == "__main__":
    main()
