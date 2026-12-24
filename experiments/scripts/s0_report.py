#!/usr/bin/env python3
"""Stage 0 report: route delay (mean of 3 placement seeds) of each mapping knob vs PigMap. -> results_s0/summary.md

PigMap reference columns come from postroute2 (same ORFS config, same 3 seeds):
  no search   = DP or DP+repair, whichever the mapper's STA prefers (what the released flow would hand over)
  best search = best routed netlist from all of PigMap's search runs (an optimistic bound of what search found)
"""
import json, math, os, re, statistics as st, sys

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH, KNOBS  # noqa: E402


def rd(base, sfx, P):
    v = []
    for s in sfx:
        f = f"{base}{s}/6_report.json"
        ws = json.load(open(f)).get("finish__timing__setup__ws") if os.path.exists(f) else None
        if ws is not None:   # a run that failed in the final report stage has no WNS
            v.append(P - ws)
    return st.mean(v) if len(v) >= 2 else None


def area(base):
    f = f"{base}/6_report.json"
    if os.path.exists(f):
        return json.load(open(f)).get("finish__design__instance__area")
    return None


def main():
    meta = json.load(open(f"{W}/postroute2/meta.json"))
    pm = lambda b, j: rd(f"{W}/postroute2/work/logs/asap7/{b}/{j}", ("", "_seed2", "_seed3"), meta[b]["period_ps"])
    md = ["# Stage 0: other mapping knobs, no search", "",
          "Route delay (ps) = period − WNS after ORFS P&R, mean over 3 placement seeds. Bold = best in the row.", "",
          "| bench | PigMap no search | PigMap best search | " + " | ".join(KNOBS) + " |",
          "|---" * (3 + len(KNOBS)) + "|"]
    vs = {k: [] for k in KNOBS + ["best knob", "best ABC knob"]}
    areas = {k: [] for k in KNOBS}
    for b in BENCH:
        mt = meta[b]; P = mt["period_ps"]
        ns_m = min(("dp", "dp_repair"), key=lambda m: mt["mapper_delay"][m])
        ns = pm(b, mt["job"][ns_m])
        jobs = [d for d in os.listdir(f"{W}/postroute2/{b}") if os.path.isdir(f"{W}/postroute2/{b}/{d}")]
        allpm = [x for x in (pm(b, j) for j in jobs) if x is not None]
        best_pm = min(allpm) if allpm else None
        kv = {k: rd(f"{W}/stage0/work/logs/asap7/{b}/{k}", ("_seed0", "_seed2", "_seed3"), P) for k in KNOBS}
        ns_area = area(f"{W}/postroute2/work/logs/asap7/{b}/{mt['job'][ns_m]}")
        for k in KNOBS:
            a = area(f"{W}/stage0/work/logs/asap7/{b}/{k}_seed0")
            if a and ns_area:
                areas[k].append(a / ns_area)
        row = [ns, best_pm] + [kv[k] for k in KNOBS]
        lo = min(x for x in row if x is not None)
        f = lambda x: "–" if x is None else (f"**{x:.1f}**" if x == lo else f"{x:.1f}")
        md.append(f"| {b} | " + " | ".join(f(x) for x in row) + " |")
        if ns is None:
            continue
        for k in KNOBS:
            if kv[k] is not None:
                vs[k].append((kv[k], ns))
        got = [kv[k] for k in KNOBS if kv[k] is not None]
        if got:
            vs["best knob"].append((min(got), ns))
        ga = [kv[k] for k in KNOBS if k.startswith("abc") and kv[k] is not None]
        if ga:
            vs["best ABC knob"].append((min(ga), ns))
    md += ["", "Versus PigMap no search (negative = faster). \"best knob\" picks the best knob per bench after routing "
           "(an oracle, like \"PigMap best search\").", "",
           "| knob | geomean | faster / tie (±0.5%) / slower | benches | cell area vs no search (seed 0) |", "|---|---|---|---|---|"]
    for k, v in vs.items():
        if not v:
            continue
        g = (math.exp(st.mean(math.log(a / c) for a, c in v)) - 1) * 100
        w = sum(a < c * 0.995 for a, c in v); l = sum(a > c * 1.005 for a, c in v)
        ar = f"{(math.exp(st.mean(math.log(x) for x in areas[k])) - 1) * 100:+.0f}%" if areas.get(k) else "–"
        md.append(f"| {k} | {g:+.1f}% | {w} / {len(v) - w - l} / {l} | {len(v)} | {ar} |")
    os.makedirs(f"{W}/results_s0", exist_ok=True)
    open(f"{W}/results_s0/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
