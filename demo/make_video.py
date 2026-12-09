#!/usr/bin/env python3
"""Render the ~78 s demo video (1920x1080, 30 fps, H.264) from real run outputs. No network, no keys.

    python demo/make_video.py            # reads samples/demo-output/*.json and demo/video_data.json
Writes demo/demo.mp4. Frames are drawn with Pillow and piped to ffmpeg.
"""
import json, os, subprocess, textwrap
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, FPS = 1920, 1080, 30
G = "/usr/share/fonts/truetype/sand-box/google/"
from functools import lru_cache
if not os.path.isdir(G):
    raise SystemExit(f"font directory not found: {G}")


@lru_cache(maxsize=None)
def F(name, size): return ImageFont.truetype(G + name, size)
SANS = lambda s: F("Fira Sans/FiraSans-Regular.ttf", s)
SANSB = lambda s: F("Fira Sans/FiraSans-Bold.ttf", s)
SANSM = lambda s: F("Fira Sans/FiraSans-Medium.ttf", s)
MONO = lambda s: F("IBM Plex Mono/IBMPlexMono-Regular.ttf", s)
MONOB = lambda s: F("IBM Plex Mono/IBMPlexMono-Bold.ttf", s)

BG, FG, MUTED = (14, 18, 26), (232, 236, 242), (140, 150, 168)
ACC, GOOD, BAD, WARN, PANEL = (110, 168, 255), (88, 200, 130), (240, 100, 100), (240, 190, 90), (26, 32, 44)

D = json.load(open(os.path.join(ROOT, "demo", "video_data.json")))
RES = json.load(open(os.path.join(ROOT, "samples", "demo-output", "ai-scribe-plan", "full-context.json")))


def ease(t): return 0 if t <= 0 else 1 if t >= 1 else t * t * (3 - 2 * t)


def base(title=None, step=None):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    if title:
        d.text((100, 70), title, font=SANSB(54), fill=FG)
    if step:
        d.text((W - 100, 84), step, font=SANS(30), fill=MUTED, anchor="ra")
    d.text((100, H - 60), "Fictional demo document. Research tool, not legal advice. Powered by SubQ.", font=SANS(24), fill=MUTED)
    return im, d


def wrap(d, xy, text, font, fill, width_px, line_h=None):
    x, y = xy
    words, line = text.split(), ""
    line_h = line_h or int(font.size * 1.35)
    for w in words:
        t = (line + " " + w).strip()
        if d.textlength(t, font=font) > width_px and line:
            d.text((x, y), line, font=font, fill=fill); y += line_h; line = w
        else:
            line = t
    if line:
        d.text((x, y), line, font=font, fill=fill); y += line_h
    return y


# ---------------- scenes: each is (seconds, draw(t in [0,1], frame_seconds)) ----------------
def s_title(t, s):
    im, d = base()
    a = ease(t * 3)
    c = tuple(int(BG[i] + (FG[i] - BG[i]) * a) for i in range(3))
    d.text((W / 2, 380), "Texas Hospital District Reg Cross-Walk", font=SANSB(84), fill=c, anchor="mm")
    d.text((W / 2, 490), "One document in. The whole rulebook in one request. A cited cross-walk out.", font=SANS(42), fill=c, anchor="mm")
    d.text((W / 2, 600), f"{D['full_prompt_tokens']:,} tokens of federal + Texas law in a single SubQ Savant call", font=SANSM(36), fill=ACC if a > .5 else c, anchor="mm")
    return im


def s_problem(t, s):
    im, d = base("The problem", "1 / 7")
    y = 190
    lines = [
        ("A Texas hospital district wants to roll out an AI note-taking tool.", FG),
        ("A HIPAA-only review says: BAA signed, encryption on, risk analysis done. Ship it.", FG),
        ("But Texas adds its own rules on top, spread across many codes:", FG),
        ("  • SB 1188: health records must stay in the U.S.; clinicians must review AI records", ACC),
        ("  • TRAIGA: tell patients when AI is used in their care (and who is even covered?)", ACC),
        ("  • Public Information Act, Open Meetings Act, records retention, AG breach notice", ACC),
        ("  • plus the district's own enabling act", ACC),
        ("The answers live in the connections between documents hundreds of thousands of tokens apart.", WARN),
    ]
    n = int(len(lines) * min(1, t * 1.6)) + 1
    for txt, col in lines[:n]:
        y = wrap(d, (110, y), txt, SANS(40), col, 1700) + 18
    return im


def s_corpus(t, s):
    im, d = base("The corpus: public law only", "2 / 7")
    layers = D["layers"]
    tot = sum(l[1] for l in layers); mx = max(l[1] for l in layers)
    x0, y0, wmax = 110, 230, 1300
    for i, (name, tok, files) in enumerate(layers):
        y = y0 + i * 150
        frac = ease(t * 2 - i * 0.2)
        d.text((x0, y), name, font=SANSM(36), fill=FG)
        d.rounded_rectangle((x0, y + 52, x0 + max(8, int(wmax * tok / mx * frac)), y + 100), 10, fill=ACC)
        d.text((x0 + wmax + 40, y + 56), f"{tok:,} tokens · {files} files", font=SANS(32), fill=MUTED)
    d.text((x0, y0 + len(layers) * 150 + 10), f"Total ≈ {tot:,} tokens (estimate) · Savant window: {D['context_window']:,} tokens · no chunking, no retrieval",
           font=SANSM(34), fill=GOOD)
    return im


def s_run(t, s):
    im, d = base("One request", "3 / 7")
    d.rounded_rectangle((100, 170, W - 100, 900), 18, fill=PANEL)
    for i, c in enumerate([(240, 96, 90), (240, 190, 80), (90, 200, 110)]):
        d.ellipse((130 + i * 34, 192, 152 + i * 34, 214), fill=c)
    mono = MONO(30)
    cmd = "$ python src/analyze.py samples/fictional-hospital-district-ai-scribe-rollout-plan.md"
    k = int(len(cmd) * min(1, t * 4))
    y = 250
    d.text((140, y), cmd[:k], font=mono, fill=FG)
    if t > 0.25:
        d.text((140, y + 50), f"sources={D['full_sources']}  prompt_chars={D['full_prompt_chars']:,}  model={D['model']}  effort=high", font=mono, fill=MUTED)
        d.text((140, y + 95), "POST api.subq.ai/v1/chat/completions  stream=true  (key from env, never shown)", font=mono, fill=MUTED)
    total = D["full_seconds"]; first = D["full_first_token_s"]
    if t > 0.3:
        tt = ease((t - 0.3) / 0.55) * total
        mm, ss = divmod(int(tt), 60)
        phase = f"reading {D['full_prompt_tokens']/1e6:.2f}M tokens of law..." if tt < first else "writing the cited cross-walk..."
        d.text((140, y + 170), f"elapsed {mm:02d}:{ss:02d}   {phase}", font=MONOB(34), fill=WARN if tt < first else GOOD)
        bw = W - 380
        d.rounded_rectangle((140, y + 240, 140 + bw, y + 280), 8, outline=MUTED, width=2)
        d.rounded_rectangle((140, y + 240, 140 + int(bw * tt / total), y + 280), 8, fill=ACC)
        d.text((W - 140, y + 300), "time-lapse", font=SANS(26), fill=MUTED, anchor="ra")
    if t > 0.87:
        d.text((140, y + 360), f"finish=stop  input_tokens={D['full_prompt_tokens']:,}  output_tokens={D['full_completion_tokens']:,}", font=mono, fill=FG)
        d.text((140, y + 405), f"findings={D['full_findings']}  quotes verified verbatim: {D['full_exact']}/{D['full_total_cites']}", font=mono, fill=GOOD)
    return im


def finding_card(d, y, f, maxq=2, max_y=820):
    col = {"conflict": BAD, "texas_stricter": WARN, "gap": WARN, "applicability_question": ACC, "consistent": GOOD}.get(f["category"], FG)
    d.text((140, y), f"{f['id']}  {f['topic']}", font=SANSB(36), fill=FG)
    d.text((W - 140, y + 4), f["category"].replace("_", " "), font=SANSM(30), fill=col, anchor="ra")
    y = wrap(d, (140, y + 56), "Plan says: \u201c" + f["plan_quote"][:180] + "\u201d", SANS(28), MUTED, W - 300) + 6
    for c in (f.get("texas_citations", []) + f.get("federal_citations", []))[:maxq]:
        if y > max_y:
            break
        ok = c.get("check", {}).get("quote") in ("exact", "near")
        d.text((160, y), ("✓ " if ok else "✗ ") + c["section"] + ("   (quote found verbatim)" if ok else ""), font=MONOB(28), fill=GOOD if ok else BAD)
        y = wrap(d, (200, y + 40), "\u201c" + c["quote"][:220] + "\u201d", SANS(27), FG, W - 380) + 14
    return y + 24


def s_output(t, s):
    im, d = base("The cited cross-walk", "5 / 7")
    ids = D["show_findings"]
    fs = [f for f in RES["findings"] if f["id"] in ids]
    if not fs:
        return im
    idx = min(len(fs) - 1, int(t * len(fs)))
    f = fs[idx]
    d.rounded_rectangle((100, 160, W - 100, 960), 18, fill=PANEL)
    y = finding_card(d, 200, f, 3)
    d.text((140, 900), f"{idx + 1} of {len(fs)} shown · {D['full_findings']} findings total · every quote checked against the corpus file",
           font=SANS(28), fill=MUTED)
    return im


def s_trap(t, s):
    im, d = base("The trap a HIPAA-only check never sees", "4 / 7")
    d.rounded_rectangle((100, 170, W - 100, 930), 18, fill=PANEL)
    y = 210
    y = wrap(d, (140, y), "The plan claims the district's website notice satisfies TRAIGA. Savant found the definition that matters in a different chapter, and flagged it for counsel:", SANS(36), FG, W - 300) + 20
    d.text((160, y), "✓ Bus. & Com. Code §552.001(3)", font=MONOB(32), fill=GOOD); y += 52
    y = wrap(d, (160, y), "\u201cGovernmental entity\u201d ... does not include \u201ca hospital district created under the Health and Safety Code or Article IX, Texas Constitution\u201d", SANS(34), WARN, W - 360) + 20
    d.text((160, y), "✓ Bus. & Com. Code §552.051(f)", font=MONOB(32), fill=GOOD); y += 52
    y = wrap(d, (160, y), "\u201cthe provider of the service or treatment shall provide the disclosure under Subsection (b) to the recipient of the service or treatment...\u201d", SANS(34), FG, W - 360) + 20
    wrap(d, (140, y + 10), "Result: the exclusion does not remove the provider disclosure duty. Item sent to attorney review.", SANSM(36), ACC, W - 300)
    return im


def s_compare(t, s):
    im, d = base("Same model, same document: full context vs. retrieval", "6 / 7")
    rows = D["compare_rows"]
    cols = D["compare_cols"]
    x = [110, 820, 1260, W - 110]
    y = 200
    for i, c in enumerate(cols):
        d.text((x[i], y), c, font=SANSB(32), fill=ACC if i == 1 else FG, anchor="ra" if i == len(cols) - 1 else "la")
    y += 70
    n = int(len(rows) * min(1, t * 1.8)) + 1
    for r in rows[:n]:
        d.line((110, y - 12, W - 110, y - 12), fill=(50, 58, 74), width=2)
        for i, v in enumerate(r):
            d.text((x[i], y), str(v), font=SANSM(32) if i else SANS(32), fill=FG if i != 1 else GOOD,
                   anchor="ra" if i == len(r) - 1 else "la")
        y += 66
    wrap(d, (110, y + 20), D["compare_note"], SANS(30), MUTED, W - 220)
    return im


def s_second(t, s):
    im, d = base("A second, unscripted document", "7 / 7")
    y = 200
    for line, col in D["second_lines"]:
        y = wrap(d, (110, y), line, SANS(38), {"fg": FG, "good": GOOD, "warn": WARN, "acc": ACC, "muted": MUTED}.get(col, FG), 1700) + 16
    return im


def s_close(t, s):
    im, d = base()
    d.text((W / 2, 360), "Texas Hospital District Reg Cross-Walk", font=SANSB(72), fill=FG, anchor="mm")
    d.text((W / 2, 470), D.get("repo_url", "Code and corpus: link in the post"), font=MONO(40), fill=ACC, anchor="mm")
    d.text((W / 2, 560), "Powered by SubQ  ·  #BuiltWithSavant  ·  #GreyBeardLabs", font=SANS(38), fill=FG, anchor="mm")
    d.text((W / 2, 660), "Research tool, not legal advice. Makes no compliance or certification claim.", font=SANS(32), fill=MUTED, anchor="mm")
    d.text((W / 2, 710), "All documents shown are fictional. No patient data.", font=SANS(32), fill=MUTED, anchor="mm")
    return im


SCENES = [(3, s_title), (10, s_problem), (7, s_corpus), (8, s_run), (12, s_trap), (12, s_output), (12, s_compare), (9, s_second), (5, s_close)]


def main():
    out = os.path.join(ROOT, "demo", "demo.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    for secs, fn in SCENES:
        n = int(secs * FPS)
        last = None
        for i in range(n):
            t = i / max(1, n - 1)
            # re-draw at 15 fps (each image used for 2 frames) to keep rendering quick
            if i % 2 == 0 or last is None:
                last = fn(t, secs)  # redraw at 15 fps; fades applied per frame (Savant review)
            fade = min(1, i / 8, (n - 1 - i) / 8)
            im = last if fade >= 1 else Image.blend(Image.new("RGB", (W, H), BG), last, max(0, fade))
            p.stdin.write(im.tobytes())
    p.stdin.close()
    p.wait()
    if p.returncode:
        raise SystemExit(f"ffmpeg failed with exit code {p.returncode}")
    print("wrote", out, "duration", sum(s for s, _ in SCENES), "s")


if __name__ == "__main__":
    main()
