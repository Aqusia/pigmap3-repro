#!/usr/bin/env python3
"""Do the structures found by the recipe search (runs9) hold up after routing, for ABC and for PigMap?
Clock (stage10/period.json) = 0.8 x (stage8 abc_pick route delay) x (best searched STA / abc_pick STA), same for everything.

  abc     -> cec of every search path step by step; stage10/<b>/{abc_orig,abc_pick,abc_<policy>_s<k>}; prjobs_a.lst
  struct  -> bench/<b>_x<policy><k>.{aig,and2.v}, bench/s10_places.lst
  pm1     -> PigMap dp, dp_repair on all 9 searched structures (runs10), sized; keep the lowest sized STA (stage10/pm_struct.json)
  pm2     -> PigMap random / MCTS x 3 seeds on that structure, sized; prjobs_b.lst
  report  -> results_s10/summary.md
"""
import json, os, re, shutil, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH, ABC, GENLIB, LIB, SIZE, abc, normalize, fix_consts
import s7_gen, s8_gen
from s1_gen import gm, wtl
from s9_search import ACT, run, content_hash
POL = ["random", "greedy", "mcts"]; KS = (1, 2, 3); ORDER = s8_gen.ORDER; R10 = f"{W}/stage10"
res = lambda b, p, k: json.load(open(f"{W}/runs9/{b}/{p}_s{k}.json"))
EX = ThreadPoolExecutor(int(os.environ.get("JOBS", 12)))


def periods():
    f = f"{R10}/period.json"
    if not os.path.exists(f):
        os.makedirs(R10, exist_ok=True); out = {}
        for b in BENCH:
            r, j = s7_gen.where(b, s8_gen.pick(b, "abc"), "abc"); best = min(res(b, p, k)["best"] for p in POL for k in KS)
            out[b] = round(0.8 * s8_gen.val(b, "abc_pick") * min(1, best / s7_gen.sta(r, b, j)), 1)
        json.dump(out, open(f, "w"), indent=1)
    return json.load(open(f))


def chain(t):
    """redo the path from bench/<b>.aig, cec every step, and check that it ends in the stored AIG"""
    b, p, k = t; r = res(b, p, k); d = tempfile.mkdtemp(dir=f"{W}/runs9/{b}"); cur = f"{W}/bench/{b}.aig"; bad = []
    for i, script in enumerate(["strash"] + [f"strash; {ACT[a]}; strash" for a in r["path"]]):
        n = f"{d}/{i}.aig"; run(f"read_genlib {GENLIB}; read_aiger {cur}; {script}; write_aiger {n}")
        if "Networks are equivalent" not in run(f"cec -n {cur} {n}", 7200): bad.append(i)
        cur = n
    same = content_hash(cur) == content_hash(f"{W}/runs9/{b}/pool/{r['aig']}.aig"); shutil.rmtree(d)
    return f"{b} {p} {k} " + ("cec ok" if same and not bad else f"cec FAILED steps={bad} same_end={same}")


def make(b, name, mapped, ref):
    d = f"{R10}/{b}/{name}"
    if os.path.exists(f"{d}/netlist.v"): return f"{b}/{name} ok (exists)"
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d); raw = f"{d}/raw.v"; log = f"{d}/gen.log"
    if not os.path.exists(mapped): return f"{b}/{name} FAILED: no {mapped}"
    shutil.copy(mapped, f"{d}/pm.v")
    abc(f"read_lib -w {LIB}; read -m {d}/pm.v; {SIZE}; write_verilog {raw}; topo; stime; cec -n {ref}", log)
    if "Networks are equivalent" not in open(log).read() or not os.path.exists(raw): return f"{b}/{name} FAILED {log}"
    normalize(raw, f"{d}/norm.v"); constrain(b, name, fix_consts(open(f"{d}/norm.v").read()))
    return f"{b}/{name} ok sta={sta(b, name)}"


def constrain(b, name, netlist):
    d = f"{R10}/{b}/{name}"; o = f"{W}/postroute2/{b}/dp_repair"; os.makedirs(d, exist_ok=True)
    open(f"{d}/top.sdc", "w").write(re.sub(r"-period\s+[\d.]+", f"-period {periods()[b]}", open(f"{o}/top.sdc").read()))
    c = open(f"{o}/config.mk").read().replace(f"/work/postroute2/{b}/dp_repair/", f"/work/stage10/{b}/{name}/")
    open(f"{d}/config.mk", "w").write(re.sub(r"FLOW_VARIANT\s*=.*", f"FLOW_VARIANT      = {name}", c))
    open(f"{d}/netlist.v", "w").write(netlist)


def sta(b, name):
    f = f"{R10}/{b}/{name}/gen.log"
    m = re.findall(r"Delay\s*=\s*([\d.]+)", re.sub(r"\x1b\[[0-9;]*m", "", open(f).read())) if os.path.exists(f) else []
    return float(m[-1]) if m else None


def abc_job(t):
    b, p, k = t; h = f"{W}/runs9/{b}/pool/{res(b, p, k)['aig']}.aig"; m = f"{R10}/maps/{b}_{p}{k}.v"
    os.makedirs(f"{R10}/maps", exist_ok=True)
    if not os.path.exists(m): run(f"read_genlib {GENLIB}; read_aiger {h}; strash; dch; map; topo; write_verilog {m}")
    return make(b, f"abc_{p}_s{k}", m, h)


FIX = {"abc_ifg": "ifg", "abc_fixed8": "ifg ifx rfz rwz ifg ifx rfz rwz"}   # fixed recipes, no search


def fix_job(t):
    from s9_search import Pool
    b, n = t; P = Pool(b); h = P.root; bad = 0
    for a in FIX[n].split():
        o, h = h, P.step(h, a)
        bad += "Networks are equivalent" not in run(f"cec -n {P.d}/{o}.aig {P.d}/{h}.aig", 7200)
    bad += "Networks are equivalent" not in run(f"cec -n {W}/bench/{b}.aig {P.d}/{P.root}.aig", 7200)
    if bad: return f"{b}/{n} FAILED cec"
    m = f"{R10}/maps/{b}_{n}.v"; run(f"read_genlib {GENLIB}; read_aiger {P.d}/{h}.aig; strash; dch; map; topo; write_verilog {m}")
    return make(b, n, m, f"{P.d}/{h}.aig")


def lst(fn, names, seeds=(0, 2, 3)):
    L = [f"stage10 {b}/{n} {s}" for s in seeds for b in ORDER for n in names if os.path.exists(f"{R10}/{b}/{n}/netlist.v")]
    open(f"{R10}/{fn}", "w").write("\n".join(L) + "\n"); print(len(L), "P&R jobs", fn)


def val(b, n, key="finish__timing__setup__ws"):
    v = []
    for s in ("_seed0", "_seed2", "_seed3"):
        f = f"{R10}/work/logs/asap7/{b}/{n}{s}/6_report.json"; x = json.load(open(f)).get(key) if os.path.exists(f) else None
        if x is not None: v.append(periods()[b] - x if key.endswith("ws") else x)
    return st.mean(v) if len(v) >= 2 else None


def report():
    AR = "finish__design__instance__area__stdcell"
    grp = {"ABC orig": ["abc_orig"], "ABC pick of 10": ["abc_pick"], "ABC if -g": ["abc_ifg"], "ABC fixed 8 steps": ["abc_fixed8"]}
    grp.update({f"ABC {p}": [f"abc_{p}_s{k}" for k in KS] for p in POL})
    grp.update({"PigMap no search": ["pm_ns"], "PigMap random": [f"pm_random_s{k}" for k in KS], "PigMap MCTS": [f"pm_mcts_s{k}" for k in KS]})
    D, A = {}, {}
    for b in BENCH:
        for g, ns in grp.items():
            v = [val(b, n) for n in ns]; a = [val(b, n, AR) for n in ns]
            D[b, g] = st.mean(v) if None not in v else None; A[b, g] = st.mean(a) if None not in a else None
        for g, c in (("ABC best STA of 9", [n for p in POL for n in grp[f"ABC {p}"]]),
                     ("PigMap best STA of 7", ["pm_ns"] + grp["PigMap random"] + grp["PigMap MCTS"])):
            c = [n for n in c if sta(b, n)]; n = min(c, key=lambda n: sta(b, n)) if c else None
            D[b, g] = val(b, n) if n else None; A[b, g] = val(b, n, AR) if n else None
    G = list(grp) + ["ABC best STA of 9", "PigMap best STA of 7"]; f = lambda x: "–" if x is None else f"{x:.0f}"
    md = ["# Searched structures after routing", "", "Route delay (ps) / std-cell area, mean over P&R seeds 0, 2, 3 (and over 3 search seeds).", "",
          "| bench | clock | " + " | ".join(G) + " |", "|---" * (2 + len(G)) + "|"]
    md += [f"| {b} | {periods()[b]:.0f} | " + " | ".join(f"{f(D[b, g])} / {f(A[b, g])}" for g in G) + " |" for b in BENCH]
    md += ["", "| comparison | delay | better/tie/worse | benches | without mem_ctrl | area |", "|---|---|---|---|---|---|"]
    for x, y in [("ABC pick of 10", "ABC orig"), ("ABC if -g", "ABC orig"), ("ABC fixed 8 steps", "ABC orig"), ("ABC greedy", "ABC orig"),
            ("ABC random", "ABC fixed 8 steps"), ("ABC greedy", "ABC fixed 8 steps")] + [(f"ABC {p}", "ABC pick of 10") for p in POL] + [
            ("ABC best STA of 9", "ABC pick of 10"), ("ABC best STA of 9", "ABC orig"), ("ABC greedy", "ABC random"), ("ABC mcts", "ABC random"), ("ABC mcts", "ABC greedy"),
            ("PigMap random", "PigMap no search"), ("PigMap MCTS", "PigMap no search"), ("PigMap MCTS", "PigMap random"),
            ("PigMap no search", "ABC best STA of 9"), ("PigMap MCTS", "ABC best STA of 9"), ("PigMap best STA of 7", "ABC best STA of 9")]:
        bs = [b for b in BENCH if D[b, x] and D[b, y]]
        if not bs: continue
        pr = [(D[b, x], D[b, y]) for b in bs]; q = [(D[b, x], D[b, y]) for b in bs if b != "mem_ctrl"]
        md.append(f"| {x} vs {y} | {gm(pr):+.1f}% | {wtl(pr)} | {len(bs)} | {'%+.1f%%' % gm(q) if q else '–'} | {gm([(A[b, x], A[b, y]) for b in bs]):+.0f}% |")
    os.makedirs(f"{W}/results_s10", exist_ok=True); open(f"{W}/results_s10/summary.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


def main(step):
    T = [(b, p, k) for b in ORDER for p in POL for k in KS]
    if step == "report": return report()
    periods()
    if step == "abc":
        for b in BENCH:
            for n in ("abc_orig", "abc_pick"): constrain(b, n, open(f"{W}/stage8/{b}/{n}/netlist.v").read())
        for r in EX.map(abc_job, T): print(r, flush=True)
        lst("prjobs_a.lst", ["abc_orig", "abc_pick"] + [f"abc_{p}_s{k}" for p in POL for k in KS])
    elif step == "fixed":
        for r in EX.map(fix_job, [(b, n) for b in ORDER for n in FIX]): print(r, flush=True)
        lst("prjobs_c.lst", list(FIX))
    elif step == "cec":
        for r in EX.map(chain, T): print(r, flush=True)
    elif step == "struct":
        for b, p, k in T:
            n = f"{W}/bench/{b}_x{p}{k}"; shutil.copy(f"{W}/runs9/{b}/pool/{res(b, p, k)['aig']}.aig", n + ".aig")
        list(EX.map(lambda t: subprocess.run([sys.executable, f"{W}/scripts/aig2and2v.py", f"{W}/bench/{t[0]}_x{t[1]}{t[2]}.aig", f"{W}/bench/{t[0]}_x{t[1]}{t[2]}.and2.v"], check=True), T))
        open(f"{W}/bench/s10_places.lst", "w").write("\n".join(f"{b}_x{p}{k}" for b, p, k in T) + "\n")
    elif step in ("pm1", "pm2"):
        os.environ["RUNS"] = "runs10"; import run_exp2
        def pm(t):
            x, name, mode, seed, src, job = t; b = x[:x.rindex("_x")]
            run_exp2.run_one((x, "nw", name, seed, dict({"PIGMAP_MODE": mode}, **({"PIGMAP_SEED": str(seed)} if seed else {}))))
            return make(b, job, f"{W}/runs10/{x}/nw/{name}_s{seed}/{src}", f"{W}/bench/{x}.aig")
        if step == "pm1":
            for r in EX.map(pm, [(f"{b}_x{p}{k}", m, m, 0, "temp.v", f"pm_{m}_{p}{k}") for b, p, k in T for m in ("dp", "dp_repair")]): print(r, flush=True)
            out = {}
            for b in BENCH:
                c = [(sta(b, f"pm_{m}_{p}{k}"), f"{p}{k}", f"pm_{m}_{p}{k}") for p in POL for k in KS for m in ("dp", "dp_repair") if sta(b, f"pm_{m}_{p}{k}")]
                s, x, n = min(c); out[b] = x; print(b, "PigMap structure", x, n, s)
                d = f"{R10}/{b}/pm_ns"; os.makedirs(d, exist_ok=True); shutil.copy(f"{R10}/{b}/{n}/gen.log", f"{d}/gen.log")
                constrain(b, "pm_ns", open(f"{R10}/{b}/{n}/netlist.v").read())
            json.dump(out, open(f"{R10}/pm_struct.json", "w"))
        else:
            S = json.load(open(f"{R10}/pm_struct.json"))
            for r in EX.map(pm, [(f"{b}_x{S[b]}", v, m, k, "best.v", f"pm_{m}_s{k}") for b in ORDER for v, m in (("random", "random"), ("mcts_orig", "mcts")) for k in KS]): print(r, flush=True)
            lst("prjobs_b.lst", ["pm_ns"] + [f"pm_{m}_s{k}" for m in ("random", "mcts") for k in KS])


if __name__ == "__main__":
    main(sys.argv[1])
