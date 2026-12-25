#!/usr/bin/env python3
"""Room in choosing the circuit structure: PigMap (no search) + ABC sizing on several ABC-made AIG structures.

Each structure = ABC `read_genlib; read_aiger bench/<b>.aig; strash; <recipe>; strash` (cec-checked against
the original), written as bench/<b>_<tag>.aig, placed by Poracle (bench/<b>_<tag>.def), mapped by PigMap dp and
dp_repair (runs7/<b>_<tag>/nw/..., the one with the lower mapper delay is kept), sized with ABC
`buffer -p; upsize; dnsize`, routed with 3 placement seeds (stage6/<b>/<tag>).
Reused: dm (= stage1 dm_ns_size) is the structure stage 1 used.

Usage: s6_gen.py struct  -> bench/<b>_<tag>.{aig,and2.v} + bench/s6_places.lst (names still to place)
       s6_gen.py map     -> runs7 (PigMap dp, dp_repair)
       s6_gen.py jobs    -> stage6/<b>/<tag>/... + stage6/prjobs.lst
       s6_gen.py report  -> results_s6/summary.md
"""
import json, os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH, ABC, GENLIB, LIB, abc  # noqa: E402
from s0_report import rd  # noqa: E402
import s1_gen  # noqa: E402
from s1_gen import best_delay, gm, wtl  # noqa: E402

R2 = "balance; rewrite; refactor; balance; rewrite; rewrite -z; balance; refactor -z; rewrite -z; balance"
RECIPES = {
    "dmf":    "dch -f; map",
    "dma":    "dch; map -a",
    "dnf":    "&get -n; &dch; &nf; &put",
    "r2dm":   f"{R2}; dch; map",
    "dc2dm":  "dc2; dch; map",
    "dm2":    "dch; map; strash; dch; map",
    "amap":   "dch; amap",
    "syn4dm": "&get -n; &syn4; &put; dch; map",
}
NEW = list(RECIPES)
ALL = ["orig", "dm"] + NEW          # orig = the original EPFL AIG (runs2), dm = stage 1's structure (runs5)
SFX = ("_seed0", "_seed2", "_seed3")
RUNS = f"{W}/runs7"


def stats(aig):
    out = subprocess.run([ABC, "-c", f"read_aiger {aig}; print_stats"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout
    m = re.search(r"and\s*=\s*(\d+)\s+lev\s*=\s*(\d+)", re.sub(r"\x1b\[[0-9;]*m", "", out))
    return (int(m.group(1)), int(m.group(2))) if m else (None, None)


def make_struct(b, tag):
    name = f"{b}_{tag}"; aig = f"{W}/bench/{name}.aig"; log = f"{W}/bench/{name}.gen.log"
    if not os.path.exists(aig):
        abc(f"read_genlib {GENLIB}; read_aiger {W}/bench/{b}.aig; strash; {RECIPES[tag]}; strash; "
            f"write_aiger {aig}; cec -n {W}/bench/{b}.aig", log)
        if not os.path.exists(aig) or "Networks are equivalent" not in open(log).read():
            return f"{name} FAILED (see {log})"
    if not os.path.exists(f"{W}/bench/{name}.and2.v"):
        subprocess.run([sys.executable, f"{W}/scripts/aig2and2v.py", aig, f"{W}/bench/{name}.and2.v"], check=True)
    a, l = stats(aig)
    return f"{name} ok and={a} lev={l}"


def mapdir(b, tag):
    """PigMap no-search run dir (the lower mapper delay of dp / dp_repair)"""
    r = {"orig": f"{W}/runs2/{b}/nw", "dm": f"{W}/runs5/{b}_dm/nw"}.get(tag, f"{RUNS}/{b}_{tag}/nw")
    ds = [f"{r}/{m}_s0" for m in ("dp", "dp_repair")]
    return min(ds, key=lambda d: best_delay(d) or 1e30)


def job_root(tag):
    return ("stage1", "dm_ns_size") if tag == "dm" else ("stage6", tag)


def sized_sta(b, tag):
    root, j = job_root(tag)
    d = f"{W}/{root}/{b}/{j}"
    if os.path.exists(f"{d}/raw.v") and not os.path.exists(f"{d}/stime.log"):
        abc(f"read_lib -w {LIB}; read -m {d}/raw.v; topo; stime", f"{d}/stime.log")
    m = re.findall(r"Delay\s*=\s*([\d.]+)", re.sub(r"\x1b\[[0-9;]*m", "", open(f"{d}/stime.log").read())) \
        if os.path.exists(f"{d}/stime.log") else []
    return float(m[-1]) if m else None


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v)
        for k, i in enumerate(o):
            r[i] = k
        return r
    rx, ry = rank(x), rank(y); n = len(x)
    return 1 - 6 * sum((a - c) ** 2 for a, c in zip(rx, ry)) / (n * (n * n - 1))


def report():
    meta = json.load(open(f"{W}/postroute2/meta.json"))
    rows, md = {}, ["# Room in choosing the structure: PigMap no search + ABC sizing on different ABC-made AIGs", "",
                    "Route delay (ps) = period − WNS, mean over 3 placement seeds (0, 2, 3). Every structure is mapped by "
                    "PigMap without search (dp or dp_repair, lower mapper delay), then sized with ABC "
                    "`buffer -p; upsize; dnsize`. Bold = best in the row.", "",
                    "Recipes (after `strash`, then `strash` again): " +
                    "; ".join(f"**{t}** `{r}`" for t, r in RECIPES.items()) + ". **orig** = original AIG, "
                    "**dm** = `dch; map` (stage 1).", ""]
    extra = ["pick: seed 0", "pick: mapper STA", "pick: sized STA", "ABC dch+map + size"]
    md += ["| bench | " + " | ".join(ALL + extra) + " |", "|---" * (1 + len(ALL) + len(extra)) + "|"]
    rhos = {"mapper": [], "sized": []}
    for b in BENCH:
        P = meta[b]["period_ps"]
        g = lambda tag, sfx=SFX: rd(f"{W}/{job_root(tag)[0]}/work/logs/asap7/{b}/{job_root(tag)[1]}", sfx, P)
        one = lambda tag, s: (lambda f: P - json.load(open(f)).get("finish__timing__setup__ws", float("nan"))
                              if os.path.exists(f) else None)(
            f"{W}/{job_root(tag)[0]}/work/logs/asap7/{b}/{job_root(tag)[1]}{s}/6_report.json")
        r = {t: g(t) for t in ALL}
        ok = [t for t in ALL if r[t] is not None]
        mapper = {t: best_delay(mapdir(b, t)) for t in ok}
        sized = {t: sized_sta(b, t) for t in ok}
        s0 = {t: one(t, "_seed0") for t in ok}
        s0 = {t: v for t, v in s0.items() if v is not None and v == v}
        later = lambda t: rd(f"{W}/{job_root(t)[0]}/work/logs/asap7/{b}/{job_root(t)[1]}", ("_seed2", "_seed3"), P)
        pk0 = later(min(s0, key=s0.get)) if s0 else None
        pkm = r[min((t for t in ok if mapper[t]), key=lambda t: mapper[t])]
        pks = r[min((t for t in ok if sized[t]), key=lambda t: sized[t])]
        abc_ = rd(f"{W}/stage0/work/logs/asap7/{b}/abc_dch_map_size", SFX, P)
        rows[b] = dict(r, **{"best": min(r[t] for t in ok), "pick0": pk0, "pickm": pkm, "picks": pks, "abc": abc_})
        for k, src in (("mapper", mapper), ("sized", sized)):
            ts = [t for t in ok if src[t]]
            if len(ts) > 2:
                rhos[k].append(spearman([src[t] for t in ts], [r[t] for t in ts]))
        vals = [r[t] for t in ALL] + [pk0, pkm, pks, abc_]
        lo = min(v for v in vals if v is not None)
        f = lambda x: "–" if x is None else (f"**{x:.1f}**" if x == lo else f"{x:.1f}")
        md.append(f"| {b} | " + " | ".join(f(x) for x in vals) + " |")
    comps = [(t, "dm", f"{t} vs dm") for t in ["orig"] + NEW] + [
        ("best", "dm", "best structure per bench (3-seed oracle, slightly flattering) vs dm"),
        ("pick0", "dm", "pick by seed 0, scored on seeds 2,3 vs dm"),
        ("pickm", "dm", "pick by PigMap mapper STA (no routing) vs dm"),
        ("picks", "dm", "pick by sized STA (no routing) vs dm"),
        ("pick0", "abc", "pick by seed 0 vs ABC dch+map + size"),
        ("best", "abc", "best structure (oracle) vs ABC dch+map + size"),
        ("dm", "abc", "dm (stage 1) vs ABC dch+map + size")]
    md += ["", "| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |",
           "|---|---|---|---|---|"]
    for a, c, name in comps:
        bs = [b for b in BENCH if rows[b].get(a) is not None and rows[b].get(c) is not None]
        p = [(rows[b][a], rows[b][c]) for b in bs]
        q = [(rows[b][a], rows[b][c]) for b in bs if b != "mem_ctrl"]
        if p:
            md.append(f"| {name} | {gm(p):+.1f}% | {wtl(p)} | {len(p)} | " + (f"{gm(q):+.1f}% |" if q else "– |"))
    md += ["", "Spearman ρ between a pre-route score and route delay across the structures of one bench (mean over benches): "
           f"PigMap mapper STA {st.mean(rhos['mapper']):.2f}, sized STA {st.mean(rhos['sized']):.2f}."]
    os.makedirs(f"{W}/results_s6", exist_ok=True)
    open(f"{W}/results_s6/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


def main():
    step = sys.argv[1]
    if step == "report":
        return report()
    ex = ThreadPoolExecutor(int(os.environ.get("JOBS", 16)))
    if step == "struct":
        res = list(ex.map(lambda t: make_struct(*t), [(b, t) for b in BENCH for t in NEW]))
        print("\n".join(res))
        todo = [f"{b}_{t}" for b in BENCH for t in NEW
                if os.path.exists(f"{W}/bench/{b}_{t}.and2.v") and not os.path.exists(f"{W}/bench/{b}_{t}.def")]
        open(f"{W}/bench/s6_places.lst", "w").write("\n".join(todo) + "\n")
        print(len(todo), "to place")
    elif step == "map":
        os.environ["RUNS"] = "runs7"
        import run_exp2
        jobs = [(f"{b}_{t}", "nw", m, 0, {"PIGMAP_MODE": m}) for b in BENCH for t in NEW for m in ("dp", "dp_repair")
                if os.path.exists(f"{W}/bench/{b}_{t}.def")]
        for r in ex.map(run_exp2.run_one, jobs):
            print(r["bench"], r["variant"], "ok" if r["ok"] else "FAILED", r["best"], flush=True)
    elif step == "jobs":
        todo = [(b, t, f"{mapdir(b, t)}/temp.v", True, "stage6") for b in BENCH for t in ["orig"] + NEW]
        for r in ex.map(lambda x: s1_gen.make(*x), todo):
            print(r, flush=True)
        order = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]
        lines = [f"stage6 {b}/{t} {s}" for b in order for t in ["orig"] + NEW
                 if os.path.exists(f"{W}/stage6/{b}/{t}/netlist.v") for s in (0, 2, 3)]
        open(f"{W}/stage6/prjobs.lst", "w").write("\n".join(lines) + "\n")
        print(len(lines), "P&R jobs")


if __name__ == "__main__":
    main()
