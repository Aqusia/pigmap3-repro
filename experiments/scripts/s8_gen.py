#!/usr/bin/env python3
"""Re-route chosen netlists under a tight clock, so that no netlist meets timing and repair_timing never idles.
Clock per bench = 0.8 x the fastest route delay seen in stages 0/6/7 (stage8/period.json).

Usage: s8_gen.py jobs   -> stage8/<b>/<name>/ + stage8/prjobs.lst    (lineup 1: netlists of stages 0/6/7)
       s8_gen.py table  -> delay and area table of everything routed in stage8
"""
import json, os, re, shutil, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH
from s0_report import rd
import s6_gen, s7_gen
from s1_gen import gm, wtl
SFX = ("_seed0", "_seed2", "_seed3"); TAGS = ["orig", "dm"] + s6_gen.NEW
ORDER = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]


def periods():
    f = f"{W}/stage8/period.json"
    if not os.path.exists(f):
        meta = json.load(open(f"{W}/postroute2/meta.json")); out = {}
        for b in BENCH:
            v = [rd(f"{W}/{r}/work/logs/asap7/{b}/{j}", SFX, meta[b]["period_ps"])
                 for mp in ("abc", "pm") for t in TAGS for r, j in [s7_gen.where(b, t, mp)]]
            out[b] = round(0.8 * min(x for x in v if x), 1)
        os.makedirs(f"{W}/stage8", exist_ok=True); json.dump(out, open(f, "w"), indent=1)
    return json.load(open(f))


def add(b, name, srcdir):
    """srcdir = a routed-job dir with netlist.v, top.sdc, config.mk"""
    d = f"{W}/stage8/{b}/{name}"
    if not os.path.exists(f"{d}/netlist.v"):
        os.makedirs(d, exist_ok=True)
        rel = os.path.relpath(srcdir, W)
        sdc = re.sub(r"-period\s+[\d.]+", f"-period {periods()[b]}", open(f"{srcdir}/top.sdc").read())
        open(f"{d}/top.sdc", "w").write(sdc)
        cfg = open(f"{srcdir}/config.mk").read().replace(f"/work/{rel}/", f"/work/stage8/{b}/{name}/")
        open(f"{d}/config.mk", "w").write(re.sub(r"FLOW_VARIANT\s*=.*", f"FLOW_VARIANT      = {name}", cfg))
        open(f"{d}/source.txt", "w").write(rel + "\n")
        shutil.copy(f"{srcdir}/netlist.v", f"{d}/netlist.v")
    return f"{b}/{name}"


def pick(b, mp):
    return min(TAGS, key=lambda t: s7_gen.sta(*(lambda w: (w[0], b, w[1]))(s7_gen.where(b, t, mp))) or 9e9)


def val(b, name, key="finish__timing__setup__ws"):
    v = []
    for s in SFX:
        f = f"{W}/stage8/work/logs/asap7/{b}/{name}{s}/6_report.json"
        x = json.load(open(f)).get(key) if os.path.exists(f) else None
        if x is not None:
            v.append(periods()[b] - x if key.endswith("ws") else x)
    return sum(v) / len(v) if len(v) >= 2 else None


def table(names, base):
    AR = "finish__design__instance__area__stdcell"
    f = lambda x: "–" if x is None else f"{x:.0f}"
    md = ["| bench | clock | " + " | ".join(names) + " |", "|---" * (2 + len(names)) + "|"]
    for b in BENCH:
        md.append(f"| {b} | {periods()[b]:.0f} | " + " | ".join(f"{f(val(b, n))} / {f(val(b, n, AR))}" for n in names) + " |")
    md += ["", f"| vs {base} | delay geomean | better/tie/worse | benches | area geomean |", "|---|---|---|---|---|"]
    for n in names:
        bs = [b for b in BENCH if val(b, n) and val(b, base)]
        if n != base and bs:
            p = [(val(b, n), val(b, base)) for b in bs]; a = [(val(b, n, AR), val(b, base, AR)) for b in bs]
            md.append(f"| {n} | {gm(p):+.1f}% | {wtl(p)} | {len(bs)} | {gm(a):+.0f}% |")
    return md


if __name__ == "__main__":
    if sys.argv[1] == "jobs":
        L = []
        for b in ORDER:
            for name, mp, t in (("abc_orig", "abc", "orig"), ("abc_pick", "abc", None), ("pm_orig", "pm", "orig"),
                                ("pm_dm", "pm", "dm"), ("pm_pick", "pm", None)):
                t = t or pick(b, mp); root, j = s7_gen.where(b, t, mp)
                L += [f"stage8 {add(b, name, f'{W}/{root}/{b}/{j}')} {s}" for s in (0, 2, 3)]
                print(b, name, t)
        open(f"{W}/stage8/prjobs.lst", "w").write("\n".join(L) + "\n"); print(len(L), "P&R jobs", periods())
    else:
        print("\n".join(table(sys.argv[2:] or ["abc_orig", "abc_pick", "pm_orig", "pm_dm", "pm_pick"], "abc_pick")))
