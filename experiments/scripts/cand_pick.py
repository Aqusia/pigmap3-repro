#!/usr/bin/env python3
"""Does picking the netlist with a better estimator improve post-route timing?

For each bench and each search run (random / mcts_orig, nw reward, seeds 1-3), among the netlists that run
evaluated:
  by_map : smallest mapper STA (what PigMap3 returns)
  by_rsz : smallest coord_rsz (Poracle positions + repair_design + repair_timing)
  by_rsz+: by_rsz, but the no-search netlists (dp, dp_repair) are also candidates
and for no search: the mapper's choice between dp / dp_repair vs coord_rsz's choice.
Every picked netlist is routed with 3 placement seeds (reusing postroute2 runs when the netlist is identical).

Usage: cand_pick.py jobs    -> cand/prjobs.lst ("cand <b>/<c> <seed>") for picks not routed yet
       cand_pick.py report  -> results_pick/summary.md
"""
import hashlib, json, math, os, statistics as st, sys

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = ["bar", "sin", "arbiter", "voter", "square", "sqrt", "multiplier", "log2", "mem_ctrl"]
RUNS = [f"{v}_s{s}" for v in ("random", "mcts_orig") for s in (1, 2, 3)]
SEEDS = [("", "_seed2", "_seed3"), ("_seed0", "_seed2", "_seed3")]   # postroute2 naming, cand naming


def score(b, c, e, P):
    f = f"{W}/cand/{b}/{c}/sta_{e}.txt"
    if not os.path.exists(f) or not os.path.getsize(f):
        return None
    return P - float(dict(l.split()[:2] for l in open(f) if l.strip())["wns"])


def routed_jobs(b):
    """md5 of netlist -> postroute2 job"""
    out = {}
    for d in os.listdir(f"{W}/postroute2/{b}"):
        f = f"{W}/postroute2/{b}/{d}/netlist.v"
        logs = f"{W}/postroute2/work/logs/asap7/{b}/{d}"
        # only count it as routed when all three seed runs finished (log2/dp, mem_ctrl/dp, sin/dp did not)
        if os.path.exists(f) and all(os.path.exists(f"{logs}{s}/6_report.json") for s in SEEDS[0]):
            out.setdefault(hashlib.md5(open(f, "rb").read()).hexdigest(), d)
    return out


def route(b, c, idx, routed, P):
    """3 routed delays of candidate c (None where missing)."""
    md5 = idx["cands"][c]["md5"]
    if md5 in routed:
        base, sfx = f"{W}/postroute2/work/logs/asap7/{b}/{routed[md5]}", SEEDS[0]
    else:
        base, sfx = f"{W}/cand/work/logs/asap7/{b}/{c}", SEEDS[1]
    out = []
    for s in sfx:
        f = f"{base}{s}/6_report.json"
        out.append(P - json.load(open(f))["finish__timing__setup__ws"] if os.path.exists(f) else None)
    return out


def picks(b):
    idx = json.load(open(f"{W}/cand/{b}/index.json"))
    P = idx["period_ps"]
    sc = {c: (score(b, c, "map", P), score(b, c, "coord_rsz", P)) for c in idx["cands"]}
    of_run = {r: [c for c, v in idx["cands"].items() if any(s.startswith(r + "/") for s in v["sources"])] for r in RUNS}
    ns = [c for c, v in idx["cands"].items() if any(s.startswith("nosearch/") for s in v["sources"])]
    dp = {s.split("/")[1]: c for c, v in idx["cands"].items() for s in v["sources"] if s.startswith("nosearch/")}
    ok = lambda cs, k: [c for c in cs if sc[c][k] is not None]
    res = {"P": P, "idx": idx, "runs": {}, "n_cand": {r: len(of_run[r]) for r in RUNS}}
    for r in RUNS:
        cs = of_run[r]
        if not cs or len(ok(cs, 1)) < len(cs):
            continue
        res["runs"][r] = {"by_map": min(ok(cs, 0), key=lambda c: sc[c][0]),
                          "by_rsz": min(cs, key=lambda c: sc[c][1]),
                          "by_rsz+": min(cs + ok(ns, 1), key=lambda c: sc[c][1])}
    if len(ok(ns, 1)) == len(ns):
        res["ns_map"] = dp["dp"] if sc[dp["dp"]][0] < sc[dp["dp_repair"]][0] else dp["dp_repair"]
        res["ns_rsz"] = min(ns, key=lambda c: sc[c][1])
    return res


def main():
    mode = sys.argv[1]
    if mode == "jobs":
        lines = []
        for b in BENCH:
            if not os.path.exists(f"{W}/cand/{b}/index.json"):
                continue
            p = picks(b); routed = routed_jobs(b)
            chosen = {c for r in p["runs"].values() for c in r.values()} | {p.get("ns_map"), p.get("ns_rsz")}
            for c in sorted(x for x in chosen if x):
                if p["idx"]["cands"][c]["md5"] not in routed:
                    lines += [f"cand {b}/{c} {s}" for s in (0, 2, 3)]
        open(f"{W}/cand/prjobs.lst", "w").write("\n".join(lines) + "\n")
        print(len(lines), "P&R jobs")
        return
    md = ["# Picking the netlist with a better estimator", "",
          "Route delay = mean over 3 placement seeds (ps). Per bench: mean over the 6 search runs "
          "(random s1–3, MCTS s1–3, no-wire reward). by_map = PigMap3's pick (smallest mapper STA); by_rsz = "
          "smallest Poracle+repair estimate among the same run's netlists; by_rsz+ = also allowed to pick the "
          "no-search netlists. No search: mapper's choice (smaller mapper STA of DP / DP+repair) vs coord_rsz's choice.", "",
          "| bench | cands/run | by_map | by_rsz | by_rsz+ | no search (mapper pick) | no search (rsz pick) | same pick (map=rsz) |",
          "|---|---|---|---|---|---|---|---|"]
    pairs = {k: [] for k in ["by_rsz vs by_map", "by_rsz+ vs by_map", "by_rsz+ vs no search (mapper pick)",
                             "by_map vs no search (mapper pick)", "no search: rsz pick vs mapper pick"]}
    partial = []
    for b in BENCH:
        if not os.path.exists(f"{W}/cand/{b}/index.json"):
            continue
        p = picks(b); routed = routed_jobs(b); P = p["P"]
        rd = {}
        def R(c):
            # mean over the finished placement seeds; needs at least 2 of the 3
            if c is None:
                return None
            if c not in rd:
                v = [x for x in route(b, c, p["idx"], routed, P) if x is not None]
                rd[c] = st.mean(v) if len(v) >= 2 else None
                if 2 <= len(v) < 3:
                    partial.append(f"{b}/{c}")
            return rd[c]
        if not p["runs"]:
            md.append(f"| {b} | (not scored) |||||||"); continue
        vals = {k: [R(r[k]) for r in p["runs"].values()] for k in ("by_map", "by_rsz", "by_rsz+")}
        m = {k: (st.mean(v) if None not in v else None) for k, v in vals.items()}
        nsm, nsr = R(p.get("ns_map")), R(p.get("ns_rsz"))
        same = sum(r["by_map"] == r["by_rsz"] for r in p["runs"].values())
        f = lambda x: "(routing)" if x is None else f"{x:.1f}"
        md.append(f"| {b} | {st.mean(p['n_cand'].values()):.0f} | {f(m['by_map'])} | {f(m['by_rsz'])} | "
                  f"{f(m['by_rsz+'])} | {f(nsm)} | {f(nsr)} | {same}/{len(p['runs'])} |")
        for k, a, c in (("by_rsz vs by_map", m["by_rsz"], m["by_map"]), ("by_rsz+ vs by_map", m["by_rsz+"], m["by_map"]),
                        ("by_rsz+ vs no search (mapper pick)", m["by_rsz+"], nsm),
                        ("by_map vs no search (mapper pick)", m["by_map"], nsm),
                        ("no search: rsz pick vs mapper pick", nsr, nsm)):
            if a is not None and c is not None:
                pairs[k].append((a, c, b))
    md += ["", "| comparison | geomean | better / tie / worse | benches |", "|---|---|---|---|"]
    for k, v in pairs.items():
        if v:
            g = (math.exp(st.mean(math.log(a / c) for a, c, _ in v)) - 1) * 100
            w = sum(a < c * 0.995 for a, c, _ in v); l = sum(a > c * 1.005 for a, c, _ in v)
            md.append(f"| {k} | {g:+.1f}% | {w} / {len(v) - w - l} / {l} | {len(v)} |")
    if partial:
        md += ["", "Mean of 2 placement seeds only (third still routing): " + ", ".join(sorted(set(partial)))]
    os.makedirs(f"{W}/results_pick", exist_ok=True)
    open(f"{W}/results_pick/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
