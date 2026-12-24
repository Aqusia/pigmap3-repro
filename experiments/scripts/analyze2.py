#!/usr/bin/env python3
"""Summarise runs2/ (larger EPFL circuits, no-wire vs wire-aware reward).

For each reward (nw / w) and bench: DP, DP+repair, best single pile, and for the search methods
the mean over seeds of the best delay within the first BUDGET evaluations, all measured by THAT
reward's STA (w = HPWL wire load at Poracle coordinates). Writes results2/summary.md.
"""
import os
import re
import statistics as st
from collections import defaultdict
from math import exp, log

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL_RE = re.compile(r"^EVAL it=(\d+) depth=(\d+) action=(-?\d+) delay=([-\d.e+]+)")
SEARCH = ["random", "mcts_orig", "mcts_fixed_c1"]
BUDGET = 40
BENCH = ["bar", "sin", "arbiter", "voter", "square", "sqrt", "multiplier", "log2", "mem_ctrl"]
TIE = 0.5


def load():
    data = defaultdict(lambda: defaultdict(lambda: defaultdict(dict)))  # rw -> bench -> variant -> seed -> [d]
    for b in BENCH:
        for rw in ("nw", "w"):
            d = f"{W}/runs2/{b}/{rw}"
            if not os.path.isdir(d):
                continue
            for run in os.listdir(d):
                m = re.match(r"(.+)_s(\d+)$", run)
                log_ = f"{d}/{run}/run.log"
                if not m or not os.path.exists(log_):
                    continue
                text = open(log_, errors="replace").read()
                if "BEST delay=" not in text:
                    continue
                ds = [float(x.group(4)) for x in map(EVAL_RE.match, text.splitlines()) if x]
                data[rw][b][m.group(1)][int(m.group(2))] = ds
    return data


def gm(xs):
    return exp(sum(map(log, xs)) / len(xs)) if xs else None


def cmp_row(name, pairs):
    """pairs: list of (a, b); reports geomean(a/b)-1 and W/T/L of a vs b."""
    pairs = [(a, b) for a, b in pairs if a and b]
    if not pairs:
        return f"| {name} | – | – |"
    r = gm([a / b for a, b in pairs])
    w = sum(a < b * (1 - TIE / 100) for a, b in pairs)
    l = sum(a > b * (1 + TIE / 100) for a, b in pairs)
    return f"| {name} | {(r - 1) * 100:+.1f}% | {w} / {len(pairs) - w - l} / {l} |"


def main():
    data = load()
    md = ["# Larger EPFL circuits: MCTS vs simpler search, no-wire vs wire-aware reward", "",
          f"Each search value = mean over seeds of the best delay among the first {BUDGET} evaluated netlists, "
          "measured by the reward's own STA (nw: ABC stime without wires; w: + 0.166 fF/µm × HPWL at Poracle "
          "coordinates). Delay in ps.", ""]
    for rw, title in (("nw", "No-wire reward (released)"), ("w", "Wire-aware reward")):
        md += [f"## {title}", "",
               "| bench | DP | DP+repair | best pile | random | MCTS (orig) | MCTS (fixed, PUCT=1) |",
               "|---|---|---|---|---|---|---|"]
        per = {}
        for b in BENCH:
            vs = data[rw].get(b)
            if not vs:
                continue
            g = lambda v: (vs.get(v, {}).get(0) or [None])[0]
            dp, dpr = g("dp"), g("dp_repair")
            piles = [min(vs[k][0]) for k in vs if k.startswith("fixed_a") and vs[k].get(0)]
            row = {"dp": dp, "dpr": dpr, "pile": min(piles) if len(piles) == 4 else None}
            cells = []
            for v in SEARCH:
                vals = [min(ds[:BUDGET]) for ds in vs.get(v, {}).values() if ds]
                row[v] = st.mean(vals) if vals else None
                cells.append(f"{row[v]:.1f} ({len(vals)})" if vals else "–")
            row["nos"] = min(x for x in (dp, dpr) if x) if (dp or dpr) else None
            per[b] = row
            f = lambda x: f"{x:.1f}" if x else "–"
            md.append(f"| {b} | {f(dp)} | {f(dpr)} | {f(row['pile'])} | " + " | ".join(cells) + " |")
        md += ["", "| comparison | geomean | better / tie / worse |", "|---|---|---|"]
        R = per.values()
        md.append(cmp_row("MCTS (orig) vs random", [(r["mcts_orig"], r["random"]) for r in R]))
        md.append(cmp_row("MCTS (fixed, PUCT=1) vs random", [(r["mcts_fixed_c1"], r["random"]) for r in R]))
        md.append(cmp_row("MCTS (orig) vs best pile", [(r["mcts_orig"], r["pile"]) for r in R]))
        md.append(cmp_row("MCTS (orig) vs no search", [(r["mcts_orig"], r["nos"]) for r in R]))
        md.append(cmp_row("random vs no search", [(r["random"], r["nos"]) for r in R]))
        md.append(cmp_row("best pile vs no search", [(r["pile"], r["nos"]) for r in R]))
        md.append("")
    md.append(f"Negative % = the first method has the smaller delay. Tie = within ±{TIE}%. "
              "No search = the better of DP and DP+repair. (n) = number of seeds.")
    os.makedirs(f"{W}/results2", exist_ok=True)
    open(f"{W}/results2/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
