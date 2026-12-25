#!/usr/bin/env python3
"""Collect the larger-circuit post-route results -> postroute2/summary.md, summary.csv.

Post-route delay = clock period - final WNS (ps). Methods share a job when their netlists are identical.
"""
import csv, json, math, os, statistics as st

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = f"{W}/postroute2"
KEYS = {"wns": "finish__timing__setup__ws", "area": "finish__design__instance__area__stdcell",
        "cells": "finish__design__instance__count__stdcell"}
SEEDS = [1, 2, 3]
STAGES = ["map", "coord_centroid", "coord_root", "place", "route"]


def load(b, job):
    f = f"{PR}/work/logs/asap7/{b}/{job}/6_report.json"
    if not os.path.exists(f):
        return None
    d = json.load(open(f))
    return {k: d.get(v) for k, v in KEYS.items()}


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")


def gm(pairs):
    return (math.exp(st.mean(math.log(a / c) for a, c in pairs)) - 1) * 100 if pairs else float("nan")


def wtl(pairs, tol=0.005):
    w = sum(1 for a, b in pairs if a < b * (1 - tol)); l = sum(1 for a, b in pairs if a > b * (1 + tol))
    return f"{w} / {len(pairs) - w - l} / {l}"


def stage_delays(b, job, P):
    out = {}
    for s in STAGES:
        f = f"{PR}/{b}/{job}/sta_{s}.txt"
        if os.path.exists(f) and os.path.getsize(f):
            d = dict(l.split()[:2] for l in open(f) if l.strip())
            out[s] = P - float(d["wns"])
    return out


def main():
    meta = json.load(open(f"{PR}/meta.json"))
    order = ["bar", "sin", "arbiter", "voter", "square", "sqrt", "multiplier", "log2", "mem_ctrl"]
    rows, md, missing = [], [], []
    md += ["# Larger EPFL circuits: post-route check (ORFS, ASAP7)", "",
           "Post-route delay = clock period − final WNS (ps). Period = 0.8 × the smallest no-wire mapper delay of the "
           "bench. Search methods = mean over 3 seeds of each run's best netlist. nw = released reward (no wires), "
           "w = wire-aware reward (HPWL at Poracle coordinates × 0.166 fF/µm).", ""]
    cmp = {}
    per = {}
    for b in [x for x in order if x in meta]:
        mt = meta[b]; P = mt["period_ps"]
        pd = {}
        for m, job in mt["job"].items():
            r = load(b, job)
            if r is None:
                missing.append(f"{b}/{m}"); continue
            pd[m] = P - r["wns"]
            rows.append({"bench": b, "method": m, "job": job, "period_ps": P,
                         "mapper_delay": mt["mapper_delay"][m], "post_delay": pd[m], **r})
        per[b] = pd
    for rw in ("nw", "w"):
        md += [f"## Reward: {rw}", "",
               "| bench | period | no search | best pile | random | MCTS (orig) | MCTS (fixed, PUCT=1) |",
               "|---|---|---|---|---|---|---|"]
        c = {k: [] for k in ["MCTS (orig) vs random", "MCTS (fixed, PUCT=1) vs random", "MCTS (orig) vs best pile",
                             "MCTS (orig) vs no search", "random vs no search", "best pile vs no search"]}
        for b, pd in per.items():
            mt = meta[b]
            ns_m = min(("dp", "dp_repair"), key=lambda m: mt["mapper_delay"][m])
            need = [ns_m, f"pile_{rw}"] + [f"{v}_{rw}_s{s}" for v in ("random", "mcts", "mctsc1") for s in SEEDS]
            if any(m not in pd for m in need):
                md.append(f"| {b} | {mt['period_ps']} | (incomplete) |||||"); continue
            ns = pd[ns_m]
            avg = lambda v: st.mean(pd[f"{v}_{rw}_s{s}"] for s in SEEDS)
            rnd, mc, mc1, pile = avg("random"), avg("mcts"), avg("mctsc1"), pd[f"pile_{rw}"]
            c["MCTS (orig) vs random"].append((mc, rnd)); c["MCTS (fixed, PUCT=1) vs random"].append((mc1, rnd))
            c["MCTS (orig) vs best pile"].append((mc, pile)); c["MCTS (orig) vs no search"].append((mc, ns))
            c["random vs no search"].append((rnd, ns)); c["best pile vs no search"].append((pile, ns))
            md.append(f"| {b} | {mt['period_ps']} | {ns:.1f} | {pile:.1f} | {rnd:.1f} | {mc:.1f} | {mc1:.1f} |")
        md += ["", "| comparison | geomean | better / tie / worse |", "|---|---|---|"]
        md += [f"| {k} | {gm(v):+.1f}% | {wtl(v)} |" for k, v in c.items() if v]
        md.append("")
        cmp[rw] = c
    # wire-aware vs released reward, same method
    md += ["## Wire-aware reward vs released reward (same method, post-route)", "",
           "| method | geomean (w vs nw) | better / tie / worse |", "|---|---|---|"]
    for v, name in (("pile", "best pile"), ("random", "random"), ("mcts", "MCTS (orig)"), ("mctsc1", "MCTS (fixed, PUCT=1)")):
        pairs = []
        for b, pd in per.items():
            if v == "pile":
                ks = [("pile_w", "pile_nw")]
            else:
                ks = [(f"{v}_w_s{s}", f"{v}_nw_s{s}") for s in SEEDS]
            if all(a in pd and c_ in pd for a, c_ in ks):
                pairs.append((st.mean(pd[a] for a, _ in ks), st.mean(pd[c_] for _, c_ in ks)))
        if pairs:
            md.append(f"| {name} | {gm(pairs):+.1f}% | {wtl(pairs)} |")
    # estimators
    est = ["map", "coord_centroid", "coord_root", "place"]
    md += ["", "## Do the estimates rank netlists like the real flow?", "",
           "Per bench over its distinct netlists. Spearman ρ of each estimate vs route delay; regret = how much slower "
           "after route the netlist the estimate picks is than the best one.", "",
           "| bench | n | " + " | ".join(f"ρ {e}" for e in est) + " | " + " | ".join(f"regret {e}" for e in est) + " |",
           "|---|---|" + "---|" * 8]
    agg = {e: ([], []) for e in est}
    for b in per:
        mt = meta[b]; P = mt["period_ps"]
        rws = []
        for job in sorted(set(mt["job"].values())):
            sd = stage_delays(b, job, P)
            if len(sd) == len(STAGES):
                rws.append(sd)
        if len(rws) < 3:
            md.append(f"| {b} | {len(rws)} | (incomplete) |"); continue
        best = min(r["route"] for r in rws)
        cells = []
        for e in est:
            v = spearman([r[e] for r in rws], [r["route"] for r in rws]); agg[e][0].append(v); cells.append(f"{v:+.2f}")
        for e in est:
            g = (min(rws, key=lambda r: r[e])["route"] - best) / best * 100; agg[e][1].append(g); cells.append(f"{g:.1f}%")
        md.append(f"| {b} | {len(rws)} | " + " | ".join(cells) + " |")
    if any(agg[e][0] for e in est):
        mn = lambda v: st.mean([x for x in v if not math.isnan(x)])
        md.append("| **mean** | | " + " | ".join(f"{mn(agg[e][0]):+.2f}" for e in est) + " | "
                  + " | ".join(f"{mn(agg[e][1]):.1f}%" for e in est) + " |")
    md += ["", "map = OpenROAD STA of the mapped netlist with no wires (= mapper's no-wire STA). coord_* = cells at "
           "Poracle coordinates (centroid of fanin nodes / own node), original sizes, estimate_parasitics -placement. "
           "place = ORFS 3_place (after placement + repair_design)."]
    if missing:
        md += ["", "Missing: " + ", ".join(missing)]
    open(f"{PR}/summary.md", "w").write("\n".join(md) + "\n")
    if rows:
        with open(f"{PR}/summary.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("\n".join(md))


if __name__ == "__main__":
    main()
