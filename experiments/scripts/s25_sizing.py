#!/usr/bin/env python3
"""Room left in gate sizing: same mapped netlist, other parameters of ABC's buffer / upsize / dnsize.
All methods so far use one fixed script (SIZE). Here: N random parameter sets per netlist, the same sets for every netlist.
  run <N> [circuit...]  -> cmp25/<circuit>-<structure>.json      table -> results_s25/sizing.{csv,md}
  heldout               -> results_s25/heldout.{csv,md}: the four best sets of `table` on six circuits that had no part in picking them"""
import csv, json, math, os, random, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
import s21_represent as g
D, O = f"{g.E}/cmp25", f"{g.E}/results_s25"
SRC = {"orig-dch": "`dch; map`", "f8-dch": "8 steps"}


def config(i):
    """parameter set i; 0 is the script used everywhere else"""
    if i == 0: return g.SIZE
    r = random.Random(i); o = ["topo"]
    b = r.choice(["", "buffer", "buffer -p", "buffer -p", "buffer -b -p"])
    if b: o += [b + (f" -N {r.choice([4, 6, 8, 16, 30])}" if r.random() < .7 else "") + (f" -G {r.choice([150, 200, 400, 600])}" if r.random() < .4 else ""), "topo"]
    for _ in range(r.choice([1, 1, 2, 3])):
        o += [f"upsize -W {r.choice([1, 1, 5, 10, 20])} -R {r.choice([2, 5, 10, 20, 50])} -J {r.choice([50, 200])}" + (f" -B {r.choice([5, 20])}" if r.random() < .3 else ""), f"dnsize -I {r.choice([5, 20])}"]
    return "; ".join(o)


def one(t):
    b, s, i = t; o = g.sh([g.ABC, "-c", f"read_lib -w {g.LIB}; read -m {g.C}/{b}/{s}/raw.v; {config(i)}; topo; stime"], 300)
    x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", o); return b, s, i, [float(x[-1][1]), float(x[-1][0])] if x else None


def table():
    J = {f[:-5]: json.load(open(f"{D}/{f}")) for f in sorted(os.listdir(D)) if f.endswith(".json")}; os.makedirs(O, exist_ok=True)
    gm = lambda v: f"{(math.exp(st.mean(map(math.log, v))) - 1) * 100:+.1f}%"; n = min(len(v) for v in J.values())
    fail = {i for v in J.values() for i in range(n) if v[i] is None}; C = [i for i in range(n) if i not in fail]
    rank = sorted(C, key=lambda i: st.mean(math.log(v[i][0] / v[0][0]) for v in J.values()))
    md = [f"# Sizing parameters: {len(C)} sets on the same mapped netlist (sized STA, no wires)", "", f"Best set for each netlist against the default script: delay {gm([min(v[i][0] for i in C) / v[0][0] for v in J.values()])}, area {gm([v[min(C, key=lambda i: v[i][0])][1] / v[0][1] for v in J.values()])} ({len(J)} netlists).", "", "Single sets over all netlists, five best and the default:", "", "| set | delay | area | better/tie/worse | commands |", "|---" * 5 + "|"]
    for i in rank[:5] + [0]:
        r = [v[i][0] / v[0][0] for v in J.values()]; md.append(f"| {i} | {gm(r)} | {gm([v[i][1] / v[0][1] for v in J.values()])} | {sum(x < .99 for x in r)}/{sum(.99 <= x <= 1.01 for x in r)}/{sum(x > 1.01 for x in r)} | `{config(i)}` |")
    P = sorted({k.rsplit("-", 2)[0] for k in J}); q = [(J[f"{b}-orig-dch"], J[f"{b}-f8-dch"]) for b in P if f"{b}-orig-dch" in J and f"{b}-f8-dch" in J]
    md += ["", f"8 steps against `dch; map`: {gm([y[0][0] / x[0][0] for x, y in q])} with the default script, {gm([min(y[i][0] for i in C) / min(x[i][0] for i in C) for x, y in q])} when both get their best set ({len(q)} circuits).", "", "| netlist | default (area) | best (area) | change |", "|---" * 4 + "|"]
    for k, v in J.items(): m = min((v[i] for i in C)); md.append(f"| {k} | {v[0][0]:.0f} ({v[0][1]:.0f}) | {m[0]:.0f} ({m[1]:.0f}) | {gm([m[0] / v[0][0]])} |")
    open(f"{O}/sizing.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/sizing.csv", "w") as f: w = csv.writer(f); w.writerow("netlist set delay area commands".split()); [w.writerow([k, i, *v[i], config(i)]) for k, v in J.items() for i in C]


def big(t):
    b, s, i = t; o = f"{D}/{b}_{s}_{i}"; q = g.sh([g.ABC, "-c", f"read_lib -w {g.LIB}; read -m {g.C}/{b}/{s}/raw.v; {config(i)}; write_verilog {o}.v; topo; stime"], 600)
    x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", q)[-1]
    c = g.sh([g.ABC, "-c", f"read_lib -w {g.LIB}; read -m {g.C}/{b}/{s}/raw.v; strash; write_aiger {o}_a.aig; read -m {o}.v; strash; cec -n {o}_a.aig"], 120); return b, s, i, float(x[1]), float(x[0]), "ok" if "Networks are equivalent" in c else "open"


def heldout(B=("arbiter", "sin", "voter", "square", "mem_ctrl", "multiplier"), I=(0, 50, 1, 16, 18)):
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 8))) as ex: R = list(ex.map(big, [(b, s, i) for b in B for s in SRC for i in I]))
    V = {r[:3]: r[3:] for r in R}; K = [(b, s) for b in B for s in SRC]; gm = lambda v: f"{(math.exp(st.mean(map(math.log, v))) - 1) * 100:+.1f}%"
    md = [f"# Sizing sets picked on ten small circuits, tried on six others ({len(K)} netlists, sized STA, no wires)", "", "| set | delay | area | faster / slower | " + " | ".join(f"{b} {SRC[s]}" for b, s in K) + " |", "|---" * (len(K) + 4) + "|"]
    for i in I[1:]: q = [V[*k, i][0] / V[*k, 0][0] for k in K]; md.append(f"| {i} | {gm(q)} | {gm([V[*k, i][1] / V[*k, 0][1] for k in K])} | {sum(v < 1 for v in q)} / {sum(v > 1 for v in q)} | " + " | ".join(f"{(v - 1) * 100:+.0f}%" for v in q) + " |")
    md += ["", f"Equivalence (against the netlist before sizing): {sum(r[5] == 'ok' for r in R)} of {len(R)} proved, not proved: {[r[:3] for r in R if r[5] != 'ok']}."]
    open(f"{O}/heldout.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/heldout.csv", "w") as f: w = csv.writer(f); w.writerow("circuit structure set delay area cec".split()); w.writerows(R)


if __name__ == "__main__":
    os.makedirs(D, exist_ok=True)
    if sys.argv[1] == "table": table(); sys.exit()
    if sys.argv[1] == "heldout": heldout(); sys.exit()
    N = int(sys.argv[2]); B = sys.argv[3:]; R = {}
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 9))) as ex:
        for b, s, i, r in ex.map(one, [(b, s, i) for b in B for s in SRC for i in range(N)]): R.setdefault((b, s), []).append(r)
    for (b, s), v in R.items(): json.dump(v, open(f"{D}/{b}-{s}.json", "w"))
