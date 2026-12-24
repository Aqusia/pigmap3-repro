#!/usr/bin/env python3
"""Restructure (8 steps), then recover area without adding levels: ABC resub/rewrite/refactor keep the network depth by default,
so nodes with slack may get deeper and smaller while the critical ones stay. Estimated delay only.
Usage: s11_recover.py <jobs> <bench...>   -> runs11/<bench>/rec_*.json"""
import sys, os, json
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f"{W}/scripts")
from s11_heldout import run, F8, R1
from s11_select import evalaig
RS = "resub -K 6; rewrite; resub -K 6 -N 2; refactor; resub -K 8; balance; resub -K 8 -N 2; rewrite; resub -K 10; rewrite -z; resub -K 10 -N 2; balance; resub -K 12; refactor -z; resub -K 12 -N 2; rewrite -z; balance"
V = {"rec_1": f"{F8}; {RS}", "rec_2": f"{F8}; {RS}; {RS}", "rec_in": f"{R1}; {RS}; {R1}; {RS}"}
def job(t):
    b, n = t; f = f"{W}/runs11/{b}/{n}.aig"; os.makedirs(os.path.dirname(f), exist_ok=True)
    if os.path.exists(f"{f[:-4]}.json"): return b, n, json.load(open(f"{f[:-4]}.json"))
    run(f"read_aiger {W}/phyLS/benchmarks/{b}.aig; strash; {V[n]}; strash; write_aiger {f}", 900); return b, n, evalaig(b, n, f)
if __name__ == "__main__":
    with ThreadPoolExecutor(int(sys.argv[1])) as ex:
        for b, n, r in ex.map(job, [(b, n) for b in sys.argv[2:] for n in V]): print(b, n, r, flush=True)
