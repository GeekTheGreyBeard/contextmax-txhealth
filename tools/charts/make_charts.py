#!/usr/bin/env python3
"""Charts for the docs and the demo video (Power blue palette). No model calls; numbers come from committed results.

    .venv/bin/python tools/charts/make_charts.py
writes docs/img/*.png (light, for Markdown) and demo/assets/chart-*.png (dark, 1920x1080, for the video).
Sources: runs/2026-12-12/retrieval/table.json (scores), runs/2026-12-12/cost/scenarios.json (computed list-price costs),
runs/2026-12-13/providers/calls.jsonl + summary.json (measured live costs and scores), tools/cost/prices.json.
"""
import json, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
from matplotlib import font_manager as fm

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "cost"))
import scenarios as sc  # noqa: E402

for f in ("Fira Sans/FiraSans-Regular.ttf", "Fira Sans/FiraSans-Bold.ttf", "Fira Sans/FiraSans-Medium.ttf"):
    p = "/usr/share/fonts/truetype/sand-box/google/" + f
    if os.path.exists(p): fm.fontManager.addfont(p)
plt.rcParams["font.family"] = "Fira Sans"
plt.rcParams["text.parse_math"] = False

POWER = "#0A5FD6"          # Power blue (SubQ / full context)
P2, P3, P4, P5 = "#2F80ED", "#6BA6F2", "#A9CBF7", "#D6E6FB"
GREY, AMBER, RED = "#8A94A6", "#E0A030", "#D05050"
CALLS = [json.loads(l) for l in open(os.path.join(ROOT, "runs", "2026-12-13", "providers", "calls.jsonl"))]
SCN = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "cost", "scenarios.json")))


def theme(dark):
    if dark:
        return dict(bg="#0E121A", fg="#E8ECF2", muted="#8C96A8", grid="#2A3242")
    return dict(bg="white", fg="#1B2430", muted="#5A6578", grid="#E3E8F0")


def fig(dark, w=12, h=6.75):
    t = theme(dark)
    f, ax = plt.subplots(figsize=(w, h), dpi=160)
    f.patch.set_facecolor(t["bg"]); ax.set_facecolor(t["bg"])
    for s in ax.spines.values(): s.set_color(t["grid"])
    ax.tick_params(colors=t["fg"], labelsize=13)
    ax.grid(True, color=t["grid"], lw=0.8, zorder=0)
    return f, ax, t


ADJ = {"cost-vs-score": dict(left=0.08, right=0.97, top=0.9, bottom=0.2), "cold-vs-cached": dict(left=0.08, right=0.97, top=0.9, bottom=0.13),
       "monthly-cost": dict(left=0.2, right=0.97, top=0.9, bottom=0.12), "inventory-recall": dict(left=0.08, right=0.97, top=0.9, bottom=0.12)}


def save(f, name, dark):
    out = os.path.join(ROOT, "demo", "assets", f"chart-{name}.png") if dark else os.path.join(ROOT, "docs", "img", f"{name}.png")
    if dark:
        f.set_size_inches(12, 6.75); f.subplots_adjust(**ADJ.get(name, {})); f.savefig(out, dpi=160, facecolor=f.get_facecolor())
    else: f.savefig(out, dpi=130, facecolor=f.get_facecolor(), bbox_inches="tight")
    plt.close(f); return out


def measured(model, name, repeat=False):
    return next(c for c in CALLS if c.get("ok") and c["model"] == model and c["name"] == name and bool(c.get("repeat")) == repeat)


# ---- data (source-of-truth numbers from docs/cost-comparison.md) ----
SCATTER = [  # label, cold $/question, score %, color, measured?
    ("SubQ Savant, full context (3.5M)", 0.376, 85, POWER, "computed $, measured score"),
    ("SubQ Savant, RAG A1 512k", 0.075, 86, POWER, "computed $, measured score"),
    ("GPT-6 Luna, RAG A1 512k", 0.142, 84, P2, "measured"),
    ("GPT-6.2 Sol, RAG A1 512k", 2.936, 97, P2, "measured"),
    ("Grok 4.7, RAG A1 128k", 0.775, 81, GREY, "measured"),
    ("Grok 4.3, RAG A1 512k", 1.229, 27, GREY, "measured"),
]
ANTHROPIC = [("Sonnet 5.5 A1 512k (est.)", 1.81), ("Opus 5.5 A1 512k (est.)", 3.61)]


def chart_scatter(dark):
    f, ax, t = fig(dark)
    for lab, x, y, c, kind in SCATTER:
        ax.scatter([x], [y], s=260 if "SubQ" in lab else 180, color=c, edgecolor=t["fg"] if "SubQ" in lab else c, lw=1.5, zorder=3)
        dx, ha = (1.12, "left")
        if "Sol" in lab: dx, ha = (0.9, "right")
        if "full context" in lab: ax.annotate("", xy=(0.06, 85), xytext=(0.36, 85), arrowprops=dict(arrowstyle="->", color=POWER, lw=2, ls="--"), zorder=2)
        ax.text(x * dx, y + (2.2 if "Luna" not in lab else -4.5), f"{lab}\n${x:.3f}  ·  {y}%", color=t["fg"], fontsize=12, ha=ha, va="bottom" if "Luna" not in lab else "top")
    ax.scatter([0.06], [85], s=200, facecolor="none", edgecolor=POWER, lw=2, zorder=3)
    ax.text(0.058, 81.5, "full context,\ncached ~$0.06", color=POWER, fontsize=11.5, ha="center", va="top")
    for i, (lab, x) in enumerate(ANTHROPIC):
        ax.axvline(x, color=AMBER, lw=1.4, ls=":", zorder=1)
        ax.text(x * 0.96, 4 + 14 * i, lab + "\ncost estimate only, not tested", color=AMBER, fontsize=10.5, va="bottom", ha="right")
    ax.set_xscale("log"); ax.set_xlim(0.035, 6); ax.set_ylim(0, 105)
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ax.set_xticks([0.05, 0.1, 0.25, 0.5, 1, 2, 4]); ax.set_xticklabels(["$0.05", "$0.10", "$0.25", "$0.50", "$1", "$2", "$4"])
    ax.set_xlabel("Cost per question, cold (log scale)", color=t["fg"], fontsize=14)
    ax.set_ylabel("Score (% of answer keys, 4 tasks)", color=t["fg"], fontsize=14)
    ax.set_title("Cost vs. score per question", color=t["fg"], fontsize=20, fontweight="bold", loc="left")
    ax.text(0.0, -0.21, "Live OpenAI/xAI costs and scores measured Dec 13; SubQ costs at list price (runs were free), SubQ scores measured Dec 12. "
            "\nAnthropic: list-price estimate only.", transform=ax.transAxes, color=t["muted"], fontsize=10.5)
    return save(f, "cost-vs-score", dark)


def chart_cached(dark):
    # inventory question: cold vs cached repeat. SubQ: computed from list price; others: measured repeat probes.
    inv_full = sc.main_io("inv", "Full"); inv_a1 = sc.main_io("inv", "A1 512k")
    m = "subq-savant-1.4"
    rows = [
        ("SubQ full context\n(computed)", sc.call_cost(m, inv_full[0], inv_full[1], "cold"), sc.call_cost(m, inv_full[0], inv_full[1], "warm"), POWER),
        ("SubQ RAG A1 512k\n(computed)", sc.call_cost(m, inv_a1[0], inv_a1[1], "cold"), sc.call_cost(m, inv_a1[0], inv_a1[1], "warm"), POWER),
    ]
    for lab, model, name in [("GPT-6 Luna A1 512k", "gpt-6-luna", "retr-inv-A1-512k"), ("Grok 4.7 A1 128k", "grok-4.7", "retr-inv-A1-128k"),
                             ("Grok 4.3 A1 512k", "grok-4.3", "retr-inv-A1-512k"), ("GPT-6.2 Sol A1 512k", "gpt-6.2-sol", "retr-inv-A1-512k")]:
        a, b = measured(model, name), measured(model, name, True)
        cost = lambda r: r.get("cost_usd_billed") if r.get("cost_usd_billed") is not None else r["cost_usd"]
        rows.append((lab + "\n(measured)", cost(a), cost(b), P2 if "GPT" in lab else GREY))
    f, ax, t = fig(dark)
    import numpy as np
    x = np.arange(len(rows)); w = 0.38
    b1 = ax.bar(x - w / 2, [r[1] for r in rows], w, color=[r[3] for r in rows], zorder=3, label="cold (first call)")
    b2 = ax.bar(x + w / 2, [r[2] for r in rows], w, color=[r[3] for r in rows], alpha=0.45, hatch="//", edgecolor=t["fg"], zorder=3, label="cached repeat")
    for bars in (b1, b2):
        for bb in bars:
            ax.text(bb.get_x() + bb.get_width() / 2, bb.get_height() * 1.08, f"${bb.get_height():.3f}" if bb.get_height() < 1 else f"${bb.get_height():.2f}",
                    ha="center", va="bottom", color=t["fg"], fontsize=10.5)
    ax.set_yscale("log"); ax.set_ylim(0.008, 6)
    ax.set_yticks([0.01, 0.1, 1]); ax.set_yticklabels(["$0.01", "$0.10", "$1.00"])
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_xticks(x); ax.set_xticklabels([r[0] for r in rows], fontsize=11, color=t["fg"])
    ax.set_ylabel("$ per inventory question (log)", color=t["fg"], fontsize=14)
    ax.set_title("Cold vs. cached: the same inventory question sent twice", color=t["fg"], fontsize=20, fontweight="bold", loc="left")
    leg = ax.legend(facecolor=t["bg"], edgecolor=t["grid"], fontsize=12)
    for tx in leg.get_texts(): tx.set_color(t["fg"])
    return save(f, "cold-vs-cached", dark)


def chart_monthly(dark):
    M = SCN["monthly"]
    rows = [("SubQ full context", M["subq-savant-1.4 Full"]["clinic"], M["subq-savant-1.4 Full"]["hospital_cold"], M["subq-savant-1.4 Full"]["hospital_warm"], POWER),
            ("SubQ RAG A1 512k", M["subq-savant-1.4 A1 512k"]["clinic"], M["subq-savant-1.4 A1 512k"]["hospital_cold"], None, POWER),
            ("GPT-6 Luna A1 512k", M["gpt-6-luna A1 512k"]["clinic"], M["gpt-6-luna A1 512k"]["hospital_cold"], None, P2),
            ("Grok 4.3 A1 512k", M["grok-4.3 A1 512k"]["clinic"], M["grok-4.3 A1 512k"]["hospital_cold"], None, GREY),
            ("Sonnet 5.5 A1 512k (est.)", M["claude-sonnet-5-5 A1 512k"]["clinic"], M["claude-sonnet-5-5 A1 512k"]["hospital_cold"], None, AMBER),
            ("GPT-6.2 Sol A1 512k", M["gpt-6.2-sol A1 512k"]["clinic"], M["gpt-6.2-sol A1 512k"]["hospital_cold"], None, P2),
            ("GPT-6.3 Astra A1 512k", M["gpt-6.3-astra A1 512k"]["clinic"], M["gpt-6.3-astra A1 512k"]["hospital_cold"], None, P2)]
    f, ax, t = fig(dark)
    import numpy as np
    y = np.arange(len(rows))[::-1]; h = 0.38
    ax.barh(y + h / 2, [r[1] for r in rows], h, color=[r[4] for r in rows], alpha=0.5, zorder=3, label="clinic, 20 questions/month")
    ax.barh(y - h / 2, [r[2] for r in rows], h, color=[r[4] for r in rows], zorder=3, label="hospital, 500 questions/month")
    for yi, r in zip(y, rows):
        ax.text(r[1] * 1.1, yi + h / 2, f"${r[1]:,.0f}" if r[1] >= 10 else f"${r[1]:.2f}", va="center", color=t["fg"], fontsize=11)
        lab = f"${r[2]:,.0f}" + (f"  (${r[3]:,.0f} with a warm cache)" if r[3] else "")
        ax.text(r[2] * 1.1, yi - h / 2, lab, va="center", color=t["fg"], fontsize=11, fontweight="bold")
    ax.set_xscale("log"); ax.set_xlim(0.8, 200000)
    ax.set_xticks([1, 10, 100, 1000, 10000]); ax.set_xticklabels(["$1", "$10", "$100", "$1,000", "$10,000"])
    ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_yticks(y); ax.set_yticklabels([r[0] for r in rows], color=t["fg"], fontsize=12)
    ax.set_xlabel("$ per month (log scale), list prices", color=t["fg"], fontsize=14)
    ax.set_title("Monthly cost by volume", color=t["fg"], fontsize=20, fontweight="bold", loc="left")
    leg = ax.legend(facecolor=t["bg"], edgecolor=t["grid"], fontsize=12, loc="center right")
    for tx in leg.get_texts(): tx.set_color(t["fg"])
    return save(f, "monthly-cost", dark)


def chart_recall(dark):
    T = json.load(open(os.path.join(ROOT, "runs", "2026-12-12", "retrieval", "table.json")))
    row = T["rows"][0]; cols = T["cols"]
    val = lambda c: int(str(row[cols.index(c)]).split("/")[0])
    xs = [32, 128, 512]
    H = [val(f"H {b}k") for b in xs]; A1 = [val(f"A1 {b}k") for b in xs]; full = val("Full")
    f, ax, t = fig(dark)
    ax.axhline(full, color=POWER, lw=3, zorder=2); ax.text(36, full + 0.4, f"Full context (3.5M tokens): {full} of 22", color=POWER, fontsize=14, fontweight="bold", va="bottom")
    ax.plot(xs, A1, "-o", color=P2, lw=3, ms=11, zorder=3, label="A1: hybrid retrieval + Savant-planned queries")
    ax.plot(xs, H, "-o", color=GREY, lw=3, ms=11, zorder=3, label="H: hybrid retrieval (BGE-M3 + BM25 + reranker)")
    for x, a, h in zip(xs, A1, H):
        ax.text(x, a + 0.9, str(a), color=P2, ha="center", fontsize=14, fontweight="bold")
        ax.text(x, h - 1.9, str(h), color=GREY, ha="center", fontsize=14, fontweight="bold")
    ax.set_xscale("log", base=2); ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ax.set_xticks(xs); ax.set_xticklabels(["32k", "128k", "512k"])
    ax.set_xlim(26, 640); ax.set_ylim(0, 25)
    ax.set_xlabel("Retrieved excerpt budget (tokens)", color=t["fg"], fontsize=14)
    ax.set_ylabel("Inventory deadlines found (of 22)", color=t["fg"], fontsize=14)
    ax.set_title("Inventory recall: full context vs. retrieval (Dec 12, SubQ Savant)", color=t["fg"], fontsize=20, fontweight="bold", loc="left")
    leg = ax.legend(facecolor=t["bg"], edgecolor=t["grid"], fontsize=12, loc="lower right")
    for tx in leg.get_texts(): tx.set_color(t["fg"])
    return save(f, "inventory-recall", dark)


if __name__ == "__main__":
    for dark in (False, True):
        for fn in (chart_scatter, chart_cached, chart_monthly, chart_recall):
            print(fn(dark))
