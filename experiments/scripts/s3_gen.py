#!/usr/bin/env python3
"""Stage 2: how much could ANY pile-choice search gain? (ceiling of the move space)

Setting = the best one so far: PigMap on ABC's structure (bench/<b>_dm.aig) + ABC pre-sizing.
Pool  = every state PigMap's random search evaluated (R<actions>.v snapshots, runs6/<b>_dm/nw/random_s1..6,
        run with KEEP_R=1), deduplicated by content. Each is a full netlist (committed piles + DP for the rest).
Sample N states per bench uniformly at random (NOT filtered by the mapper's STA), size them, route seed 0.
Then the K best by seed 0 are routed again with seeds 2, 3: "ceiling" = mean of seeds 2, 3 of the seed-0 pick,
so the noise that made it look best on seed 0 does not count (an honest, slightly low estimate).

Usage: s3_gen.py jobs   -> stage3/<b>/c<i>/ + stage3/prjobs_a.lst (seed 0) ; stage3/pool.json
       s3_gen.py topk   -> stage3/prjobs_b.lst (seeds 2, 3 of the K best per bench by seed 0)
       s3_gen.py report -> results_s3/summary.md
"""
import glob, hashlib, json, math, os, random, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH, LIB, abc  # noqa: E402
from s0_report import rd  # noqa: E402
from s1_gen import make, gm, wtl  # noqa: E402

N = int(os.environ.get("N", 30)); K = int(os.environ.get("K", 5))
META = json.load(open(f"{W}/postroute2/meta.json"))
LOGS = lambda st_, b: f"{W}/{st_}/work/logs/asap7/{b}"


def pool(b):
    """distinct snapshot netlists -> mapper delay"""
    seen = {}
    for d in sorted(glob.glob(f"{W}/runs6/{b}_dm/nw/random_s*")):
        delay, last = {}, None
        for l in open(f"{d}/run.log", errors="replace"):
            if l.startswith("recording R"):
                last = l.split()[1]
            elif l.startswith("EVAL") and last:
                delay[last] = float(re.search(r"delay=([-\d.e+]+)", l).group(1)); last = None
        for f in glob.glob(f"{d}/R*.v"):
            pos = os.path.basename(f)[:-2]
            h = hashlib.md5(open(f, "rb").read()).hexdigest()
            if h not in seen and pos in delay:
                seen[h] = {"file": f, "pos": pos, "mapper": delay[pos]}
    return sorted(seen.values(), key=lambda x: x["file"])


def jobs():
    pick, todo = {}, []
    for b in BENCH:
        p = pool(b)
        s = random.Random(0).sample(p, min(N, len(p)))
        pick[b] = {"pool": len(p), "cands": {f"c{i:02d}": c for i, c in enumerate(s)}}
        todo += [(b, j, c["file"], True, "stage3") for j, c in pick[b]["cands"].items()]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 24))) as ex:
        for r in ex.map(lambda t: make(*t), todo):
            print(r, flush=True)
    # STA after sizing (ABC stime on the sized netlist): would "size, then score" rank candidates well?
    def sized_sta(t):
        b, j = t[0], t[1]; d = f"{W}/stage3/{b}/{j}"
        if os.path.exists(f"{d}/raw.v") and not os.path.exists(f"{d}/stime.log"):
            abc(f"read_lib -w {LIB}; read -m {d}/raw.v; topo; stime", f"{d}/stime.log")
        m = re.findall(r"Delay\s*=\s*([\d.]+)", open(f"{d}/stime.log").read()) if os.path.exists(f"{d}/stime.log") else []
        pick[b]["cands"][j]["sized_sta"] = float(m[-1]) if m else None
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 24))) as ex:
        list(ex.map(sized_sta, todo))
    json.dump(pick, open(f"{W}/stage3/pool.json", "w"), indent=1)
    order = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]
    lines = [f"stage3 {b}/{j} 0" for b in order for j in pick[b]["cands"]
             if os.path.exists(f"{W}/stage3/{b}/{j}/netlist.v")]
    open(f"{W}/stage3/prjobs_a.lst", "w").write("\n".join(lines) + "\n")
    print({b: (pick[b]["pool"], len(pick[b]["cands"])) for b in BENCH}, len(lines), "P&R jobs (seed 0)")


def seed0(b, j):
    return rd(f"{LOGS('stage3', b)}/{j}", ("_seed0", "_seed0"), META[b]["period_ps"])


def topk():
    pick = json.load(open(f"{W}/stage3/pool.json"))
    lines = []
    for b in ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]:
        v = sorted((x, j) for x, j in ((seed0(b, j), j) for j in pick[b]["cands"]) if x is not None)
        lines += [f"stage3 {b}/{j} {s}" for _, j in v[:K] for s in (2, 3)]
    open(f"{W}/stage3/prjobs_b.lst", "w").write("\n".join(lines) + "\n")
    print(len(lines), "P&R jobs (seeds 2, 3 of the top", K, ")")


def spearman(x, y):
    rk = lambda v: {i: r for r, i in enumerate(sorted(range(len(v)), key=lambda i: v[i]))}
    rx, ry = rk(x), rk(y); n = len(x)
    return 1 - 6 * sum((rx[i] - ry[i]) ** 2 for i in range(n)) / (n * (n * n - 1)) if n > 2 else None


def report():
    pick = json.load(open(f"{W}/stage3/pool.json"))
    cols = ["no search", "MCTS (mean of 3)", "random state (mean of N)", "best of N: seed 0",
            "best of N: seeds 2,3 (ceiling)", "ABC dch+map + size"]
    md = ["# Stage 2: ceiling of the pile-choice move space (PigMap on ABC structure + pre-sizing)", "",
          f"N = {N} states sampled per bench from all states random search visited (runs6, 6 seeds), each sized and "
          f"routed with seed 0. The best by seed 0 is re-routed with seeds 2, 3; that mean is the ceiling (selection "
          f"noise removed). no search / MCTS / ABC = 3-seed means from Stage 1 / Stage 0. Route delay in ps.", "",
          "| bench | pool | sampled | " + " | ".join(cols) + " | ρ mapper STA→route | ρ sized STA→route |",
          "|---" * (len(cols) + 5) + "|"]
    rows, rhos = {}, {"m": [], "s": []}
    for b in BENCH:
        P = META[b]["period_ps"]
        s1 = lambda k: rd(f"{LOGS('stage1', b)}/{k}", ("_seed0", "_seed2", "_seed3"), P)
        c = pick[b]["cands"]
        r0 = {j: seed0(b, j) for j in c}
        ok = [j for j in c if r0[j] is not None]
        best = min(ok, key=lambda j: r0[j]) if ok else None
        ceil = rd(f"{LOGS('stage3', b)}/{best}", ("_seed2", "_seed3"), P) if best else None
        mc = [s1(f"dm_mcts_s{s}_size") for s in (1, 2, 3)]
        r = [s1("dm_ns_size"), st.mean(mc) if None not in mc else None, st.mean(r0[j] for j in ok) if ok else None,
             r0[best] if best else None, ceil,
             rd(f"{LOGS('stage0', b)}/abc_dch_map_size", ("_seed0", "_seed2", "_seed3"), P)]
        rows[b] = dict(zip(cols, r))
        rm = spearman([c[j]["mapper"] for j in ok], [r0[j] for j in ok])
        okS = [j for j in ok if c[j].get("sized_sta")]
        rs = spearman([c[j]["sized_sta"] for j in okS], [r0[j] for j in okS])
        rhos["m"].append(rm); rhos["s"].append(rs)
        f = lambda x: "–" if x is None else f"{x:.1f}"
        g = lambda x: "–" if x is None else f"{x:.2f}"
        md.append(f"| {b} | {pick[b]['pool']} | {len(ok)} | " + " | ".join(f(x) for x in r) + f" | {g(rm)} | {g(rs)} |")
    comps = [("best of N: seeds 2,3 (ceiling)", "no search", "ceiling vs no search"),
             ("MCTS (mean of 3)", "no search", "MCTS vs no search (for reference)"),
             ("best of N: seeds 2,3 (ceiling)", "MCTS (mean of 3)", "ceiling vs MCTS = room left for a better search"),
             ("random state (mean of N)", "no search", "a typical random state vs no search"),
             ("best of N: seeds 2,3 (ceiling)", "ABC dch+map + size", "ceiling vs ABC dch+map + size"),
             ("best of N: seed 0", "best of N: seeds 2,3 (ceiling)", "how much seed-0 selection flatters the pick")]
    md += ["", "| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |", "|---|---|---|---|---|"]
    for a, c_, name in comps:
        p = [(rows[b][a], rows[b][c_], b) for b in BENCH if rows[b][a] is not None and rows[b][c_] is not None]
        q = [(x, y) for x, y, b in p if b != "mem_ctrl"]
        p2 = [(x, y) for x, y, _ in p]
        if p2:
            md.append(f"| {name} | {gm(p2):+.1f}% | {wtl(p2)} | {len(p2)} | {gm(q):+.1f}% |")
    mean = lambda v: st.mean([x for x in v if x is not None]) if any(x is not None for x in v) else float("nan")
    md += ["", f"Mean Spearman ρ over benches (candidates ranked vs seed-0 route delay): mapper STA {mean(rhos['m']):.2f}, "
           f"STA after ABC sizing {mean(rhos['s']):.2f}."]
    os.makedirs(f"{W}/results_s3", exist_ok=True)
    open(f"{W}/results_s3/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    {"jobs": jobs, "topk": topk, "report": report}[sys.argv[1]]()
