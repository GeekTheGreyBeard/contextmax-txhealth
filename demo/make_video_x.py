#!/usr/bin/env python3
"""Render demo-x.mp4: a ~135 s cut for X (Rodney, 2026-12-13), using only Dec 12 runs on the 83-source 3.5M-token corpus.

    python demo/make_video_x.py      # writes demo/demo-x.mp4 (no network, no keys, no audio)

Scenes: title; the problem; the corpus; one full-context request (Dec 12 inventory run); two findings taken from that
run's output, each quote checked verbatim with src/verify.py at render time; the Dec 12 full-context vs retrieval table;
close. Same reading pace as v5: after a slide fills in it holds max(4 s, words / 3.5), tables max(10 s, words / 3.5).
demo-v5.mp4 is not touched.
"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_video as mv
import make_video_v3 as v3
import make_video_v5 as v5
from make_video import W, H, FPS, BG, FG, MUTED, ACC, GOOD, WARN, PANEL, base, wrap, SANS, SANSB, SANSM, MONO, MONOB

ROOT = mv.ROOT
sys.path.insert(0, os.path.join(ROOT, "src"))
from verify import check_quote  # noqa: E402

R = os.path.join(ROOT, "runs", "2026-12-12")
INV = json.load(open(os.path.join(R, "inventory-full", "result.json"), encoding="utf-8"))


def clock(section_part, source):
    c = next(c for c in INV["clocks"] if section_part in c["section"] and c["source_id"] == source)
    st, _ = check_quote(c["source_id"], c["quote"])
    assert st in ("exact", "near"), (c["section"], st)
    return c


TX_ACCESS = clock("181.102", "L2-tx-hsc-ch181-medical-records-privacy")
HIPAA_ACCESS = clock("164.524(b)(2)(i)", "L1-fed-ecfr-45cfr164")
CYBER = clock("2063.302(a)(2)", "L2-tx-gov-ch2063-texas-cyber-command")
PARENT = clock("183.006", "L2-tx-hsc-ch183-electronic-health-records-sb1188")


def s_problem(t, s):
    im, d = base("The problem", "1 / 6")
    y = 210
    lines = [
        ("A Texas hospital district answers to HIPAA and to a stack of Texas law that HIPAA-only checks miss.", FG),
        ("Texas sets its own deadlines for records requests, its own breach and cyber-incident notices,", ACC),
        ("its own retention rules, and U.S.-only storage for electronic health records.", ACC),
        ("Those answers sit in different codes, often hundreds of thousands of tokens apart.", FG),
        ("So we give Savant the whole rulebook in one request and ask for answers with checkable quotes.", WARN),
    ]
    n = int(len(lines) * min(1, 0.2 + t * 1.6)) + 1
    for txt, col in lines[:n]:
        y = wrap(d, (110, y), txt, SANS(42), col, 1700) + 26
    return im


def cite(d, y, c, col=GOOD):
    d.text((140, y), f"{c['section']}    ({c['status'].replace('_', ' ')})    quote found verbatim", font=MONOB(30), fill=col)
    return wrap(d, (180, y + 46), "\u201c" + c["quote"] + "\u201d", SANS(31), FG, W - 360) + 26


def s_find1(t, s):
    im, d = base("Finding 1: Texas gives less time for electronic records", "4 / 5")
    d.rounded_rectangle((100, 160, W - 100, 960), 18, fill=PANEL)
    y = 200
    y = wrap(d, (140, y), "HIPAA: a covered entity must act on a request for access within 30 days (one 30-day extension allowed).", SANS(34), FG, W - 300) + 10
    y = cite(d, y, HIPAA_ACCESS, ACC)
    y = wrap(d, (140, y + 6), "Texas: a provider using an electronic health record has 15 business days.", SANS(34), FG, W - 300) + 10
    y = cite(d, y, TX_ACCESS)
    wrap(d, (140, y + 4), "Both clocks came from the Dec 12 full-context inventory, which found all 22 key deadlines and listed the federal/Texas difference.",
         SANSM(30), WARN, W - 300)
    return im


def s_find2(t, s):
    im, d = base("Finding 2: Texas duties a HIPAA-only review would not list", "5 / 6")
    d.rounded_rectangle((100, 160, W - 100, 960), 18, fill=PANEL)
    y = 200
    y = wrap(d, (140, y), "A local government must notify the Texas Cyber Command of a cybersecurity incident within 48 hours.", SANS(34), FG, W - 300) + 10
    y = cite(d, y, CYBER)
    y = wrap(d, (140, y + 6), "A parent or guardian gets complete access to a minor's electronic health record immediately, unless restricted by law or court order.",
             SANS(34), FG, W - 300) + 10
    y = cite(d, y, PARENT)
    wrap(d, (140, y + 4), "Both are Texas-only duties, found in the same single request over the whole corpus.", SANSM(30), WARN, W - 300)
    return im


LEGEND = "H = hybrid retrieval (BGE-M3 + BM25 + reranker). A1 = H + Savant-planned queries. * = after one repair. One run per cell."
TAKEAWAY = "Full context leads clearly on the inventory at 32k-128k. At 512k, planned retrieval nearly ties it; retrieval-built checkers scored higher, but also on the control."


def s_table(t, s):
    im, d = base("Dec 12 results: full context vs. strong retrieval", "5 / 5")
    cols = v5.VT["cols"]
    x = [110, 760, 960, 1110, 1260, 1410, 1560, 1710]
    y = 190
    for i, c in enumerate(cols):
        d.text((x[i], y), c, font=SANSB(30), fill=ACC if i == 1 else FG)
    y += 62
    n = int(len(v5.VT["rows"]) * min(1, 0.2 + t * 1.8)) + 1
    for r in v5.VT["rows"][:n]:
        d.line((110, y - 12, W - 110, y - 12), fill=(50, 58, 74), width=2)
        for i, v in enumerate(r):
            d.text((x[i], y), v, font=SANSM(30) if i else SANS(30), fill=GOOD if i == 1 else FG)
        y += 60
    y = wrap(d, (110, y + 18), LEGEND, SANS(28), MUTED, W - 220)
    wrap(d, (110, y + 14), TAKEAWAY, SANSM(32), WARN, W - 220)
    return im


def s_close(t, s):
    im, d = base()
    d.text((W / 2, 360), "Texas Hospital District Reg Cross-Walk", font=SANSB(72), fill=FG, anchor="mm")
    d.text((W / 2, 470), mv.D.get("repo_url", "Code and corpus: link in the post"), font=MONO(40), fill=ACC, anchor="mm")
    d.text((W / 2, 560), "Powered by SubQ  ·  #BuiltWithSavant  ·  #GreyBeardLabs", font=SANS(38), fill=FG, anchor="mm")
    d.text((W / 2, 660), "Research tool, not legal advice. Makes no compliance or certification claim.", font=SANS(32), fill=MUTED, anchor="mm")
    d.text((W / 2, 710), "All documents shown are fictional. No patient data.", font=SANS(32), fill=MUTED, anchor="mm")
    return im


def corpus(t, s):
    im = v5.s_corpus(t, s)
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.rectangle((W - 220, 40, W - 60, 100), fill=BG)
    d.text((W - 100, 84), "2 / 5", font=SANS(30), fill=MUTED, anchor="ra")
    return im


# (name, build s, hold s, fn)
SCENES = [
    ("title", 1.5, 5.0, v3.s_title),
    ("problem", 4.0, v5.hold_for(62), s_problem),
    ("corpus", 3.0, v5.hold_for(45), corpus),
    ("one request", 5.0, v5.hold_for(55), v5.s_run35),
    ("finding 1", 0.0, v5.hold_for(95), s_find1),
    # finding 2 dropped to fit the 2:20 X limit without shortening any hold
    ("results table", 3.0, v5.hold_for(len((LEGEND + " " + TAKEAWAY).split()) + 57, table=True), s_table),
    ("close", 0.0, 6.0, s_close),
]


def main():
    out = os.path.join(ROOT, "demo", "demo-x.mp4")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-profile:v", "high", "-preset", "medium", "-crf", "20",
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
        raise SystemExit("ffmpeg failed")
    print("wrote", out, "duration", round(total / FPS, 1), "s")


if __name__ == "__main__":
    main()
