#!/usr/bin/env python3
"""Collect post-route results -> postroute/summary.md, postroute/summary.csv.

Post-route delay = clock period - final WNS (inputs/outputs have 0 delay, so this is
the critical path delay after ORFS place, repair, CTS and detailed route, SPEF-based STA).
"""
import csv, hashlib, json, math, os, statistics as st

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = f"{W}/postroute"
KEYS = {"wns": "finish__timing__setup__ws", "tns": "finish__timing__setup__tns",
        "area": "finish__design__instance__area__stdcell", "cells": "finish__design__instance__count__stdcell"}
SEEDS = [1, 2, 3, 4, 5]


def load(b, m):
    f = f"{PR}/work/logs/asap7/{b}/{m}/6_report.json"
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


def gm(ratios):
    return (math.exp(st.mean(math.log(r) for r in ratios)) - 1) * 100 if ratios else float("nan")


def wtl(pairs, tol=0.005):
    w = sum(1 for a, b in pairs if a < b * (1 - tol)); l = sum(1 for a, b in pairs if a > b * (1 + tol))
    return f"{w}/{len(pairs) - w - l}/{l}"


STAGES = ["map", "coord_centroid", "coord_root", "place", "route"]


def stage_delays(b, m, P):
    out = {}
    for s in STAGES:
        f = f"{PR}/{b}/{m}/sta_{s}.txt"
        if os.path.exists(f) and os.path.getsize(f):
            d = dict(l.split()[:2] for l in open(f) if l.strip())
            out[s] = P - float(d["wns"])
    return out


def estimator_section(meta):
    """How well does each pre-route estimate rank the netlists of one bench?"""
    est = ["mapper", "coord_centroid", "coord_root", "place"]
    md = ["", "## Do the estimates rank netlists like the real flow?", "",
          "Per bench, over its distinct netlists (identical netlists counted once). Spearman ρ between each estimate "
          "and the ORFS place / route delay; `regret` = how much slower (post-route) the netlist the estimate picks "
          "is than the best post-route netlist.", "",
          "| bench | n | " + " | ".join(f"ρ {e}→place" for e in est[:3]) + " | " + " | ".join(f"ρ {e}→route" for e in est)
          + " | " + " | ".join(f"regret {e}" for e in est) + " |",
          "|---|---|" + "---|" * (3 + 4 + 4)]
    agg = {k: [] for k in ["p_" + e for e in est[:3]] + ["r_" + e for e in est] + ["g_" + e for e in est]}
    for b, mt in meta.items():
        P = mt["period_ps"]
        seen, rows = set(), []
        for m in mt["mapper_delay"]:
            f = f"{PR}/{b}/{m}/netlist.v"
            h = hashlib.md5(open(f, "rb").read()).hexdigest()
            sd = stage_delays(b, m, P)
            if h in seen or len(sd) < len(STAGES):
                continue
            seen.add(h)
            rows.append({"mapper": mt["mapper_delay"][m], **sd})
        if len(rows) < 3:
            md.append(f"| {b} | {len(rows)} | (incomplete) |"); continue
        best_route = min(r["route"] for r in rows)
        cells = []
        for e in est[:3]:
            v = spearman([r[e] for r in rows], [r["place"] for r in rows]); agg["p_" + e].append(v); cells.append(f"{v:+.2f}")
        for e in est:
            v = spearman([r[e] for r in rows], [r["route"] for r in rows]); agg["r_" + e].append(v); cells.append(f"{v:+.2f}")
        for e in est:
            pick = min(rows, key=lambda r: r[e])["route"]
            g = (pick - best_route) / best_route * 100; agg["g_" + e].append(g); cells.append(f"{g:.1f}%")
        md.append(f"| {b} | {len(rows)} | " + " | ".join(cells) + " |")
    mean = lambda v: st.mean([x for x in v if not math.isnan(x)]) if any(not math.isnan(x) for x in v) else float("nan")
    md.append("| **mean** | | " + " | ".join(
        (f"{mean(agg[k]):+.2f}" if not k.startswith("g_") else f"{mean(agg[k]):.1f}%") for k in agg) + " |")
    md += ["", "mapper = ABC stime in the mapper (no wires). coord_centroid = cells at the mean of their fanin nodes' "
           "Poracle coordinates (phyLS rule); coord_root = cells at their own node's coordinate; both unlegalized, "
           "original cell sizes, wires from OpenROAD estimate_parasitics -placement. place = ORFS 3_place "
           "(after placement + repair_design)."]
    return md


def main():
    meta = json.load(open(f"{PR}/meta.json"))
    rows, md = [], []
    md += ["# Post-route check (ORFS, ASAP7)", "",
           "Post-route delay = clock period − final WNS (ps). Clock period = 0.8 × the smallest mapper delay "
           "among the bench's netlists. random / MCTS = mean over 5 seeds of each run's best netlist.", "",
           "| bench | period | no search (DP / DP+repair) | best pile | random | MCTS | MCTS vs random | MCTS vs pile | MCTS vs no search | ρ(mapper, post-route) |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    cmp = {"mcts_vs_random": [], "mcts_vs_pile": [], "mcts_vs_nosearch": [], "random_vs_nosearch": [], "pile_vs_nosearch": [],
           "area_mcts_vs_nosearch": [], "area_mcts_vs_random": []}
    missing = []
    for b, mt in meta.items():
        P = mt["period_ps"]
        res = {}
        for m in mt["mapper_delay"]:
            r = load(b, m)
            if r is None:
                missing.append(f"{b}/{m}"); continue
            r["post_delay"] = P - r["wns"]
            res[m] = r
            rows.append({"bench": b, "method": m, "period_ps": P, "mapper_delay": mt["mapper_delay"][m], **r})
        need = ["dp", "dp_repair", "pile"] + [f"{v}_s{s}" for v in ("random", "mcts_orig") for s in SEEDS]
        if any(m not in res for m in need):
            md.append(f"| {b} | {P} | (incomplete) |||||||"); continue
        # no search = the netlist the mapper itself would pick (smaller mapper delay)
        ns = min(("dp", "dp_repair"), key=lambda m: mt["mapper_delay"][m])
        pd = lambda m: res[m]["post_delay"]
        rnd = st.mean(pd(f"random_s{s}") for s in SEEDS)
        mc = st.mean(pd(f"mcts_orig_s{s}") for s in SEEDS)
        ar = lambda v: st.mean(res[f"{v}_s{s}"]["area"] for s in SEEDS)
        cmp["mcts_vs_random"].append((mc, rnd)); cmp["mcts_vs_pile"].append((mc, pd("pile")))
        cmp["mcts_vs_nosearch"].append((mc, pd(ns))); cmp["random_vs_nosearch"].append((rnd, pd(ns)))
        cmp["pile_vs_nosearch"].append((pd("pile"), pd(ns)))
        cmp["area_mcts_vs_nosearch"].append((ar("mcts_orig"), res[ns]["area"]))
        cmp["area_mcts_vs_random"].append((ar("mcts_orig"), ar("random")))
        ms = list(res)
        rho = spearman([mt["mapper_delay"][m] for m in ms], [pd(m) for m in ms])
        pct = lambda a, c: f"{(a - c) / c * 100:+.1f}%"
        md.append(f"| {b} | {P} | {pd('dp'):.1f} / {pd('dp_repair'):.1f} | {pd('pile'):.1f} | {rnd:.1f} | {mc:.1f} | "
                  f"{pct(mc, rnd)} | {pct(mc, pd('pile'))} | {pct(mc, pd(ns))} | {rho:+.2f} |")
    md += ["", "Geomean over benches (negative = first is better; W/T/L with ±0.5% tie band):", "",
           "| comparison | geomean | better / tie / worse |", "|---|---|---|"]
    for k, pairs in cmp.items():
        md.append(f"| {k} | {gm([a / c for a, c in pairs]):+.1f}% | {wtl(pairs)} |")
    md += ["", "No search = whichever of DP / DP+repair has the smaller mapper delay. "
           "ρ = Spearman rank correlation between mapper delay and post-route delay over the bench's 13 netlists."]
    if missing:
        md += ["", "Missing (no 6_report.json): " + ", ".join(missing)]
    md += estimator_section(meta)
    open(f"{PR}/summary.md", "w").write("\n".join(md) + "\n")
    if rows:
        with open(f"{PR}/summary.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("\n".join(md))


if __name__ == "__main__":
    main()
