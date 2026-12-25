#!/usr/bin/env python3
"""Audit of stages 6/7: (1) does 'pick by sized STA' change if unrouted structures are allowed, (2) which routed
netlists meet the clock (repair_timing idle), (3) cell area."""
import json, os, re, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH
from s0_report import rd
import s6_gen, s7_gen
meta = json.load(open(f"{W}/postroute2/meta.json")); SFX = ("_seed0", "_seed2", "_seed3")
def rep(root, b, j, key):
    v = []
    for s in SFX:
        f = f"{W}/{root}/work/logs/asap7/{b}/{j}{s}/6_report.json"
        if os.path.exists(f):
            x = json.load(open(f)).get(key)
            if x is not None: v.append(x)
    return sum(v) / len(v) if v else float("nan")
for b in BENCH:
    P = meta[b]["period_ps"]; print(f"\n{b} period={P}")
    for mp in ("abc", "pm"):
        rows = []
        for t in ["orig", "dm"] + s6_gen.NEW:
            root, j = s7_gen.where(b, t, mp)
            rows.append((s7_gen.sta(root, b, j) or 9e9, t, rd(f"{W}/{root}/work/logs/asap7/{b}/{j}", SFX, P),
                         rep(root, b, j, "finish__design__instance__area__stdcell")))
        rows.sort()
        print(f" {mp:3s} " + "  ".join(f"{t}:{s:.0f}->{'NA' if d is None else '%.0f%s' % (d, '*' if d <= P else '')}/{a:.0f}" for s, t, d, a in rows))
print("\nformat: structure:sizedSTA->route delay (* = meets clock)/stdcell area, sorted by sized STA")
