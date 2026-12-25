#!/usr/bin/env python3
"""Reward-steered MCTS with the sizing-aware reward (runs4/<b>/rsz/mcts_fixed_c1_s<k>): route its picks and compare.

Usage: rsz_post.py jobs    -> rszpick/<b>/<run>/ + rszpick/prjobs.lst (3 placement seeds) for picks not routed yet
       rsz_post.py report  -> results_rsz/summary.md
Compared, per bench (route delay = mean over 3 placement seeds, search methods = mean over 3 search seeds):
  no search (mapper's pick of DP / DP+repair), MCTS released (mcts_nw), reward-steered MCTS with the old
  no-wire reward (mctsc1_nw), the selector from cand_pick (by_rsz), and reward-steered MCTS with the new reward.
"""
import hashlib, json, math, os, re, statistics as st, sys

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
import cand_pick  # noqa: E402

BENCH = ["bar", "sin", "arbiter", "voter", "square", "multiplier", "log2", "mem_ctrl"]
S = [1, 2, 3]


def fix_consts(text):
    text = re.sub(r"_const0_(\s+\w+)\(\s*\.z\s*\(", r"TIELOx1_ASAP7_75t_R\1( .L (", text)
    return re.sub(r"_const1_(\s+\w+)\(\s*\.z\s*\(", r"TIEHIx1_ASAP7_75t_R\1( .H (", text)


def rd(base, sfx, P):
    out = []
    for s in sfx:
        f = f"{base}{s}/6_report.json"
        out.append(P - json.load(open(f))["finish__timing__setup__ws"] if os.path.exists(f) else None)
    v = [x for x in out if x is not None]
    return st.mean(v) if len(v) >= 2 else None


def known(b):
    """md5 -> (log base, seed suffixes) for every netlist already routed with 3 seeds."""
    k = {}
    for d in os.listdir(f"{W}/postroute2/{b}"):
        f = f"{W}/postroute2/{b}/{d}/netlist.v"
        if os.path.exists(f):
            k[hashlib.md5(open(f, "rb").read()).hexdigest()] = (f"{W}/postroute2/work/logs/asap7/{b}/{d}", ("", "_seed2", "_seed3"))
    if os.path.exists(f"{W}/cand/{b}/index.json"):
        for c, v in json.load(open(f"{W}/cand/{b}/index.json"))["cands"].items():
            base = f"{W}/cand/work/logs/asap7/{b}/{c}"
            if os.path.exists(f"{base}_seed0") and v["md5"] not in k:
                k[v["md5"]] = (base, ("_seed0", "_seed2", "_seed3"))
    return k


def pick_text(b, s):
    return fix_consts(open(f"{W}/runs4/{b}/rsz/mcts_fixed_c1_s{s}/best.v").read())


def main():
    meta = json.load(open(f"{W}/postroute2/meta.json"))
    if sys.argv[1] == "jobs":
        lines = []
        for b in BENCH:
            P = meta[b]["period_ps"]; k = known(b)
            for s in S:
                f = f"{W}/runs4/{b}/rsz/mcts_fixed_c1_s{s}/best.v"
                if not os.path.exists(f):
                    continue
                text = pick_text(b, s)
                if hashlib.md5(text.encode()).hexdigest() in k:
                    continue
                j = f"{b}/rsz_s{s}"; d = f"{W}/rszpick/{j}"
                os.makedirs(d, exist_ok=True)
                open(f"{d}/netlist.v", "w").write(text)
                open(f"{d}/top.sdc", "w").write(f"create_clock -name clk -period {P}\nset_input_delay 0 -clock clk "
                                                "[all_inputs]\nset_output_delay 0 -clock clk [all_outputs]\n")
                cfg = open(f"{W}/postroute2/{b}/dp_repair/config.mk").read()
                cfg = cfg.replace(f"/work/postroute2/{b}/dp_repair/", f"/work/rszpick/{j}/")
                cfg = re.sub(r"FLOW_VARIANT\s*=.*", f"FLOW_VARIANT      = rsz_s{s}", cfg)
                open(f"{d}/config.mk", "w").write(cfg)
                lines += [f"rszpick {j} {x}" for x in (0, 2, 3)]
        open(f"{W}/rszpick/prjobs.lst", "w").write("\n".join(lines) + "\n")
        print(len(lines), "P&R jobs")
        return

    md = ["# Reward-steered MCTS with the sizing-aware reward", "",
          "Route delay (ps) = mean over 3 placement seeds; search methods = mean over 3 search seeds. "
          "est = the sizing-aware estimate (coord_rsz) of the chosen netlist, mean over seeds.", "",
          "| bench | no search | MCTS released | MCTS steered, old reward | selector (by_rsz) | **MCTS steered, new reward** | est: selector | est: new reward |",
          "|---|---|---|---|---|---|---|---|"]
    pairs = {k: [] for k in ["new reward vs old reward (steered MCTS)", "new reward vs MCTS released",
                             "new reward vs selector (by_rsz)", "new reward vs no search",
                             "old reward (steered MCTS) vs no search"]}
    for b in BENCH:
        mt = meta[b]; P = mt["period_ps"]; k = known(b)
        def by_method(m):
            j = mt["job"].get(m)
            return rd(f"{W}/postroute2/work/logs/asap7/{b}/{j}", ("", "_seed2", "_seed3"), P) if j else None
        def mean(xs):
            return st.mean(xs) if xs and None not in xs else None
        ns = by_method(min(("dp", "dp_repair"), key=lambda m: mt["mapper_delay"][m]))
        rel = mean([by_method(f"mcts_nw_s{s}") for s in S])
        old = mean([by_method(f"mctsc1_nw_s{s}") for s in S])
        new, est_new = [], []
        for s in S:
            f = f"{W}/runs4/{b}/rsz/mcts_fixed_c1_s{s}/best.v"
            if not os.path.exists(f):
                new.append(None); continue
            h = hashlib.md5(pick_text(b, s).encode()).hexdigest()
            base, sfx = k.get(h, (f"{W}/rszpick/work/logs/asap7/{b}/rsz_s{s}", ("_seed0", "_seed2", "_seed3")))
            new.append(rd(base, sfx, P))
            for l in open(f"{W}/runs4/{b}/rsz/mcts_fixed_c1_s{s}/run.log"):
                if l.startswith("BEST delay="):
                    est_new.append(float(l.split("=")[1].split()[0]))
        new = mean(new)
        sel, est_sel = None, None
        if os.path.exists(f"{W}/cand/{b}/index.json"):
            p = cand_pick.picks(b); routed = cand_pick.routed_jobs(b)
            vals = []
            for r in p["runs"].values():
                v = [x for x in cand_pick.route(b, r["by_rsz"], p["idx"], routed, P) if x is not None]
                vals.append(st.mean(v) if len(v) >= 2 else None)
            sel = mean(vals)
            est_sel = st.mean(cand_pick.score(b, r["by_rsz"], "coord_rsz", P) for r in p["runs"].values())
        f = lambda x: "–" if x is None else f"{x:.1f}"
        md.append(f"| {b} | {f(ns)} | {f(rel)} | {f(old)} | {f(sel)} | **{f(new)}** | {f(est_sel)} | "
                  f"{f(st.mean(est_new) if len(est_new) == 3 else None)} |")
        for key, a, c in (("new reward vs old reward (steered MCTS)", new, old), ("new reward vs MCTS released", new, rel),
                          ("new reward vs selector (by_rsz)", new, sel), ("new reward vs no search", new, ns),
                          ("old reward (steered MCTS) vs no search", old, ns)):
            if a is not None and c is not None:
                pairs[key].append((a, c))
    md += ["", "| comparison (route) | geomean | better / tie / worse | benches |", "|---|---|---|---|"]
    for key, v in pairs.items():
        if v:
            g = (math.exp(st.mean(math.log(a / c) for a, c in v)) - 1) * 100
            w = sum(a < c * 0.995 for a, c in v); l = sum(a > c * 1.005 for a, c in v)
            md.append(f"| {key} | {g:+.1f}% | {w} / {len(v) - w - l} / {l} | {len(v)} |")
    os.makedirs(f"{W}/results_rsz", exist_ok=True)
    open(f"{W}/results_rsz/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
