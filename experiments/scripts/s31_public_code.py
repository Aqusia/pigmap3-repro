#!/usr/bin/env python3
"""Public code and netlists of the papers, routed in our flow: tables from the per-seed measurements in results_s31/*.csv
usage: s31_public_code.py        -> results_s31/tables.md   (needs nothing but Python)
A method counts on a circuit only if all three P&R seeds (0, 2, 3) finished; averages are geometric means of the ratios of the seed means."""
import csv, math, os, statistics as st
O = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results_s31"); out = []; p = out.append
NAME = {"orig": "dch; map", "emo": "E-morphic's ABC baseline", "orfs": "ORFS script", "fix8": "fixed 8 steps", "plain_s": "map only", "esyn_s": "E-morphic", "cristal_s": "CRISTAL", "pigmap2_s": "PigMap2 + sizing", "pigmap2": "PigMap2 as published",
        "yosys": "Yosys (authors)", "pigmap3": "PigMap3 (authors)", "yosys_s": "Yosys + sizing", "pigmap3_s": "PigMap3 + sizing", "map": "dch; map + sizing"}
CLOCK = {"mem_ctrl": "1", "usb_funct": "1", "pci_bridge": "1", "systemcaes": "0.7", "aes_core": "0.7", "ac97_ctrl": "0.7", "des_perf": "0.5"}
pct = lambda x: f"{(x - 1) * 100:+.1f}%".replace("-", "−"); load = lambda f: list(csv.DictReader(open(f"{O}/{f}.csv")))


def means(rows, key):
    G = {}
    for r in rows: G.setdefault(tuple(r[k] for k in key), []).append(r)
    return {k: {c: st.mean(float(r[c]) for r in v) for c in ("delay_ps", "area_um2", "power_mW", "worst_slack_ps")} | {"sd": st.stdev(float(r["delay_ps"]) for r in v)} for k, v in G.items() if len(v) == 3 and all(r["status"] == "ok" for r in v)}


def values(D, C, M):
    p("| circuit | " + " | ".join(NAME[m] for m in M) + " |"); p("|---|" + "---:|" * len(M))
    for c in C: p(f"| {c} | " + " | ".join(f"{D[c, m]['delay_ps']:.0f} ± {D[c, m]['sd']:.0f} / {D[c, m]['area_um2']:.0f}" if (c, m) in D else "–" for m in M) + " |")
    p("")


def ratios(D, C, P, power=False):
    """per circuit, delay of a against b; then the averages"""
    R = {q: {c: {k: D[c, q[0]][k] / D[c, q[1]][k] for k in ("delay_ps", "area_um2", "power_mW")} for c in C if (c, q[0]) in D and (c, q[1]) in D} for q in P}; g = lambda q, k: math.exp(st.mean(math.log(x[k]) for x in R[q].values()))
    p("| delay | " + " | ".join(f"{NAME.get(a, a)} vs {NAME.get(b, b)}" for a, b in P) + " |"); p("|---|" + "---:|" * len(P))
    for c in C:
        if any(c in R[q] for q in P): p(f"| {c} | " + " | ".join(pct(R[q][c]["delay_ps"]) if c in R[q] else "–" for q in P) + " |")
    w = lambda q: [x["delay_ps"] for x in R[q].values()]
    p("| **average** | " + " | ".join(f"**{pct(g(q, 'delay_ps'))}**" for q in P) + " |"); p("| median | " + " | ".join(pct(st.median(w(q))) for q in P) + " |")
    p("| faster / within 1% / slower | " + " | ".join(f"{sum(x < .99 for x in w(q))} / {sum(.99 <= x <= 1.01 for x in w(q))} / {sum(x > 1.01 for x in w(q))}" for q in P) + " |"); p("| area, average | " + " | ".join(pct(g(q, "area_um2")) for q in P) + " |")
    if power: p("| power, average | " + " | ".join(pct(g(q, "power_mW")) for q in P) + " |")
    p(""); return R


p("# Public code and netlists of the papers, routed in our flow: every circuit\n\nMade by `s31_public_code.py` from the csv files in this folder. Delay in ps (mean ± standard deviation of P&R seeds 0, 2, 3) / cell area in um². Averages are geometric means of ratios; negative = faster or smaller. – = not available or not all seeds finished.\n")
E = load("epfl"); D = means(E, ("circuit", "method")); C = list(dict.fromkeys(r["circuit"] for r in E)); per = {r["circuit"]: r["period_ps"] for r in E}
p("## 1. EPFL circuits\n\nClock periods (ps): " + ", ".join(f"{c} {float(per[c]):g}" for c in C) + "\n"); values(D, C, ["orig", "fix8", "emo", "orfs", "plain_s"]); values(D, C, ["esyn_s", "cristal_s", "pigmap2_s", "pigmap2"])
p("### Against `dch; map` and the fixed 8 steps\n"); ratios(D, C, [("esyn_s", "orig"), ("esyn_s", "fix8"), ("cristal_s", "orig"), ("cristal_s", "fix8"), ("fix8", "orig")])
p("### E-morphic and CRISTAL against E-morphic's own ABC baseline\n"); ratios(D, C, [("esyn_s", "emo"), ("cristal_s", "emo")])
p("### PigMap2\n"); ratios(D, C, [("pigmap2_s", "orig"), ("pigmap2_s", "fix8"), ("pigmap2_s", "plain_s"), ("pigmap2", "orig"), ("pigmap2", "fix8")])
N = {(r["circuit"], r["start"], r["setting"]): int(r["cells_replaced"]) for r in load("cpa_cells")}
p("## 2. CPA-Remap\n\n`cpa0` = as released, `cpa2` = looser setting (`dch; map`, a path may get 10% slower). The reference is the same routed netlist sent through P&R again without a change (`ctl`). Runs where CPA-Remap replaced no cell equal the reference and were not routed.\n")
for s, t in (("fix8", "fixed 8 steps"), ("orig", "dch; map")):
    p(f"### Starting from `{t}`\n\n| circuit | routed again, no change | cells replaced, cpa0 | cpa0 | cells replaced, cpa2 | cpa2 |\n|---|---:|---:|---:|---:|---:|"); Q = {k: [] for k in ("cpa0", "cpa2")}
    for c in C:
        L = []
        for k in Q:
            if (c, f"{k}_{s}") in D: q = [D[c, f"{k}_{s}"][x] / D[c, f"ctl_{s}"][x] for x in ("delay_ps", "area_um2")]; Q[k].append(q); L += [N[c, s, k], f"{D[c, f'{k}_{s}']['delay_ps']:.0f} ({pct(q[0])})"]
            else: L += [N[c, s, k], "–"]
        p(f"| {c} | " + (f"{D[c, 'ctl_' + s]['delay_ps']:.0f}" if (c, "ctl_" + s) in D else "–") + " | " + " | ".join(map(str, L)) + " |")
    f = lambda k, i: pct(math.exp(st.mean(math.log(q[i]) for q in Q[k])))
    p(f"| **average delay** | | | **{f('cpa0', 0)}** ({len(Q['cpa0'])} circuits) | | **{f('cpa2', 0)}** ({len(Q['cpa2'])} circuits) |\n| average area | | | {f('cpa0', 1)} | | {f('cpa2', 1)} |\n")
I = load("iwls"); W = ["yosys", "pigmap3", "yosys_s", "pigmap3_s", "map", "fix8"]; T = [r for r in I if CLOCK.get(r["design"]) == r["clock_scale"]]; D = means(T, ("design", "method")); C = list(CLOCK)
p("## 3. PigMap3's own designs (IWLS 2005)\n\nDelay = period of the first clock − worst slack. Clock = the authors' period times the factor in brackets, tightened where every netlist met it.\n"); NAMEC = [f"{c} (×{CLOCK[c]})" for c in C]; D2 = {(f"{c} (×{CLOCK[c]})", m): v for (c, m), v in D.items()}
values(D2, NAMEC, W); ratios(D2, NAMEC, [("pigmap3", "yosys"), ("pigmap3_s", "yosys_s"), ("fix8", "yosys_s"), ("fix8", "pigmap3_s"), ("map", "pigmap3_s")], True)
p("### Worst slack and power\n\nWorst slack in ps (negative = too slow) / power in mW.\n\n| design | " + " | ".join(NAME[m] for m in W) + " |\n|---|" + "---:|" * len(W)); [p(f"| {c} | " + " | ".join(f"{D2[c, m]['worst_slack_ps']:.0f} / {D2[c, m]['power_mW']:.1f}".replace("-", "−") for m in W) + " |") for c in NAMEC]
p("\n### `wb_conmax`: how often the router finished\n\nThree seeds at each of two clocks (×1, ×0.7). Violations left = after the last complete iteration when the run was stopped.\n\n| netlist | core area (um²) | finished | violations left in the others |\n|---|---:|---:|---|")
for m in W: v = [r for r in I if r["design"] == "wb_conmax" and r["method"] == m]; b = [int(r["route_violations"]) for r in v if r["status"] != "ok"]; p(f"| {NAME[m]} | {float(v[0]['core_area_um2']):.0f} | {len(v) - len(b)} / {len(v)} | {', '.join(f'{x:,}' for x in sorted(b)) or '–'} |")
open(f"{O}/tables.md", "w").write("\n".join(out) + "\n"); print("\n".join(out))
