#!/usr/bin/env python3
"""Render the narrated demos (Rodney, 2026-12-13): short on-screen headlines, numbers and charts; the voice carries the story.

    .venv/bin/python demo/make_video_narrated.py x     # demo/demo-x.mp4   (X cut, Dec 12 3.5M runs only)
    .venv/bin/python demo/make_video_narrated.py v6    # demo/demo-v6.mp4  (long demo)

Narration: demo/narration/<segment>.mp3 (ElevenLabs, script in demo/narration/script.json). Each scene lasts
lead-in + its clip + a short pause. Audio is padded per scene, joined, loudness-normalized to -16 LUFS (two-pass
loudnorm) and muxed as AAC. Charts: demo/assets/chart-*.png from tools/charts/make_charts.py. No model calls, no keys.
"""
import json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_video as mv
from make_video import W, H, FPS, BG, FG, MUTED, ACC, GOOD, WARN, PANEL, base, wrap, SANS, SANSB, SANSM, MONO, MONOB
from PIL import Image, ImageDraw

ROOT = mv.ROOT
NAR = os.path.join(ROOT, "demo", "narration")
SCRIPT = json.load(open(os.path.join(NAR, "script.json"), encoding="utf-8"))
sys.path.insert(0, os.path.join(ROOT, "src"))
from verify import check_quote  # noqa: E402
R = os.path.join(ROOT, "runs", "2026-12-12")
INV = json.load(open(os.path.join(R, "inventory-full", "result.json"), encoding="utf-8"))
STATS = json.load(open(os.path.join(R, "inventory-full", "stats.json"), encoding="utf-8"))
GRADE = json.load(open(os.path.join(R, "inventory-full", "grade.json"), encoding="utf-8"))
POWER = (10, 95, 214)
LEAD, PAUSE = 0.35, 0.85


def clock(section_part, source):
    c = next(c for c in INV["clocks"] if section_part in c["section"] and c["source_id"] == source)
    st, _ = check_quote(c["source_id"], c["quote"])
    assert st in ("exact", "near"), (c["section"], st)
    return c


TX_ACCESS = clock("181.102", "L2-tx-hsc-ch181-medical-records-privacy")
HIPAA_ACCESS = clock("164.524(b)(2)(i)", "L1-fed-ecfr-45cfr164")
CYBER = clock("2063.302(a)(2)", "L2-tx-gov-ch2063-texas-cyber-command")
PARENT = clock("183.006", "L2-tx-hsc-ch183-electronic-health-records-sb1188")


def center(d, y, text, font, fill):
    d.text((W / 2, y), text, font=font, fill=fill, anchor="mm")


def s_title(t):
    im, d = base()
    center(d, 380, "Texas Hospital District", SANSB(96), FG)
    center(d, 490, "Reg Cross-Walk", SANSB(96), ACC)
    center(d, 640, "One document in  ·  the whole rulebook in one request  ·  a cited cross-walk out", SANS(40), FG)
    center(d, 760, "Powered by SubQ", SANSM(44), ACC)
    return im


def s_problem(t):
    im, d = base("HIPAA is not the whole rulebook")
    chips = ["Records-request deadlines", "Breach & cyber-incident notices", "Retention rules", "U.S.-only storage for health records"]
    for i, c in enumerate(chips):
        x0, y0 = 160 + (i % 2) * 820, 260 + (i // 2) * 270
        d.rounded_rectangle((x0, y0, x0 + 760, y0 + 210), 22, fill=PANEL, outline=ACC, width=3)
        d.text((x0 + 380, y0 + 105), c, font=SANSM(44), fill=FG, anchor="mm")
    center(d, 880, "Texas law that HIPAA-only checks miss", SANS(40), WARN)
    return im


def big_stats(title, items, foot=None, foot_col=WARN):
    im, d = base(title)
    n = len(items); colw = (W - 200) // n
    for i, (num, lab, col) in enumerate(items):
        cx = 100 + colw * i + colw // 2
        d.text((cx, 470), num, font=SANSB(170), fill=col, anchor="mm")
        d.text((cx, 640), lab, font=SANS(42), fill=FG, anchor="mm")
    if foot:
        center(d, 860, foot, SANSM(40), foot_col)
    return im


def s_corpus(t):
    return big_stats("The whole rulebook", [("83", "federal + Texas sources", ACC), ("~3.5M", "tokens", ACC), ("1", "request", GOOD)],
                     "All of it in SubQ Savant's context at once")


def s_request(t):
    pt = STATS["usage"]["prompt_tokens"]
    return big_stats("One full-context request", [(f"{pt / 1e6:.1f}M", "tokens in", ACC), (f"{GRADE['found']}/{GRADE['of']}", "key deadlines found", GOOD),
                                                   (f"{GRADE['verbatim']}/{GRADE['citations']}", "quotes verified verbatim", GOOD)],
                     "Every quote checked word for word against the source")


def versus(title, left, right, foot):
    im, d = base(title)
    for i, (head, big, sub, cite, col) in enumerate([left, right]):
        x0 = 120 + i * 860
        d.rounded_rectangle((x0, 190, x0 + 820, 830), 22, fill=PANEL)
        d.text((x0 + 410, 260), head, font=SANSB(48), fill=col, anchor="mm")
        fs = 120
        while d.textlength(big, font=SANSB(fs)) > 740: fs -= 4
        d.text((x0 + 410, 450), big, font=SANSB(fs), fill=FG, anchor="mm")
        wrap(d, (x0 + 50, 560), sub, SANS(38), FG, 720)
        d.text((x0 + 50, 770), cite, font=MONO(26), fill=MUTED)
    center(d, 910, foot, SANSM(40), WARN)
    return im


def s_find1(t):
    return versus("Records request deadline",
                  ("HIPAA", "30 days", "to act on a patient's request for access", HIPAA_ACCESS["section"], ACC),
                  ("Texas", "15 business days", "when the record is electronic", TX_ACCESS["section"], GOOD),
                  "A HIPAA-only review would miss this")


def s_find2(t):
    return versus("More Texas-only duties, same request",
                  ("Cyber incident", "48 hours", "local government notifies the Texas Cyber Command", CYBER["section"], GOOD),
                  ("Parent access", "Immediately", "complete access to a minor's EHR, unless law or a court order restricts it", PARENT["section"], GOOD),
                  "Found in the same single request over the whole corpus")


def s_checker(t):
    return big_stats("Policy checkers, scored out of 19", [("16", "A1 512k", ACC), ("15.5", "H 512k", ACC), ("13.5", "full context*", POWER)],
                     "* after one repair.  Retrieval checkers' control scores rose too.")


def s_takeaway(t):
    im, d = base("When does full context win?")
    rows = [("Full context", "many questions on the same corpus, warm cache; no retrieval stack to build and tune", GOOD),
            ("Planned retrieval, 512k", "sporadic questions: cheaper, about the same quality", ACC),
            ("Highest score", "available at roughly 8x the price", WARN)]
    y = 230
    for head, body, col in rows:
        d.rounded_rectangle((120, y, W - 120, y + 190), 20, fill=PANEL)
        d.text((170, y + 40), head, font=SANSB(50), fill=col)
        wrap(d, (170, y + 110), body, SANS(38), FG, W - 400)
        y += 230
    return im


def box(d, xy, text, fill=PANEL, outline=ACC, font=None, col=FG):
    d.rounded_rectangle(xy, 18, fill=fill, outline=outline, width=3)
    x0, y0, x1, y1 = xy
    lines = text.split("\n"); f = font or SANSM(34); lh = int(f.size * 1.25)
    y = (y0 + y1) / 2 - lh * (len(lines) - 1) / 2
    for ln in lines:
        d.text(((x0 + x1) / 2, y), ln, font=f, fill=col, anchor="mm"); y += lh


def arrow(d, a, b, col=MUTED):
    d.line((a, b), fill=col, width=5)
    import math
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for s in (2.6, -2.6):
        d.line((b, (b[0] + 24 * math.cos(ang + s), b[1] + 24 * math.sin(ang + s))), fill=col, width=5)


def s_pipeline(t):
    im, d = base("The setup")
    box(d, (90, 430, 430, 650), "Corpus\n83 sources\n~3.5M tokens", outline=ACC)
    box(d, (580, 220, 1030, 400), "Full context\nall 3.5M tokens", outline=POWER)
    box(d, (580, 560, 1030, 820), "Retrieval\nH: BGE-M3 + BM25 + reranker\nA1: + Savant-planned queries\n32k / 128k / 512k", font=SANSM(30), outline=ACC)
    box(d, (1170, 400, 1480, 620), "Models\nSubQ Savant\n(+ others on cost)", font=SANSM(32), outline=ACC)
    box(d, (1580, 400, 1840, 620), "Graded\nvs. answer\nkeys", outline=GOOD, col=GOOD)
    arrow(d, (430, 500), (575, 320)); arrow(d, (430, 580), (575, 680))
    arrow(d, (1030, 320), (1165, 470)); arrow(d, (1030, 690), (1165, 560)); arrow(d, (1480, 510), (1575, 510))
    center(d, 920, "Answer keys were written before the runs", SANSM(38), WARN)
    return im


def chart(name):
    src = Image.open(os.path.join(ROOT, "demo", "assets", f"chart-{name}.png")).convert("RGB").resize((1800, 1012))
    def f(t):
        im, d = base()
        im.paste(src, (60, 10))
        d.rectangle((0, 1022, W, H), fill=BG)
        d.text((100, H - 52), "Research tool, not legal advice. Powered by SubQ.", font=SANS(24), fill=MUTED)
        return im
    return f


def s_close(t):
    im, d = base()
    center(d, 360, "Texas Hospital District Reg Cross-Walk", SANSB(72), FG)
    center(d, 470, mv.D.get("repo_url") or "Code and corpus: link in the post", MONO(40), ACC)
    center(d, 560, "Powered by SubQ  ·  #BuiltWithSavant  ·  #GreyBeardLabs", SANS(38), FG)
    center(d, 660, "Research tool, not legal advice. Makes no compliance or certification claim.", SANS(32), MUTED)
    center(d, 710, "All documents shown are fictional. No patient data.", SANS(32), MUTED)
    return im


SCENE_FN = {"title": s_title, "problem": s_problem, "corpus": s_corpus, "pipeline": s_pipeline, "request": s_request,
            "finding1": s_find1, "finding2": s_find2, "recall": chart("inventory-recall"), "checker": s_checker,
            "cost": chart("cost-vs-score"), "cached": chart("cold-vs-cached"), "monthly": chart("monthly-cost"),
            "takeaway": s_takeaway, "close": s_close}


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())


def main(which):
    order = SCRIPT["x_order"] if which == "x" else SCRIPT["v6_order"]
    out = os.path.join(ROOT, "demo", "demo-x.mp4" if which == "x" else "demo-v6.mp4")
    tmp = tempfile.mkdtemp(prefix=f"narr-{which}-")
    plan = []
    for seg in order:
        mp3 = os.path.join(NAR, f"{seg}.mp3")
        n = int(round((LEAD + dur(mp3) + PAUSE + (0.6 if seg == "close" else 0)) * FPS))
        plan.append((seg, mp3, n))
    # audio: each clip delayed by LEAD and padded to exactly n frames, then joined
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        for i, (seg, mp3, n) in enumerate(plan):
            w = os.path.join(tmp, f"{i:02d}.wav")
            subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", mp3, "-af",
                                   f"aresample=48000,aformat=channel_layouts=mono,adelay={int(LEAD * 1000)},apad=whole_dur={n / FPS:.4f},atrim=0:{n / FPS:.4f}", w])
            fh.write(f"file '{w}'\n")
    raw = os.path.join(tmp, "raw.wav")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", raw])
    m = subprocess.run(["ffmpeg", "-hide_banner", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    js = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    norm = os.path.join(tmp, "norm.wav")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af",
                           f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={js['input_i']}:measured_TP={js['input_tp']}:measured_LRA={js['input_lra']}:"
                           f"measured_thresh={js['input_thresh']}:offset={js['target_offset']}:linear=true,aresample=48000", "-ar", "48000", norm])
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", norm, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "20",
                          "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ac", "2", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    total = 0
    blank = Image.new("RGB", (W, H), BG)
    for seg, mp3, n in plan:
        im = SCENE_FN[seg](1); total += n
        for i in range(n):
            fade = min(1, i / 8, (n - 1 - i) / 8)
            fr = im if fade >= 1 else Image.blend(blank, im, max(0, fade))
            p.stdin.write(fr.tobytes())
        print(f"{seg}: {n / FPS:.2f}s", file=sys.stderr)
    p.stdin.close(); p.wait()
    if p.returncode:
        raise SystemExit("ffmpeg failed")
    json.dump({"order": order, "scenes": [{"segment": s, "seconds": round(n / FPS, 3)} for s, _, n in plan], "total_s": round(total / FPS, 2)},
              open(os.path.join(NAR, f"timing-{which}.json"), "w"), indent=1)
    print("wrote", out, "duration", round(total / FPS, 1), "s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "x")
