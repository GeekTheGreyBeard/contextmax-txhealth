#!/usr/bin/env python3
"""Render demo-v4.mp4: demo-v3 plus the 2026-12-12 reruns (full context vs. H / A1 retrieval on the Dec 12 tests).

    python demo/make_video_v4.py      # writes demo/demo-v4.mp4 (no network, no keys)

Numbers come from runs/2026-12-12/retrieval/video-table.json (built from summary.json by the same grading run).
The Dec 10 results scene is kept and labelled as Dec 10; the new scene follows it."""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_video as mv
import make_video_v3 as v3
from make_video import W, H, FPS, BG, FG, MUTED, ACC, GOOD, WARN, base, wrap, SANS, SANSB, SANSM

ROOT = mv.ROOT
VT = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "retrieval", "video-table.json"), encoding="utf-8"))


def s_dec10(t, s):
    im = v3.s_results(t, s)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((W - 420, 40, W - 110, 100), 12, fill=(40, 48, 64))
    d.text((W - 265, 70), "Dec 10 runs", font=SANSB(32), fill=WARN, anchor="mm")
    return im


def s_dec12(t, s):
    im, d = base("Dec 12 rerun: same tests, full context vs. strong retrieval")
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


SCENES = [(3, v3.s_title), (9, v3.s_problem), (6, v3.s_corpus), (7, mv.s_run), (10, mv.s_trap), (10, mv.s_output), (9, mv.s_compare),
          (7, mv.s_second), (10, s_dec10), (16, s_dec12), (4, mv.s_close)]


def main():
    out = os.path.join(ROOT, "demo", "demo-v4.mp4")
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
