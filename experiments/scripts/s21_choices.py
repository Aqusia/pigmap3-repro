#!/usr/bin/env python3
"""Give the mapper several structures at once: store them, let ABC's `fraig_restore` merge them into choice nodes, then `map` (r) or `dch; map` (d).
-> results_s21/choices.{csv,md}, sized STA against the fixed 8 steps alone. Run s21_represent.py est first (needs its f8|dch results)."""
import csv, json, math, os, re, statistics as st
from concurrent.futures import ThreadPoolExecutor
import s21_represent as g
from s22_mixed_search import strip
W = f"{g.C}/choices"; B = "ctrl int2float router cavlc dec priority i2c adder max bar".split()
SETS = {"original + 4 steps + 8 steps": ["f8", "r1", ""], "8 steps + its XAG": ["f8", "f8>xag"], "8 steps + 2 others": ["f8", "f8>xag", "xmg>f8"],
        "8 steps + 4 others": ["f8", "f8>xag", "xmg>f8", "sop>f8", "f8>sop"]}


def one(t):
    b, k, m = t; o = f"{W}/{b}_{list(SETS).index(k)}{m}"; n = []
    for i, q in enumerate(SETS[k] + [None]):         # the last one is the benchmark itself; all get ABC's default names, or fraig_store drops them
        f = f"{g.R}/benchmarks/{b}.aig" if q is None else g.structure(b, [x for x in q.split(">") if x]); y = f"{o}.{i}.aig"
        g.sh([g.ABC, "-c", f"read_aiger {f}; strash; write_aiger {y}"]); d = strip(y); open(y, "wb").write(d); n.append(y)
    st_ = "; ".join(f"read_aiger {x}; strash; fraig_store" for x in n[:-1])
    a = g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; {st_}; fraig_restore; {'dch; ' if m == 'd' else ''}map; topo; write_verilog {o}.v"]); assert "Trying to store" not in a, a[-300:]
    r = g.sh([g.ABC, "-c", f"read_lib -w {g.LIB}; read -m {o}.v; {g.SIZE}; topo; stime"]); x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", r)[-1]
    q = g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read -m {o}.v; cec {n[-1]}"]); assert "Networks are equivalent" in q, (t, q[-200:])     # by name: choices reorder the ports
    return b, k, m, float(x[1]), float(x[0])


if __name__ == "__main__":
    os.makedirs(W, exist_ok=True); os.makedirs(g.O, exist_ok=True)
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 6))) as ex: R = list(ex.map(one, [(b, k, m) for k in SETS for m in "rd" for b in B]))
    base = {b: json.load(open(f"{g.C}/{b}/f8-dch/sta.json"))["sized"] for b in B}
    with open(f"{g.O}/choices.csv", "w") as f: w = csv.writer(f); w.writerow("circuit structures mapper sized_delay sized_area".split()); w.writerows([b, k, "dch; map" if m == "d" else "map", d, a] for b, k, m, d, a in R)
    gm = lambda v: f"{(math.exp(st.mean(map(math.log, v))) - 1) * 100:+.1f}%"
    md = ["# Several structures merged as choices, against `f8|dch` (sized STA, 10 circuits, all equivalent)", "", "| structures | mapper | delay | median | better/tie/worse | area |", "|---" * 6 + "|"]
    for k in SETS:
        for m in "rd":
            q = [(d / base[b][0], a / base[b][1]) for b, K, M, d, a in R if (K, M) == (k, m)]; v = [x[0] for x in q]
            md.append(f"| {k} | {'`dch; map`' if m == 'd' else '`map`'} | {gm(v)} | {(st.median(v) - 1) * 100:+.1f}% | {sum(x < .99 for x in v)}/{sum(.99 <= x <= 1.01 for x in v)}/{sum(x > 1.01 for x in v)} | {gm([x[1] for x in q])} |")
    open(f"{g.O}/choices.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
