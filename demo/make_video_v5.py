#!/usr/bin/env python3
"""Render demo-v5.mp4 (Rodney's review of v4, 2026-12-13).

    python demo/make_video_v5.py      # writes demo/demo-v5.mp4 (no network, no keys)

Changes from v4:
- Pacing: every scene is built in a short build phase, then HELD on its finished frame long enough to read:
  hold = max(4 s, words / 3.5) seconds, and for tables max(10 s, words / 3.5). The cross-walk scene shows each finding
  card as its own held slide.
- Corpus: the 3.5M-token corpus (83 sources) is the only corpus shown. The scenes that replayed the first demo run on
  the earlier 58-source, 2.09M-token set are replaced by a "One request" scene built from the Dec 12 full-context
  inventory run on the 3.5M corpus; the Dec 10 results scene (one row on the 2.09M set) and the two comparison scenes
  from the earlier demo are dropped. The Dec 12 full-context vs retrieval scene stays.
No audio, no captions.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_video as mv
import make_video_v3 as v3
from make_video import W, H, FPS, BG, FG, MUTED, ACC, GOOD, WARN, PANEL, base, ease, wrap, SANS, SANSB, SANSM, MONO, MONOB

ROOT = mv.ROOT
VT = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "retrieval", "video-table.json"), encoding="utf-8"))
INV = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "inventory-full", "stats.json"), encoding="utf-8"))
INVG = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "inventory-full", "grade.json"), encoding="utf-8"))
WORDS_PER_SEC = 3.5


def hold_for(words, table=False):
    return max(10.0 if table else 4.0, words / WORDS_PER_SEC)


def s_corpus(t, s):
    im = v3.s_corpus(t, s)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.rectangle((100, 745, W - 60, 845), fill=BG)
    d.rectangle((W - 200, 30, W - 60, 90), fill=BG)
    d.text((W - 100, 84), "2 / 6", font=SANS(30), fill=MUTED, anchor="ra")   # remove "The next scenes replay the first demo run, ... 2.09M ..."
    return im


def s_run35(t, s):
    """Dec 12 full-context inventory run on the 3.5M corpus (runs/2026-12-12/inventory-full/stats.json)."""
    im, d = base("One request: the whole 3.5M-token corpus", "3 / 6")
    d.rounded_rectangle((100, 170, W - 100, 900), 18, fill=PANEL)
    for i, c in enumerate([(240, 96, 90), (240, 190, 80), (90, 200, 110)]):
        d.ellipse((130 + i * 34, 192, 152 + i * 34, 214), fill=c)
    mono = MONO(30); y = 250
    cmd = "$ python tools/rerun/run_inventory.py inventory-full   # inventory every deadline in the corpus"
    k = int(len(cmd) * min(1, t * 4))
    d.text((140, y), cmd[:k], font=mono, fill=FG)
    pt = INV["usage"]["prompt_tokens"]; ct = INV["usage"]["completion_tokens"]
    total = INV["timings"]["total_s"]; first = INV["timings"]["first_token_s"]
    if t > 0.25:
        d.text((140, y + 50), f"sources={INV['sources']}  prompt_chars={INV['prompt_chars']:,}  model={INV['model']}  effort=high", font=mono, fill=MUTED)
        d.text((140, y + 95), "POST api.subq.ai/v1/chat/completions  stream=true  (key from env, never shown)", font=mono, fill=MUTED)
    if t > 0.3:
        tt = ease((t - 0.3) / 0.55) * total
        mm, ss = divmod(int(tt), 60)
        phase = f"reading {pt / 1e6:.2f}M tokens of law..." if tt < first else "writing the cited inventory..."
        d.text((140, y + 170), f"elapsed {mm:02d}:{ss:02d}   {phase}", font=MONOB(34), fill=WARN if tt < first else GOOD)
        bw = W - 380
        d.rounded_rectangle((140, y + 240, 140 + bw, y + 280), 8, outline=MUTED, width=2)
        d.rounded_rectangle((140, y + 240, 140 + int(bw * tt / total), y + 280), 8, fill=ACC)
        d.text((W - 140, y + 300), "time-lapse", font=SANS(26), fill=MUTED, anchor="ra")
    if t > 0.87:
        d.text((140, y + 360), f"finish=stop  input_tokens={pt:,}  output_tokens={ct:,}", font=mono, fill=FG)
        d.text((140, y + 405), f"deadlines listed={INVG['listed']}  key deadlines found: {INVG['found']}/{INVG['of']}  "
               f"citations verbatim: {INVG['verbatim']}/{INVG['citations']}", font=mono, fill=GOOD)
    return im


def card(idx):
    def f(t, s):
        return mv.s_output(idx / 6 + 0.001, s)
    return f


def s_dec12(t, s):
    im, d = base("Dec 12 results: full context vs. strong retrieval, 3.5M-token corpus")
    cols = VT["cols"]
    x = [110, 760, 960, 1110, 1260, 1410, 1560, 1710]
    y = 180
    for i, c in enumerate(cols):
        d.text((x[i], y), c, font=SANSB(28), fill=ACC if i == 1 else FG)
    y += 58
    n = int(len(VT["rows"]) * min(1, 0.2 + t * 1.8)) + 1
    for r in VT["rows"][:n]:
        d.line((110, y - 12, W - 110, y - 12), fill=(50, 58, 74), width=2)
        for i, v in enumerate(r):
            d.text((x[i], y), v, font=SANSM(28) if i else SANS(28), fill=GOOD if i == 1 else FG)
        y += 56
    y = wrap(d, (110, y + 14), VT["legend"], SANS(26), MUTED, W - 220)
    y = wrap(d, (110, y + 10), VT["takeaway"], SANSM(30), WARN, W - 220)
    return im


# (name, build seconds, hold seconds, fn(t_build))
SCENES = [
    ("title", 2, hold_for(31), v3.s_title),
    ("problem", 6, hold_for(100), v3.s_problem),
    ("corpus", 4, hold_for(50), s_corpus),
    ("run", 7, hold_for(60), s_run35),
    ("trap", 0, hold_for(112), mv.s_trap),
] + [(f"finding {i + 1}", 0, hold_for(n), card(i)) for i, n in enumerate([64, 117, 137, 146, 130, 123])] + [  # F1, F3, F9, F12, F10, F11
    ("second document", 0, hold_for(118), mv.s_second),
    ("dec 12 results", 5, hold_for(150, table=True), s_dec12),
    ("close", 0, hold_for(33), mv.s_close),
]


def main():
    out = os.path.join(ROOT, "demo", "demo-v5.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    total = 0
    for name, b, h, fn in SCENES:
        nb, nh = int(round(b * FPS)), int(round(h * FPS)); n = nb + nh; total += n
        last = None; final = fn(1, b + h)
        for i in range(n):
            if i < nb:
                if i % 2 == 0 or last is None:
                    last = fn(i / max(1, nb - 1) * 0.999, b)
                im = last
            else:
                im = final
            fade = min(1, i / 6, (n - 1 - i) / 6)
            im = im if fade >= 1 else mv.Image.blend(mv.Image.new("RGB", (W, H), BG), im, max(0, fade))
            p.stdin.write(im.tobytes())
        print(f"{name}: build {b}s hold {h:.1f}s", file=sys.stderr)
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg failed with exit code {p.returncode}")
    print("wrote", out, "duration", round(total / FPS, 1), "s")


if __name__ == "__main__":
    main()
