#!/usr/bin/env python3
"""random vs greedy vs MCTS over ABC recipes (runs9b, content-hashed): estimated delay (sized STA), 3 seeds. -> results_s9/summary.md"""
import json, math, os, statistics as st, sys
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH
from s1_gen import gm, wtl
O = os.environ.get("S9_OUT", "runs9b"); POL = ["random", "greedy", "mcts"]
D = {(b, p, k): json.load(open(f"{W}/{O}/{b}/{p}_s{k}.json")) for b in BENCH for p in POL for k in (1, 2, 3)}
def at(b, p, k, n): return min(x[2] for x in D[b, p, k]["hist"][:n + 1] if x[2] is not None)
md = ["# Searching ABC recipes: random vs greedy vs MCTS (estimated delay = STA after sizing, no wires)", "",
      "| bench | original | " + " | ".join(f"{p} mean (best–worst)" for p in POL) + " |", "|---" * 5 + "|"]
for b in BENCH:
    c = []
    for p in POL:
        v = [at(b, p, k, 100) for k in (1, 2, 3)]; c.append(f"{st.mean(v):.0f} ({min(v):.0f}–{max(v):.0f})")
    md.append(f"| {b} | {D[b,'random',1]['start']:.0f} | " + " | ".join(c) + " |")
md += ["", "| evaluations | " + " | ".join(f"{p} vs original" for p in POL) + " | greedy vs random | MCTS vs random | MCTS vs greedy |", "|---" * 7 + "|"]
for n in (10, 25, 50, 100):
    m = {(b, p): st.mean(at(b, p, k, n) for k in (1, 2, 3)) for b in BENCH for p in POL}
    o = {b: D[b, "random", 1]["start"] for b in BENCH}
    pr = lambda x, y: [(m[b, x], m[b, y]) for b in BENCH]
    md.append(f"| {n} | " + " | ".join(f"{gm([(m[b, p], o[b]) for b in BENCH]):+.1f}%" for p in POL) +
              " | " + " | ".join(f"{gm(pr(x, y)):+.1f}% ({wtl(pr(x, y))})" for x, y in (("greedy", "random"), ("mcts", "random"), ("mcts", "greedy"))) + " |")
use = {}
for b in BENCH:
    for p in POL:
        for k in (1, 2, 3):
            for a in D[b, p, k]["path"]: use[a] = use.get(a, 0) + 1
md += ["", "Steps in the 72 winning recipes: " + ", ".join(f"{a} {n}" for a, n in sorted(use.items(), key=lambda x: -x[1])),
       "", f"Distinct structures out of 101, mean: " + ", ".join(f"{p} {st.mean(D[b, p, k]['distinct'] for b in BENCH for k in (1,2,3)):.0f}" for p in POL)]
os.makedirs(f"{W}/results_s9", exist_ok=True); open(f"{W}/results_s9/summary.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
