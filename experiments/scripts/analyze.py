#!/usr/bin/env python3
"""Summarise runs/: does PigMap3's MCTS beat simpler search at the same budget?

Writes results/summary.md, results/summary.csv and (if matplotlib exists) results/anytime.png.
Delay = ABC `stime` delay (ps) of the complete netlist at each evaluated state,
exactly what the released mapper uses as its reward.
"""
import os
import re
import statistics as st
from collections import defaultdict

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EVAL_RE = re.compile(r"^EVAL it=(\d+) depth=(\d+) action=(-?\d+) delay=([-\d.e+]+)")
SEARCH = ["random", "mcts_orig", "mcts_fixed", "mcts_fixed_c1"]
BUDGET = 40  # evaluations every search run reaches


def load():
    data = defaultdict(lambda: defaultdict(dict))  # bench -> variant -> seed -> [delays]
    for bench in sorted(os.listdir(f"{W}/runs")):
        bdir = f"{W}/runs/{bench}"
        if not os.path.isdir(bdir) or bench.startswith("test"):
            continue
        for run in os.listdir(bdir):
            m = re.match(r"(.+)_s(\d+)$", run)
            log = f"{bdir}/{run}/run.log"
            if not m or not os.path.exists(log):
                continue
            text = open(log, errors="replace").read()
            if "BEST delay=" not in text:
                continue
            ds = [float(x.group(4)) for x in map(EVAL_RE.match, text.splitlines()) if x]
            data[bench][m.group(1)][int(m.group(2))] = ds
    return data


def best_at(ds, k):
    return min(ds[:k]) if ds else None


def fmt(x, nd=1):
    return "–" if x is None else f"{x:.{nd}f}"


def main():
    data = load()
    rows = []
    md = ["# Does PigMap3's MCTS help? (same STA as the released reward)", "",
          f"Delay in ps (ABC stime, ASAP7 RVT FF). Search variants: mean ± stdev over seeds of the best "
          f"delay within the first {BUDGET} evaluated netlists; `all` = over the whole run.", "",
          "| bench | DP | DP+repair | best of 4 single piles (evals) | random@%d | mcts_orig@%d | mcts_fixed@%d | mcts_fixed_c1@%d | MCTS vs random | MCTS vs no search | MCTS vs 4 piles |" % ((BUDGET,) * 4),
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for bench, vs in data.items():
        dp = vs.get("dp", {}).get(0, [None])[0]
        dpr = vs.get("dp_repair", {}).get(0, [None])[0]
        nosearch = min(x for x in (dp, dpr) if x is not None)
        piles = {k: min(vs[k][0]) for k in vs if k.startswith("fixed_a") and vs[k].get(0)}
        best_pile = min(piles.values()) if piles else None
        pile_evals = sum(len(vs[k][0]) for k in piles)
        cells, means = [], {}
        for v in SEARCH:
            runs = vs.get(v, {})
            vals = [best_at(ds, BUDGET) for ds in runs.values() if len(ds) >= 1]
            vals = [x for x in vals if x is not None]
            alls = [min(ds) for ds in runs.values() if ds]
            if vals:
                means[v] = st.mean(vals)
                sd = st.stdev(vals) if len(vals) > 1 else 0.0
                cells.append(f"{means[v]:.1f} ± {sd:.1f}")
            else:
                cells.append("–")
            rows.append({"bench": bench, "variant": v, "n": len(vals),
                         "mean_best_at_budget": means.get(v), "mean_best_all": st.mean(alls) if alls else None,
                         "mean_evals": st.mean(len(ds) for ds in runs.values()) if runs else None})
        mr = means.get("mcts_orig"), means.get("random")
        vs_rand = f"{(mr[0] - mr[1]) / mr[1] * 100:+.1f}%" if None not in mr else "–"
        vs_dp = f"{(mr[0] - nosearch) / nosearch * 100:+.1f}%" if mr[0] is not None else "–"
        vs_pile = f"{(mr[0] - best_pile) / best_pile * 100:+.1f}%" if mr[0] is not None and best_pile else "–"
        md.append(f"| {bench} | {fmt(dp)} | {fmt(dpr)} | {fmt(best_pile)} ({pile_evals}) | " + " | ".join(cells)
                  + f" | {vs_rand} | {vs_dp} | {vs_pile} |")
        rows.append({"bench": bench, "variant": "dp_repair", "n": 1, "mean_best_at_budget": dpr, "mean_best_all": dpr, "mean_evals": 1})
        rows.append({"bench": bench, "variant": "dp", "n": 1, "mean_best_at_budget": dp, "mean_best_all": dp, "mean_evals": 1})
        for k, v in sorted(piles.items()):
            rows.append({"bench": bench, "variant": k, "n": 1, "mean_best_at_budget": v, "mean_best_all": v,
                         "mean_evals": len(vs[k][0])})
    md += ["", "Negative % = MCTS (mcts_orig) gives a smaller (better) delay. No search = the better of DP and DP+repair."]
    os.makedirs(f"{W}/results", exist_ok=True)
    open(f"{W}/results/summary.md", "w").write("\n".join(md) + "\n")
    import csv
    with open(f"{W}/results/summary.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("\n".join(md))

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("(matplotlib not available, no plot)")
        return
    benches = list(data)
    cols = 3
    rows_n = (len(benches) + cols - 1) // cols
    fig, axes = plt.subplots(rows_n, cols, figsize=(4.2 * cols, 3.0 * rows_n), squeeze=False)
    colors = {"random": "#888888", "mcts_orig": "#2b6cb0", "mcts_fixed_c1": "#c05621"}
    for ax, bench in zip(axes.flat, benches):
        vs = data[bench]
        for v, c in colors.items():
            runs = list(vs.get(v, {}).values())
            if not runs:
                continue
            n = max(len(r) for r in runs)
            curve = []
            for k in range(1, n + 1):
                vals = [best_at(r, k) for r in runs if len(r) >= k]
                curve.append(st.mean(vals) if vals else None)
            ax.plot(range(1, n + 1), curve, color=c, label=v, lw=1.6)
        dp = vs.get("dp", {}).get(0, [None])[0]
        if dp:
            ax.axhline(dp, color="#2f855a", ls="--", lw=1.2, label="DP (no search)")
        ax.set_title(bench, fontsize=10)
        ax.set_xlabel("evaluated netlists", fontsize=8)
        ax.set_ylabel("best delay so far (ps)", fontsize=8)
        ax.tick_params(labelsize=7)
    for ax in list(axes.flat)[len(benches):]:
        ax.axis("off")
    axes.flat[0].legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(f"{W}/results/anytime.png", dpi=140)
    print("wrote results/anytime.png")


if __name__ == "__main__":
    main()
