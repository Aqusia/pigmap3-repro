#!/usr/bin/env python3
"""Stage 1b: why does search help in Stage 1? Fill in the 2 x 2 (structure x pre-sizing) so search vs no search
can be compared in each cell with the same P&R (3 placement seeds).

                      not sized                                   sized (ABC buffer -p; upsize; dnsize)
  original AIG        postroute2 (already routed)                 NEW here: orig_{rand,mcts}_s<k>_size
                                                                  (no search = stage0 dpr_size; arbiter's
                                                                   no-search pick is DP, so orig_ns_size is NEW)
  ABC structure       NEW here: dm_{rand,mcts}_s<k>               stage1 (already routed)
                      (no search = stage1 dm_ns)

Usage: s2_gen.py jobs    -> stage2/<b>/<job>/ + stage2/prjobs.lst
       s2_gen.py report  -> results_s2/summary.md
"""
import json, math, os, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH  # noqa: E402
from s0_report import rd  # noqa: E402
from s1_gen import make, best_delay, gm, wtl  # noqa: E402

META = json.load(open(f"{W}/postroute2/meta.json"))
TAGS = (("random", "rand"), ("mcts_orig", "mcts"))


def ns_mode(b):
    return min(("dp", "dp_repair"), key=lambda m: META[b]["mapper_delay"][m])


def sources(b):
    out = {}
    r2, r5 = f"{W}/runs2/{b}/nw", f"{W}/runs5/{b}_dm/nw"
    for v, tag in TAGS:
        for s in (1, 2, 3):
            out[f"orig_{tag}_s{s}_size"] = (f"{r2}/{v}_s{s}/best.v", True)
            out[f"dm_{tag}_s{s}"] = (f"{r5}/{v}_s{s}/best.v", False)
    if ns_mode(b) != "dp_repair":   # stage0 dpr_size covers the others
        out["orig_ns_size"] = (f"{r2}/{ns_mode(b)}_s0/temp.v", True)
    return out


def jobs():
    todo = [(b, j, src, size, "stage2") for b in BENCH for j, (src, size) in sources(b).items()]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 16))) as ex:
        for r in ex.map(lambda t: make(*t), todo):
            print(r, flush=True)
    order = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]
    # sized-original jobs first: they answer the main question
    keyf = lambda j: (not j.startswith("orig"), j)
    lines = [f"stage2 {b}/{j} {s}" for b in order for j in sorted(sources(b), key=keyf)
             if os.path.exists(f"{W}/stage2/{b}/{j}/netlist.v") for s in (0, 2, 3)]
    lines.sort(key=lambda l: not l.split()[1].split("/")[1].startswith("orig"))
    open(f"{W}/stage2/prjobs.lst", "w").write("\n".join(lines) + "\n")
    print(len(lines), "P&R jobs")


def cell_values(b):
    """-> {cell: (no search, [random means], [mcts means])} route delay, 3-seed mean each"""
    P = META[b]["period_ps"]; J = META[b]["job"]
    pr2 = lambda k: rd(f"{W}/postroute2/work/logs/asap7/{b}/{J[k]}", ("", "_seed2", "_seed3"), P)
    lg = lambda st_, k: rd(f"{W}/{st_}/work/logs/asap7/{b}/{k}", ("_seed0", "_seed2", "_seed3"), P)
    ns_os = lg("stage0", "dpr_size") if ns_mode(b) == "dp_repair" else lg("stage2", "orig_ns_size")
    return {
        "original, not sized": (pr2(ns_mode(b)), [pr2(f"random_nw_s{s}") for s in (1, 2, 3)],
                                [pr2(f"mcts_nw_s{s}") for s in (1, 2, 3)]),
        "original, sized": (ns_os, [lg("stage2", f"orig_rand_s{s}_size") for s in (1, 2, 3)],
                            [lg("stage2", f"orig_mcts_s{s}_size") for s in (1, 2, 3)]),
        "ABC structure, not sized": (lg("stage1", "dm_ns"), [lg("stage2", f"dm_rand_s{s}") for s in (1, 2, 3)],
                                     [lg("stage2", f"dm_mcts_s{s}") for s in (1, 2, 3)]),
        "ABC structure, sized": (lg("stage1", "dm_ns_size"), [lg("stage1", f"dm_rand_s{s}_size") for s in (1, 2, 3)],
                                 [lg("stage1", f"dm_mcts_s{s}_size") for s in (1, 2, 3)]),
    }


def report():
    mean = lambda xs: st.mean(xs) if xs and None not in xs else None
    data = {b: cell_values(b) for b in BENCH}
    cells = list(data[BENCH[0]])
    md = ["# Stage 1b: is search's gain from the new structure or from pre-sizing?", "",
          "Route delay (ps) = period − WNS, mean over 3 placement seeds. random / MCTS = mean over 3 search seeds.", ""]
    hdr = ["bench"] + [f"{c}: {k}" for c in cells for k in ("no search", "random", "MCTS")]
    md += ["| " + " | ".join(hdr) + " |", "|---" * len(hdr) + "|"]
    for b in BENCH:
        vals = []
        for c in cells:
            ns, r, m = data[b][c]
            vals += [ns, mean(r), mean(m)]
        md.append(f"| {b} | " + " | ".join("–" if x is None else f"{x:.1f}" for x in vals) + " |")
    md += ["", "Search vs no search in each cell (negative = search is faster).", "",
           "| cell | random vs no search | MCTS vs no search | MCTS vs random | random, w/o mem_ctrl | MCTS, w/o mem_ctrl |",
           "|---|---|---|---|---|---|"]
    for c in cells:
        def pairs(i, j, skip=()):
            out = []
            for b in BENCH:
                if b in skip:
                    continue
                ns, r, m = data[b][c]; v = [ns, mean(r), mean(m)]
                if v[i] is not None and v[j] is not None:
                    out.append((v[i], v[j]))
            return out
        f = lambda p: f"{gm(p):+.1f}% ({wtl(p)}, n={len(p)})" if p else "–"
        md.append(f"| {c} | {f(pairs(1, 0))} | {f(pairs(2, 0))} | {f(pairs(2, 1))} | "
                  f"{f(pairs(1, 0, ('mem_ctrl',)))} | {f(pairs(2, 0, ('mem_ctrl',)))} |")
    os.makedirs(f"{W}/results_s2", exist_ok=True)
    open(f"{W}/results_s2/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    jobs() if sys.argv[1] == "jobs" else report()
