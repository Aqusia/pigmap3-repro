#!/usr/bin/env python3
"""Is search needed, or does one fixed ABC recipe do it? Estimated delay of fixed recipes -> runs9b/fixed.json"""
import json, math, os, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH
from s9_search import Pool
F = ["ifg", "ifg ifg", "ifg ifg ifg", "ifg ifx", "ifg rfz ifg rfz", "ifg rwz ifg rwz", "ifg ifx rfz rwz", "ifg dchif ifg dchif", "ifg dmf ifg dmf", "ifg ifx rfz rwz ifg ifx rfz rwz"]
def one(t):
    b, r = t; P = Pool(b); h = P.root
    for a in r.split(): h = P.step(h, a)
    return P.cost(h)[0]
ex = ThreadPoolExecutor(16); T = [(b, r) for r in F for b in ["log2", "multiplier", "mem_ctrl", "square", "voter", "sin", "arbiter", "bar"]]
V = dict(zip(T, ex.map(one, T))); O = {b: json.load(open(f"{W}/runs9b/{b}/random_s1.json"))["start"] for b in BENCH}
g = lambda f: (math.exp(st.mean(math.log(f(b)) for b in BENCH)) - 1) * 100
gr = {b: st.mean(json.load(open(f"{W}/runs9b/{b}/greedy_s{k}.json"))["best"] for k in (1, 2, 3)) for b in BENCH}
for r in F: print(f"{r:34s} vs original {g(lambda b: V[b, r] / O[b]):+.1f}%  vs greedy {g(lambda b: V[b, r] / gr[b]):+.1f}% ", " ".join(f"{b}={V[b, r]:.0f}" for b in BENCH))
print(f"best fixed per bench: vs original {g(lambda b: min(V[b, r] for r in F) / O[b]):+.1f}%  vs greedy {g(lambda b: min(V[b, r] for r in F) / gr[b]):+.1f}%")
json.dump({f"{b}|{r}": v for (b, r), v in V.items()}, open(f"{W}/runs9b/fixed.json", "w"))
