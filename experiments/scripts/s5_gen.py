#!/usr/bin/env python3
"""Stage 1 again, with the better fixed sizing abc_wide (found in stage 4) instead of the default ABC sizing.

Usage: s5_gen.py jobs    -> stage5/<b>/<job>/... + stage5/prjobs.lst (3 placement seeds)
       s5_gen.py report  -> results_s5/summary.md
Jobs per bench (each checked with ABC cec against bench/<b>.aig):
  dm_rand_s<k>_wide, dm_mcts_s<k>_wide  the same PigMap search picks as stage 1 (runs5, k = 1..3), sized with abc_wide
  abc_dch_map_wide                      ABC dch; map (stage0/<b>/abc_dch_map_size/m.v), sized with abc_wide
No search + abc_wide is stage4/<b>/abc_wide (same netlist as stage1 dm_ns).
"""
import os, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
import s1_gen  # noqa: E402
from s0_gen import BENCH  # noqa: E402
from s0_report import rd  # noqa: E402
from s1_gen import gm, wtl  # noqa: E402

WIDE = "topo; buffer -p; topo; upsize -W 10 -R 30; dnsize"
s1_gen.SIZE = WIDE          # make() reads the module-level SIZE
R = f"{W}/runs5"
SFX = ("_seed0", "_seed2", "_seed3")


def sources(b):
    r = f"{R}/{b}_dm/nw"
    out = {}
    for v, tag in (("random", "rand"), ("mcts_orig", "mcts")):
        for s in (1, 2, 3):
            out[f"dm_{tag}_s{s}_wide"] = f"{r}/{v}_s{s}/best.v"
    out["abc_dch_map_wide"] = f"{W}/stage0/{b}/abc_dch_map_size/m.v"
    return out


def report():
    import json
    meta = json.load(open(f"{W}/postroute2/meta.json"))
    cols = ["no search", "random", "MCTS", "ABC dch+map",
            "no search ", "random ", "MCTS ", "ABC dch+map "]
    md = ["# PigMap on ABC structure: default ABC sizing vs abc_wide sizing", "",
          "Route delay (ps) = period − WNS, mean over 3 placement seeds (0, 2, 3). random / MCTS = mean over 3 search seeds "
          "(the same picks in both halves). Left 4 columns: default sizing `buffer -p; upsize; dnsize`; "
          "right 4: abc_wide `upsize -W 10 -R 30`. Bold = best in the row.", "",
          "| bench | " + " | ".join(c.strip() + (" (wide)" if c.endswith(" ") else " (default)") for c in cols) + " |",
          "|---" * (1 + len(cols)) + "|"]
    rows = {}
    for b in BENCH:
        P = meta[b]["period_ps"]
        g = lambda root, k: rd(f"{W}/{root}/work/logs/asap7/{b}/{k}", SFX, P)
        mean = lambda xs: st.mean(xs) if xs and None not in xs else None
        r = [g("stage1", "dm_ns_size"),
             mean([g("stage1", f"dm_rand_s{s}_size") for s in (1, 2, 3)]),
             mean([g("stage1", f"dm_mcts_s{s}_size") for s in (1, 2, 3)]),
             g("stage0", "abc_dch_map_size"),
             g("stage4", "abc_wide"),
             mean([g("stage5", f"dm_rand_s{s}_wide") for s in (1, 2, 3)]),
             mean([g("stage5", f"dm_mcts_s{s}_wide") for s in (1, 2, 3)]),
             g("stage5", "abc_dch_map_wide")]
        rows[b] = dict(zip(cols, r))
        lo = min(x for x in r if x is not None)
        f = lambda x: "–" if x is None else (f"**{x:.1f}**" if x == lo else f"{x:.1f}")
        md.append(f"| {b} | " + " | ".join(f(x) for x in r) + " |")
    comps = [("no search ", "no search", "abc_wide vs default, no search"),
             ("random ", "random", "abc_wide vs default, random search"),
             ("MCTS ", "MCTS", "abc_wide vs default, MCTS"),
             ("ABC dch+map ", "ABC dch+map", "abc_wide vs default, ABC dch+map"),
             ("random ", "no search ", "random vs no search (abc_wide)"),
             ("MCTS ", "no search ", "MCTS vs no search (abc_wide)"),
             ("MCTS ", "random ", "MCTS vs random (abc_wide)"),
             ("MCTS ", "MCTS", "MCTS + abc_wide vs MCTS + default (= stage 1 result)"),
             ("MCTS ", "ABC dch+map", "MCTS + abc_wide vs ABC dch+map + default sizing"),
             ("MCTS ", "ABC dch+map ", "MCTS + abc_wide vs ABC dch+map + abc_wide"),
             ("random ", "ABC dch+map ", "random + abc_wide vs ABC dch+map + abc_wide")]
    md += ["", "| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |",
           "|---|---|---|---|---|"]
    for a, c, name in comps:
        bs = [b for b in BENCH if rows[b][a] is not None and rows[b][c] is not None]
        p = [(rows[b][a], rows[b][c]) for b in bs]
        q = [(rows[b][a], rows[b][c]) for b in bs if b != "mem_ctrl"]
        if p:
            md.append(f"| {name} | {gm(p):+.1f}% | {wtl(p)} | {len(p)} | " + (f"{gm(q):+.1f}% |" if q else "– |"))
    os.makedirs(f"{W}/results_s5", exist_ok=True)
    open(f"{W}/results_s5/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


def main():
    if sys.argv[1] == "report":
        return report()
    todo = [(b, j, src, True, "stage5") for b in BENCH for j, src in sources(b).items()]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 16))) as ex:
        for r in ex.map(lambda t: s1_gen.make(*t), todo):
            print(r, flush=True)
    order = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]
    lines = [f"stage5 {b}/{j} {s}" for b in order for j in sources(b)
             if os.path.exists(f"{W}/stage5/{b}/{j}/netlist.v") for s in (0, 2, 3)]
    open(f"{W}/stage5/prjobs.lst", "w").write("\n".join(lines) + "\n")
    print(len(lines), "P&R jobs")


if __name__ == "__main__":
    main()
