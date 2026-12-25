#!/usr/bin/env python3
"""Multi-seed P&R: how noisy is post-route timing, and do the method comparisons survive?

Each distinct netlist was routed with the default placement seed and GPL_RANDOM_SEED = 2, 3.
Delay = period - final WNS. Writes results_seed/summary.md and per_netlist.csv.
"""
import csv, hashlib, json, math, os, statistics as st, sys

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from est_collect import EST, spearman  # noqa: E402

SEEDS = ["", "_seed2", "_seed3"]   # "" = original run (default seed)


def route(pr, b, job, sfx, P):
    f = f"{W}/{pr}/work/logs/asap7/{b}/{job}{sfx}/6_report.json"
    if not os.path.exists(f):
        return None
    return P - json.load(open(f))["finish__timing__setup__ws"]


def est(pr, b, job, e, P):
    f = f"{W}/{pr}/{b}/{job}/sta_{e}.txt"
    if not os.path.exists(f) or not os.path.getsize(f):
        return None
    return P - float(dict(l.split()[:2] for l in open(f) if l.strip())["wns"])


def load():
    """-> {(set, bench): {"P", "method_job": {method: job}, "net": {job: [d per seed]}, "mapper": {method: d}}}"""
    out = {}
    for pr, size in (("postroute", "small"), ("postroute2", "large")):
        meta = json.load(open(f"{W}/{pr}/meta.json"))
        for b, mt in meta.items():
            P = mt["period_ps"]
            mj = {}
            if "job" in mt:
                mj = dict(mt["job"])
            else:  # small set: methods with identical netlists share the first one's runs
                first = {}
                for m in mt["mapper_delay"]:
                    h = hashlib.md5(open(f"{W}/{pr}/{b}/{m}/netlist.v", "rb").read()).hexdigest()
                    mj[m] = first.setdefault(h, m)
            net = {}
            for job in set(mj.values()):
                ds = [route(pr, b, job, s, P) for s in SEEDS]
                if all(d is not None for d in ds):
                    net[job] = ds
            out[(size, b)] = {"pr": pr, "P": P, "method_job": mj, "net": net, "mapper": mt["mapper_delay"]}
    return out


def gm(pairs):
    return (math.exp(st.mean(math.log(a / c) for a, c in pairs)) - 1) * 100 if pairs else float("nan")


def wtl(pairs, tol=0.005):
    w = sum(1 for a, c in pairs if a < c * (1 - tol)); l = sum(1 for a, c in pairs if a > c * (1 + tol))
    return f"{w}/{len(pairs) - w - l}/{l}"


def comparisons(D, pick):
    """pick(seed_index or None=mean) -> list of named comparisons {name: [(a, c) per bench]}"""
    res = {}
    for (size, b), d in D.items():
        net, mj = d["net"], d["method_job"]
        def val(m, k):
            j = mj.get(m)
            if j not in net:
                return None
            return st.mean(net[j]) if k is None else net[j][k]
        for name, (A, C) in pick(size, d).items():
            for k in [None, 0, 1, 2]:
                a = [val(m, k) for m in A]; c = [val(m, k) for m in C]
                if None in a or None in c or not a or not c:
                    continue
                res.setdefault((size, name), {}).setdefault(k, []).append((st.mean(a), st.mean(c)))
    return res


def picks(size, d):
    mt = d["mapper"]
    ns = min(("dp", "dp_repair"), key=lambda m: mt[m])
    if size == "small":
        S = [1, 2, 3, 4, 5]
        R = [f"random_s{s}" for s in S]; M = [f"mcts_orig_s{s}" for s in S]
        return {"MCTS vs random": (M, R), "MCTS vs best pile": (M, ["pile"]), "MCTS vs no search": (M, [ns]),
                "random vs no search": (R, [ns]), "best pile vs no search": (["pile"], [ns])}
    S = [1, 2, 3]
    out = {}
    for rw in ("nw", "w"):
        R = [f"random_{rw}_s{s}" for s in S]; M = [f"mcts_{rw}_s{s}" for s in S]; M1 = [f"mctsc1_{rw}_s{s}" for s in S]
        out.update({f"[{rw}] MCTS vs random": (M, R), f"[{rw}] MCTS(reward-steered) vs random": (M1, R),
                    f"[{rw}] MCTS vs best pile": (M, [f"pile_{rw}"]), f"[{rw}] MCTS vs no search": (M, [ns]),
                    f"[{rw}] random vs no search": (R, [ns]), f"[{rw}] best pile vs no search": ([f"pile_{rw}"], [ns])})
    for v in ("random", "mcts"):
        out[f"wire vs no-wire reward ({v})"] = ([f"{v}_w_s{s}" for s in S], [f"{v}_nw_s{s}" for s in S])
    return out


def main():
    D = load()
    os.makedirs(f"{W}/results_seed", exist_ok=True)
    md = ["# Multi-seed P&R (3 placement seeds per distinct netlist)", ""]
    # 1. noise
    md += ["## 1. How noisy is one P&R run?", "",
           "Per bench: CV = stdev/mean of the 3 routed delays of one netlist (median over netlists); "
           "ρ seed-vs-seed = mean Spearman between the netlist rankings of two seeds; spread = max/min − 1 of the "
           "3-seed mean delay across the bench's netlists.", "",
           "| set | bench | netlists | median CV | max CV | ρ seed-vs-seed | spread of means |", "|---|---|---|---|---|---|---|"]
    rows, cvs, rhos = [], [], []
    for (size, b), d in D.items():
        net = d["net"]
        if len(net) < 2:
            md.append(f"| {size} | {b} | {len(net)} | (incomplete) |||"); continue
        cv = [st.stdev(v) / st.mean(v) * 100 for v in net.values()]
        r = [spearman([v[i] for v in net.values()], [v[j] for v in net.values()]) for i, j in ((0, 1), (0, 2), (1, 2))] \
            if len(net) >= 3 else [float("nan")]
        r = [x for x in r if not math.isnan(x)]
        means = [st.mean(v) for v in net.values()]
        cvs += cv; rhos += r
        md.append(f"| {size} | {b} | {len(net)} | {st.median(cv):.1f}% | {max(cv):.1f}% | "
                  f"{(st.mean(r) if r else float('nan')):+.2f} | {(max(means) / min(means) - 1) * 100:.1f}% |")
        for job, v in net.items():
            rows.append({"set": size, "bench": b, "job": job, "d_default": v[0], "d_seed2": v[1], "d_seed3": v[2]})
    md += ["", f"Over all netlists: median CV {st.median(cvs):.1f}%, 90th percentile "
           f"{sorted(cvs)[int(0.9 * len(cvs))]:.1f}%; mean seed-vs-seed ρ {st.mean(rhos):+.2f}.", ""]
    # 2. comparisons
    md += ["## 2. Method comparisons, per seed and 3-seed mean", "",
           "Geomean over benches of (first / second − 1); negative = first is better. Each single seed is what a "
           "one-run comparison would have reported. W/T/L on the 3-seed mean, ±0.5% tie band.", "",
           "| set | comparison | default seed | seed 2 | seed 3 | **3-seed mean** | W/T/L (mean) | benches |",
           "|---|---|---|---|---|---|---|---|"]
    C = comparisons(D, picks)
    for (size, name), by in C.items():
        cells = [f"{gm(by[k]):+.1f}%" if k in by else "–" for k in (0, 1, 2)]
        mean = by.get(None, [])
        md.append(f"| {size} | {name} | " + " | ".join(cells) + f" | **{gm(mean):+.1f}%** | {wtl(mean)} | {len(mean)} |")
    # 3. estimators vs denoised target
    md += ["", "## 3. Estimators against the 3-seed mean (less noisy target)", "",
           "| estimator | ρ vs single run (default seed) | ρ vs 3-seed mean |", "|---|---|---|"]
    for e, _ in EST + [("route", "")]:
        r1, r3 = [], []
        for (size, b), d in D.items():
            net = d["net"]; P = d["P"]
            if len(net) < 3:
                continue
            if e == "route":   # one seed as an estimate of the other seeds' mean
                xs = [v[0] for v in net.values()]; y1 = [v[0] for v in net.values()]
                y3 = [st.mean(v[1:]) for v in net.values()]
                r3.append(spearman(xs, y3)); continue
            xs = [est(d["pr"], b, j, e, P) for j in net]
            if None in xs:
                continue
            r1.append(spearman(xs, [v[0] for v in net.values()]))
            r3.append(spearman(xs, [st.mean(v) for v in net.values()]))
        f = lambda v: f"{st.mean([x for x in v if not math.isnan(x)]):+.2f}" if v else "–"
        label = "one routed run (default seed) → mean of seeds 2, 3" if e == "route" else f"`{e}`"
        md.append(f"| {label} | {f(r1)} | {f(r3)} |")
    open(f"{W}/results_seed/summary.md", "w").write("\n".join(md) + "\n")
    if rows:
        with open(f"{W}/results_seed/per_netlist.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print("\n".join(md))


if __name__ == "__main__":
    main()
