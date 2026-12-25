#!/usr/bin/env python3
"""Held-out check of "restructure first" (estimated delay only: ABC STA after sizing, no wires, no routing).
The fixed 8 steps were chosen on 8 circuits (SEEN). Here all 20 EPFL circuits run, split into seen / held-out, with fairer
baselines than the raw AIG, and with choice merging (old + new structure stored together, mapper picks per node).
Every mapped netlist is checked with cec against the original AIG.
Usage: s11_heldout.py [jobs]   -> runs11/<bench>/<variant>.{v,json}, runs11/table.json, results_s11/summary.md
"""
import json, math, os, re, statistics as st, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABC, LIB, GEN = f"{W}/phyLS/build/lib/abc/abc", f"{W}/lib/asap7_ff.lib", f"{W}/lib/asap7_ff.genlib"
SIZE = "topo; buffer -p; topo; upsize; dnsize"
SEEN = ["bar", "sin", "arbiter", "voter", "square", "multiplier", "log2", "mem_ctrl"]
HELD = ["adder", "max", "sqrt", "div", "cavlc", "ctrl", "dec", "i2c", "int2float", "priority", "router", "hyp"]
R1 = "if -g -K 6; strash; if -x -K 6; strash; refactor; refactor -z; balance; rewrite; rewrite -z; balance"
F8 = f"{R1}; {R1}; strash"
RS2 = "balance; rewrite; refactor; balance; rewrite; rewrite -z; balance; refactor -z; rewrite -z; balance"
V = {  # script from strashed original AIG to mapped netlist
    "orig": "dch; map",
    "resyn2": f"{RS2}; dch; map",
    "yosys": "ifraig; scorr; dc2; strash; &get -n; &dch -f; &nf; &put",        # Yosys abc default for liberty (no retiming)
    "syn4": "&get -n; &syn4; &put; dch; map",
    "ifg": "if -g -K 6; strash; dch; map",
    "fix8": f"{F8}; dch; map",
    "merge": f"fraig_store; {F8}; fraig_store; fraig_restore; map",             # choices: original + 8 steps
    "merge3": f"fraig_store; {RS2}; fraig_store; {F8}; fraig_store; fraig_restore; map",
}


def run(script, t):
    try: o = subprocess.run([ABC, "-c", script], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t).stdout.decode("utf8", "replace")
    except subprocess.TimeoutExpired: return "TIMEOUT"
    return re.sub(r"\x1b\[[0-9;]*m", "", o)


def one(t):
    b, n = t; d = f"{W}/runs11/{b}"; os.makedirs(d, exist_ok=True); f = f"{d}/{n}"
    if os.path.exists(f + ".json"): return b, n, json.load(open(f + ".json"))
    aig = f"{W}/phyLS/benchmarks/{b}.aig"; t0 = time.time()
    o = run(f"read_genlib {GEN}; read_aiger {aig}; strash; {V[n]}; topo; write_verilog {f}.v", 3600); tm = time.time() - t0
    r = {"delay": None, "area": None, "time": round(tm, 1), "cec": None}
    if os.path.exists(f + ".v"):
        s = run(f"read_lib -w {LIB}; read -m {f}.v; {SIZE}; write_verilog {f}_sized.v; topo; stime", 3600)
        x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", s)
        if x: r["area"], r["delay"] = map(float, x[-1])
    json.dump(r, open(f + ".json", "w")); return b, n, r


def cec(t, limit=50):
    """f.cec = ok / bad / unknown (time limit); reads the sized netlist too, so sizing is covered"""
    b, n = t; f = f"{W}/runs11/{b}/{n}"
    if not os.path.exists(f + "_sized.v") or (os.path.exists(f + ".cec") and open(f + ".cec").read() != "unknown"): return
    o = run(f"read_lib -w {LIB}; read -m {f}_sized.v; cec -n {W}/phyLS/benchmarks/{b}.aig", limit)
    v = "ok" if "Networks are equivalent" in o else "bad" if "NOT EQUIVALENT" in o.upper() else "unknown"
    open(f + ".cec", "w").write(v); return f"{b}/{n} {v}"


def report(T):
    g = lambda q: (math.exp(st.mean(math.log(a / b) for a, b in q)) - 1) * 100
    md = ["# Held-out check: restructure before mapping", "", "Estimated delay (ps, ABC STA after sizing, no wires) / cell area. Not routed.", ""]
    for title, B in (("Seen (the 8 steps were chosen on these)", SEEN), ("Held-out", HELD)):
        md += [f"## {title}", "", "| bench | " + " | ".join(V) + " |", "|---" * (len(V) + 1) + "|"]
        for b in B:
            md.append(f"| {b} | " + " | ".join(f"{T[b][n]['delay']:.0f} / {T[b][n]['area']:.0f}" if T[b][n]["delay"] and T[b][n]["cec"] != "bad" else "–" for n in V) + " |")
        md += ["", "| comparison | delay | better/tie/worse | area | circuits |", "|---|---|---|---|---|"]
        for x, y in [(n, "orig") for n in V if n != "orig"] + [("fix8", "resyn2"), ("fix8", "yosys"), ("fix8", "syn4"), ("merge", "fix8"), ("merge3", "fix8")]:
            Q = [(T[b][x], T[b][y]) for b in B if "bad" not in (T[b][x]["cec"], T[b][y]["cec"]) and T[b][x]["delay"] and T[b][y]["delay"]]
            if not Q: continue
            e = [(p["delay"] / q["delay"] - 1) * 100 for p, q in Q]; w = sum(v < -.5 for v in e); l = sum(v > .5 for v in e)
            md.append(f"| {x} vs {y} | {g([(p['delay'], q['delay']) for p, q in Q]):+.1f}% | {w}/{len(e) - w - l}/{l} | {g([(p['area'], q['area']) for p, q in Q]):+.1f}% | {len(Q)} |")
        md.append("")
    os.makedirs(f"{W}/results_s11", exist_ok=True); open(f"{W}/results_s11/summary.md", "w").write("\n".join(md)); print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1:2] == ["cec"]:   # s11_heldout.py cec <jobs> <limit s> <bench...>
        with ThreadPoolExecutor(int(sys.argv[2])) as ex:
            for r in ex.map(lambda t: cec(t, int(sys.argv[3])), [(b, n) for b in sys.argv[4:] for n in V]):
                if r: print(r, flush=True)
        sys.exit()
    skip = set(os.environ.get("SKIP", "").split()); J = [(b, n) for b in HELD + SEEN if b not in skip for n in V]
    T = {b: {n: {"delay": None, "area": None, "cec": None} for n in V} for b in SEEN + HELD}
    with ThreadPoolExecutor(int(sys.argv[1]) if len(sys.argv) > 1 else 7) as ex:
        for b, n, r in ex.map(one, J): r["cec"] = (open(f"{W}/runs11/{b}/{n}.cec").read() if os.path.exists(f"{W}/runs11/{b}/{n}.cec") else None); T[b][n] = r; print(b, n, r, file=sys.stderr, flush=True)
    json.dump(T, open(f"{W}/runs11/table.json", "w"), indent=1); report(T)
