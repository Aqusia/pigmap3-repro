#!/usr/bin/env python3
"""PigMap on a better structure: the AIG that ABC's `dch; map` picked (bench/<b>_dm.aig, strash of that netlist),
with its own Poracle placement. PigMap runs: runs5/<b>_dm/nw/<variant>_s<seed>/ (scripts/run_exp2.py).

Usage: s1_gen.py jobs    -> stage1/<b>/<job>/{netlist.v,top.sdc,config.mk} + stage1/prjobs.lst (3 placement seeds)
       s1_gen.py report  -> results_s1/summary.md
Jobs per bench (all checked with ABC cec against the original bench/<b>.aig):
  dm_ns          PigMap no search on the new AIG (DP or DP+repair, whichever the mapper's STA prefers)
  dm_ns_size     dm_ns, then ABC buffer -p; upsize; dnsize
  dm_rand_s<k>_size, dm_mcts_s<k>_size   picks of PigMap random / released MCTS (k = 1..3), then the same sizing
"""
import json, math, os, re, shutil, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH, LIB, GENLIB, SIZE, abc, normalize, fix_consts  # noqa: E402
from s0_report import rd, area  # noqa: E402

R = f"{W}/runs5"


def best_delay(d):
    if not os.path.exists(f"{d}/run.log"):
        return None
    for l in open(f"{d}/run.log", errors="replace"):
        if l.startswith("BEST delay="):
            return float(l.split("=")[1].split()[0])
    return None


def sources(b):
    """job -> (mapped netlist from PigMap, size it?)"""
    r = f"{R}/{b}_dm/nw"
    ns = min(("dp", "dp_repair"), key=lambda m: best_delay(f"{r}/{m}_s0") or 1e30)
    out = {"dm_ns": (f"{r}/{ns}_s0/temp.v", False), "dm_ns_size": (f"{r}/{ns}_s0/temp.v", True)}
    for v, tag in (("random", "rand"), ("mcts_orig", "mcts")):
        for s in (1, 2, 3):
            out[f"dm_{tag}_s{s}_size"] = (f"{r}/{v}_s{s}/best.v", True)
    return out


def make(b, job, src, size, root="stage1"):
    d = f"{W}/{root}/{b}/{job}"
    if os.path.exists(f"{d}/netlist.v"):
        return f"{b}/{job} exists"
    if not os.path.exists(src):
        return f"{b}/{job} MISSING {src}"
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    log = f"{d}/gen.log"; aig = f"{W}/bench/{b}.aig"; raw = f"{d}/raw.v"
    shutil.copy(src, f"{d}/pm.v")
    if size:
        abc(f"read_lib -w {LIB}; read -m {d}/pm.v; {SIZE}; write_verilog {raw}; cec -n {aig}", log)
    else:
        abc(f"read_genlib {GENLIB}; read -m {d}/pm.v; write_verilog {raw}; cec -n {aig}", log)
    if not os.path.exists(raw) or "Networks are equivalent" not in open(log).read():
        return f"{b}/{job} FAILED (see {log})"
    normalize(raw, f"{d}/norm.v")
    open(f"{d}/netlist.v", "w").write(fix_consts(open(f"{d}/norm.v").read()))
    shutil.copy(f"{W}/postroute2/{b}/dp_repair/top.sdc", f"{d}/top.sdc")
    cfg = open(f"{W}/postroute2/{b}/dp_repair/config.mk").read()
    cfg = cfg.replace(f"/work/postroute2/{b}/dp_repair/", f"/work/{root}/{b}/{job}/")
    cfg = re.sub(r"FLOW_VARIANT\s*=.*", f"FLOW_VARIANT      = {job}", cfg)
    open(f"{d}/config.mk", "w").write(cfg)
    cells = len(re.findall(r"_ASAP7_75t_R\s+\S+\s*\(", open(f"{d}/netlist.v").read()))
    return f"{b}/{job} ok cells={cells}"


def gm(pairs):
    return (math.exp(st.mean(math.log(a / c) for a, c in pairs)) - 1) * 100


def wtl(pairs):
    w = sum(a < c * 0.995 for a, c in pairs); l = sum(a > c * 1.005 for a, c in pairs)
    return f"{w} / {len(pairs) - w - l} / {l}"


def report():
    meta = json.load(open(f"{W}/postroute2/meta.json"))
    cols = ["PigMap", "PigMap + size", "ABC dch+map", "ABC dch+map + size",
            "PigMap on ABC structure", "+ size", "+ size, random", "+ size, MCTS", "+ size, best search"]
    md = ["# PigMap on ABC's structure (+ pre-sizing)", "",
          "Route delay (ps) = period − WNS, mean over 3 placement seeds. \"PigMap\" = no search on the original AIG. "
          "random / MCTS = mean over 3 search seeds; best search = best of those 6 (after routing). Bold = best in the row.", "",
          "| bench | " + " | ".join(cols) + " |", "|---" * (1 + len(cols)) + "|"]
    rows = {}
    for b in BENCH:
        mt = meta[b]; P = mt["period_ps"]
        ns_m = min(("dp", "dp_repair"), key=lambda m: mt["mapper_delay"][m])
        pm = rd(f"{W}/postroute2/work/logs/asap7/{b}/{mt['job'][ns_m]}", ("", "_seed2", "_seed3"), P)
        s0 = lambda k: rd(f"{W}/stage0/work/logs/asap7/{b}/{k}", ("_seed0", "_seed2", "_seed3"), P)
        s1 = lambda k: rd(f"{W}/stage1/work/logs/asap7/{b}/{k}", ("_seed0", "_seed2", "_seed3"), P)
        rand = [s1(f"dm_rand_s{s}_size") for s in (1, 2, 3)]
        mcts = [s1(f"dm_mcts_s{s}_size") for s in (1, 2, 3)]
        mean = lambda xs: st.mean(xs) if xs and None not in xs else None
        srch = [x for x in rand + mcts if x is not None]
        r = [pm, s0("dpr_size"), s0("abc_dch_map"), s0("abc_dch_map_size"),
             s1("dm_ns"), s1("dm_ns_size"), mean(rand), mean(mcts), min(srch) if srch else None]
        rows[b] = dict(zip(cols, r))
        lo = min(x for x in r if x is not None)
        f = lambda x: "–" if x is None else (f"**{x:.1f}**" if x == lo else f"{x:.1f}")
        md.append(f"| {b} | " + " | ".join(f(x) for x in r) + " |")
    comps = [("PigMap on ABC structure", "PigMap", "new structure alone (no sizing)"),
             ("+ size", "PigMap", "new structure + sizing vs PigMap"),
             ("+ size", "ABC dch+map + size", "PigMap on ABC structure + sizing vs ABC dch+map + sizing"),
             ("PigMap on ABC structure", "ABC dch+map", "same structure, PigMap's mapper vs ABC's (no sizing)"),
             ("+ size, random", "+ size", "search (random) vs no search, both on new structure + sizing"),
             ("+ size, MCTS", "+ size", "search (MCTS) vs no search, both on new structure + sizing"),
             ("+ size, MCTS", "+ size, random", "MCTS vs random"),
             ("+ size, best search", "ABC dch+map + size", "best search (oracle) vs ABC dch+map + sizing")]
    md += ["", "| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |", "|---|---|---|---|---|"]
    for a, c, name in comps:
        p = [(rows[b][a], rows[b][c]) for b in BENCH if rows[b][a] is not None and rows[b][c] is not None]
        q = [(x, y) for bb, (x, y) in zip([b for b in BENCH if rows[b][a] is not None and rows[b][c] is not None], p)
             if bb != "mem_ctrl"]
        if p:
            md.append(f"| {name} | {gm(p):+.1f}% | {wtl(p)} | {len(p)} | {gm(q):+.1f}% |" if q else
                      f"| {name} | {gm(p):+.1f}% | {wtl(p)} | {len(p)} | – |")
    os.makedirs(f"{W}/results_s1", exist_ok=True)
    open(f"{W}/results_s1/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


def main():
    if sys.argv[1] == "report":
        return report()
    todo = [(b, j, src, size) for b in BENCH for j, (src, size) in sources(b).items()]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 16))) as ex:
        for r in ex.map(lambda t: make(*t), todo):
            print(r, flush=True)
    order = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]
    lines = [f"stage1 {b}/{j} {s}" for b in order for j in sources(b)
             if os.path.exists(f"{W}/stage1/{b}/{j}/netlist.v") for s in (0, 2, 3)]
    open(f"{W}/stage1/prjobs.lst", "w").write("\n".join(lines) + "\n")
    print(len(lines), "P&R jobs")


if __name__ == "__main__":
    main()
