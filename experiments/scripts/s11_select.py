#!/usr/bin/env python3
"""Selective restructuring, output granularity (prototype, estimated delay only).
A = original structure (area-cleaned with dc2), B = restructured (`if -g` or the fixed 8 steps).
Output o keeps A's cone when level_A(o) <= t * depth(B): it is not going to be critical, so do not pay area for it.
Otherwise it takes B's cone. The merged AIG goes through the same dch; map; sizing. cec against the original.
Usage: s11_select.py <jobs> <bench...>  -> runs11/<bench>/sel_*.json
"""
import json, os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, f"{W}/scripts")
from s11_heldout import run, GEN, LIB, SIZE, F8
SRC = {"A": "dc2; dc2", "Bifg": "if -g -K 6; strash; dc2", "Bfix8": F8}


def read(f):
    d = open(f, "rb").read(); p = d.index(b"\n") + 1; _, i, l, o, a = map(int, d[:p].split()[1:6]); assert l == 0
    O = []
    for _ in range(o): q = d.index(b"\n", p); O.append(int(d[p:q])); p = q + 1
    def num():
        nonlocal p
        x = s = 0
        while True:
            c = d[p]; p += 1; x |= (c & 127) << s; s += 7
            if c < 128: return x
    N = []
    for k in range(a): h = 2 * (i + k + 1); r0 = h - num(); N.append((r0, r0 - num()))
    lev = [0] * (i + a + 1)
    for k, (x, y) in enumerate(N): lev[i + k + 1] = 1 + max(lev[x >> 1], lev[y >> 1])
    return i, O, N, lev


def merge(fa, fb, t, out):
    ia, oa, na, la = read(fa); ib, ob, nb, lb = read(fb); assert ia == ib and len(oa) == len(ob)
    D = max(lb[o >> 1] for o in ob); keep = [la[o >> 1] <= t * D for o in oa]; off = len(na)
    m = lambda x: x if (x >> 1) <= ia else x + 2 * off
    with open(out, "w") as f:
        f.write(f"aag {ia + len(na) + len(nb)} {ia} 0 {len(oa)} {len(na) + len(nb)}\n")
        f.writelines(f"{2 * k + 2}\n" for k in range(ia))
        f.writelines(f"{a if k else m(b)}\n" for a, b, k in zip(oa, ob, keep))
        f.writelines(f"{2 * (ia + k + 1)} {x} {y}\n" for k, (x, y) in enumerate(na))
        f.writelines(f"{2 * (ia + off + k + 1)} {m(x)} {m(y)}\n" for k, (x, y) in enumerate(nb))
    return sum(keep), len(keep), D


def aag2aig(src, dst):   # ABC only reads binary AIGER; topological order already holds, so re-encode directly
    L = open(src).read().split("\n"); _, M, I, _, O, A = L[0].split(); I, O, A = int(I), int(O), int(A); r = bytearray(f"aig {I + A} {I} 0 {O} {A}\n".encode())
    for x in L[1 + I:1 + I + O]: r += f"{x}\n".encode()
    for x in L[1 + I + O:1 + I + O + A]:
        h, a, b = map(int, x.split()); a, b = max(a, b), min(a, b)
        for v in (h - a, a - b):
            while v > 127: r.append(v & 127 | 128); v >>= 7
            r.append(v)
    open(dst, "wb").write(r)


def evalaig(b, name, aig, extra=None):
    f = f"{W}/runs11/{b}/{name}"
    run(f"read_genlib {GEN}; read_aiger {aig}; strash; dch; map; topo; write_verilog {f}.v", 600)
    s = run(f"read_lib -w {LIB}; read -m {f}.v; {SIZE}; write_verilog {f}_sized.v; topo; stime; cec -n {W}/phyLS/benchmarks/{b}.aig", 45)
    if s == "TIMEOUT": s = run(f"read_lib -w {LIB}; read -m {f}.v; {SIZE}; write_verilog {f}_sized.v; topo; stime", 600)
    x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", s); r = {"area": float(x[-1][0]), "delay": float(x[-1][1])} if x else {}
    r["cec"] = "ok" if "Networks are equivalent" in s else "bad" if "NOT EQUIVALENT" in s.upper() else "unknown"
    r.update(extra or {}); json.dump(r, open(f + ".json", "w")); return r


def src(t):
    b, k = t; f = f"{W}/runs11/{b}/src_{k}.aig"
    if not os.path.exists(f): run(f"read_aiger {W}/phyLS/benchmarks/{b}.aig; strash; {SRC[k]}; strash; write_aiger {f}", 600)
    return f


def job(t):
    b, B, th = t; d = f"{W}/runs11/{b}"; n = f"sel_{B}_{th}"
    if th == "full": return b, n, evalaig(b, n, f"{d}/src_{B}.aig")
    if th == "none": return b, "sel_A", evalaig(b, "sel_A", f"{d}/src_A.aig")
    k, o, D = merge(f"{d}/src_A.aig", f"{d}/src_{B}.aig", th, f"{d}/{n}.aag"); aag2aig(f"{d}/{n}.aag", f"{d}/{n}.aig"); os.remove(f"{d}/{n}.aag")
    return b, n, evalaig(b, n, f"{d}/{n}.aig", {"kept_A": k, "outputs": o, "depthB": D})


if __name__ == "__main__":
    B = sys.argv[2:]
    with ThreadPoolExecutor(int(sys.argv[1])) as ex:
        list(ex.map(src, [(b, k) for b in B for k in SRC]))
        J = [(b, "A", "none") for b in B] + [(b, x, t) for b in B for x in ("Bifg", "Bfix8") for t in ("full", 0.8, 1.0)]
        for b, n, r in ex.map(job, J): print(b, n, r, flush=True)
