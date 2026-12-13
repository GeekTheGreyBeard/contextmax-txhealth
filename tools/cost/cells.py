#!/usr/bin/env python3
"""Actual SubQ token usage per Dec 12 cell (from runs/2026-12-12/*/stats.json) + scores, and list-price cost per model.
    python tools/cost/cells.py   -> runs/2026-12-12/cost/cells.json and prints tables"""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); R = os.path.join(ROOT, "runs", "2026-12-12")
P = json.load(open(os.path.join(ROOT, "tools", "cost", "prices.json")))["models"]
T = json.load(open(os.path.join(R, "retrieval", "table.json")))


def usage(name):
    p = os.path.join(R, name, "stats.json")
    if not os.path.exists(p): return None
    u = json.load(open(p)).get("usage") or {}
    return (u.get("prompt_tokens"), u.get("completion_tokens"), (u.get("completion_tokens_details") or {}).get("reasoning_tokens"))


def cost(model, pin, pout, max_out=0):
    m = P[model]; f = m.get("token_factor", 1.0); pin2 = pin * f
    if pin2 + (max_out if m["provider"].startswith("SpaceX") else 0) > m["max_input"]: return None
    long_ = m.get("long_threshold") and pin2 > m["long_threshold"]
    ri, ro = (m["long_in"], m["long_out"]) if long_ else (m["in"], m["out"])
    return round(pin2 * ri / 1e6 + pout * ro / 1e6, 4)


ARMS = ["Full", "H 32k", "H 128k", "H 512k", "A1 32k", "A1 128k", "A1 512k"]
TESTS = {"inv": ("inventory-full", 0), "s1": ("impact-S1-full", 1), "s2": ("impact-S2-full", 2), "c3": ("checker-c3-gen", 3)}
cells = []
for t, (full, row) in TESTS.items():
    for j, arm in enumerate(ARMS):
        if arm == "Full":
            names = [full] + (["checker-c3-gen-repair"] if t == "c3" else [])
        else:
            a, b = arm.split(); names = [f"retr-{t}-{a}-{b}"] + ([f"retr-plan-{t}"] if a == "A1" else [])
        us = [usage(n) for n in names]
        if us[0] is None:
            cells.append({"test": t, "arm": arm, "runs": names, "score": T["rows"][row][j + 1], "status": "failed / no usage"}); continue
        pin = sum(u[0] for u in us if u); pout = sum(u[1] for u in us if u)
        main_in = us[0][0]
        c = {"test": t, "arm": arm, "runs": names, "score": T["rows"][row][j + 1], "prompt_tokens": pin, "completion_tokens": pout,
             "main_prompt_tokens": main_in, "cost": {}}
        for m in P:
            # per-call fit check on the largest single prompt; cost summed over calls (planning call + answer)
            if P[m]["max_input"] < main_in * P[m].get("token_factor", 1.0) + (32000 if P[m]["provider"].startswith("SpaceX") else 0):
                c["cost"][m] = None; continue
            c["cost"][m] = round(sum(cost(m, u[0], u[1]) or 0 for u in us if u), 4)
        cells.append(c)
os.makedirs(os.path.join(R, "cost"), exist_ok=True)
json.dump({"prices": P, "cells": cells}, open(os.path.join(R, "cost", "cells.json"), "w"), indent=1)
for c in cells:
    print(c["test"], c["arm"], c.get("prompt_tokens"), c.get("completion_tokens"), c["score"],
          {k: v for k, v in c.get("cost", {}).items()})
