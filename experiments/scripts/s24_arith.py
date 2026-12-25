#!/usr/bin/env python3
"""How far are the searched structures from textbook ones?  Build EPFL's arithmetic circuits from known architectures, with the same ports.
  adder       parallel-prefix carry (Sklansky, Kogge-Stone, Brent-Kung, Han-Carlson, Sklansky with limited fanout)
  max         all six 128-bit comparisons in parallel, one-hot select
  priority    divide-and-conquer encoder, or one-hot + OR trees
  square, multiplier   carry-save tree (Dadda-like, earliest bits first) + prefix adder;  voter  carry-save count + comparison
  gen                  write cmp24/<circuit>/<variant>.aig; each is simulated against the benchmark and checked with cec
  est                  map + size every variant -> results_s24/arith.{csv,md}
"""
import csv, heapq, json, os, random, re, sys
from concurrent.futures import ThreadPoolExecutor
import s21_represent as g
D, O = f"{g.E}/cmp24", f"{g.E}/results_s24"; Z = "-z" if os.environ.get("SIZING") == "3" else ""     # -z: better sizing script


class Aig:
    def __init__(s, n): s.n, s.ands, s.h, s.lev, s.outs = n, [], {}, [0] * (n + 1), []
    def pi(s, i): return 2 * (i + 1)
    def AND(s, a, b):
        if a > b: a, b = b, a
        if a == 0 or a == b ^ 1: return 0
        if a == 1 or a == b: return b
        if (a, b) not in s.h:
            s.ands.append((b, a)); s.lev.append(1 + max(s.lev[a >> 1], s.lev[b >> 1])); s.h[a, b] = 2 * (s.n + len(s.ands))
        return s.h[a, b]
    def OR(s, a, b): return s.AND(a ^ 1, b ^ 1) ^ 1
    def XOR(s, a, b): return s.OR(s.AND(a, b ^ 1), s.AND(a ^ 1, b))
    def MUX(s, c, t, e): return s.OR(s.AND(c, t), s.AND(c ^ 1, e))
    def MAJ(s, a, b, c): return s.OR(s.AND(a, b), s.AND(c, s.OR(a, b)))
    def FA(s, a, b, c): return s.XOR(s.XOR(a, b), c), s.MAJ(a, b, c)
    def tree(s, op, v, zero):
        q = [(s.lev[x >> 1], i, x) for i, x in enumerate(v)]; heapq.heapify(q); k = len(q)     # earliest operands first
        if not q: return zero
        while len(q) > 1: x = op(heapq.heappop(q)[2], heapq.heappop(q)[2]); heapq.heappush(q, (s.lev[x >> 1], k, x)); k += 1
        return q[0][2]
    def ALL(s, v): return s.tree(s.AND, v, 1)
    def ANY(s, v): return s.tree(s.OR, v, 0)
    def write(s, f):
        def num(x):
            o = b""
            while x > 127: o += bytes([x & 127 | 128]); x >>= 7
            return o + bytes([x])
        with open(f, "wb") as h:
            h.write(f"aig {s.n + len(s.ands)} {s.n} 0 {len(s.outs)} {len(s.ands)}\n".encode() + "".join(f"{o}\n" for o in s.outs).encode())
            for i, (a, b) in enumerate(s.ands): l = 2 * (s.n + i + 1); h.write(num(l - a) + num(a - b))


def read(f):
    d = open(f, "rb").read(); e = d.index(b"\n"); m, i, _, o, a = map(int, d[4:e].split()[:5]); p = e + 1; outs = []; ands = []
    for _ in range(o): q = d.index(b"\n", p); outs.append(int(d[p:q])); p = q + 1
    def num():
        nonlocal p; x = sh = 0
        while d[p] & 128: x |= (d[p] & 127) << sh; sh += 7; p += 1
        x |= d[p] << sh; p += 1; return x
    for k in range(a): l = 2 * (i + k + 1); x = l - num(); ands.append((x, x - num()))
    return i, outs, ands


def simulate(n, outs, ands, pats, w):
    M = (1 << w) - 1; v = [0] + pats; lit = lambda l: v[l >> 1] ^ (M if l & 1 else 0)
    for a, b in ands: v.append(lit(a) & lit(b))
    return [lit(o) for o in outs]


def prefix(A, gg, pp, kind):
    """carry-out of every position from bitwise generate / propagate"""
    n = len(gg); G, P = list(gg), list(pp)
    def comb(i, j): G[i], P[i] = A.OR(G[i], A.AND(P[i], G[j])), A.AND(P[i], P[j])
    def layer(pairs): og, op = list(G), list(P); [(G.__setitem__(i, A.OR(og[i], A.AND(op[i], og[j]))), P.__setitem__(i, A.AND(op[i], op[j]))) for i, j in pairs]
    if kind == "sklansky":
        s = 1
        while s < n: layer([(i, (i // s) * s - 1) for i in range(n) if (i // s) & 1]); s *= 2
    elif kind == "koggestone":
        s = 1
        while s < n: layer([(i, i - s) for i in range(s, n)]); s *= 2
    elif kind == "brentkung":
        s = 1
        while s < n: layer([(i, i - s) for i in range(2 * s - 1, n, 2 * s)]); s *= 2
        s //= 2
        while s: layer([(i, i - s) for i in range(3 * s - 1, n, 2 * s)]); s //= 2
    elif kind == "hancarlson":
        layer([(i, i - 1) for i in range(1, n, 2)]); s = 2
        while s < n: layer([(i, i - s) for i in range(s + 1, n, 2)]); s *= 2
        layer([(i, i - 1) for i in range(2, n, 2)])
    elif kind.startswith("knowles"):                     # last layers like Kogge-Stone, fanout capped at 2^f
        f = int(kind[7:]); s = 1
        while s < n:
            c = min(s, 1 << f); layer([(i, ((i // c) * c - 1) - (s - c)) for i in range(n) if ((i // c) * c - 1) - (s - c) >= 0]); s *= 2
    return G


def add(A, a, b, kind, cin=None):
    gg = [A.AND(x, y) for x, y in zip(a, b)]; pp = [A.XOR(x, y) for x, y in zip(a, b)]; t = [A.OR(x, y) for x, y in zip(a, b)]
    c = prefix(A, gg, t, kind); return [pp[0]] + [A.XOR(pp[i], c[i - 1]) for i in range(1, len(a))] + [c[-1]]


def adder(kind):
    A = Aig(256); A.outs = add(A, [A.pi(i) for i in range(128)], [A.pi(128 + i) for i in range(128)], kind); return A


def less(A, a, b, radix):                                  # a < b, tree of (less, equal)
    q = [(A.AND(x ^ 1, y), A.OR(x ^ 1, y)) for x, y in zip(a[:-1] + [b[-1]], b[:-1] + [a[-1]])]     # (less, less-or-equal), lsb first; signed: swap the top bits
    while len(q) > 1:
        r = []
        for i in range(0, len(q), radix):
            v = q[i:i + radix][::-1]; r.append((A.ANY([A.ALL([z[1] for z in v[:k]] + [v[k][0]]) for k in range(len(v))]), A.ALL([z[1] for z in v])))
        q = r
    return q[0][0]


def maxi(radix, sel):
    A = Aig(512); w = [[A.pi(128 * k + i) for i in range(128)] for k in range(4)]
    if sel == "onehot":
        L = {(i, j): less(A, w[j], w[i], radix) for i in range(4) for j in range(i + 1, 4)}
        ge = lambda i, j: L[i, j] if i < j else L[j, i] ^ 1     # on ties the higher index wins
        s = [A.ALL([ge(i, j) for j in range(4) if j != i]) for i in range(4)]
        A.outs = [A.ANY([A.AND(s[k], w[k][i]) for k in range(4)]) for i in range(128)] + [A.OR(s[1], s[3]), A.OR(s[2], s[3])]
    else:                                                       # two-level tournament
        c0, c1 = less(A, w[1], w[0], radix) ^ 1, less(A, w[3], w[2], radix) ^ 1
        x = [A.MUX(c0, w[1][i], w[0][i]) for i in range(128)]; y = [A.MUX(c1, w[3][i], w[2][i]) for i in range(128)]; c = less(A, y, x, radix) ^ 1
        A.outs = [A.MUX(c, y[i], x[i]) for i in range(128)] + [A.MUX(c, c1, c0), c]
    return A


def priority(kind, msb=True):
    A = Aig(128); v = [A.pi(i) for i in range(128)]
    if msb: v = v[::-1]                                        # v[0] has the highest priority
    if kind == "tree":
        def f(q):
            if len(q) == 1: return q[0], []
            h = len(q) // 2; a, x = f(q[:h]); b, y = f(q[h:]); return A.OR(a, b), [A.MUX(a, p, r) for p, r in zip(x, y)] + [a ^ 1]
        any_, idx = f(v)
    else:                                                       # none before i -> one-hot -> OR
        n = prefix(A, v, [1] * 128, kind); hot = [v[0]] + [A.AND(v[i], n[i - 1] ^ 1) for i in range(1, 128)]; any_ = n[-1]
        idx = [A.ANY([hot[i] for i in range(128) if i >> k & 1]) for k in range(7)]
    if msb: idx = [A.AND(x ^ 1, any_) for x in idx]
    A.outs = idx + [any_]; return A


def columns(A, col, width, kind):
    """Dadda reduction, earliest bits of a column first, then a prefix adder"""
    q = [list(c) for c in col[:width]] + [[] for _ in range(width - len(col))]; h = [2]
    while h[-1] < max(map(len, q)): h.append(h[-1] * 3 // 2)
    for t in h[::-1]:
        if t >= max(map(len, q)): continue
        new = [[] for _ in range(width + 1)]                    # carries of this stage, counted against the next column's height
        for i in range(width):
            v = sorted(q[i], key=lambda x: A.lev[x >> 1])
            while len(v) + len(new[i]) > t:
                if len(v) + len(new[i]) == t + 1: x, y = v.pop(0), v.pop(0); s, c = A.XOR(x, y), A.AND(x, y)
                else: s, c = A.FA(v.pop(0), v.pop(0), v.pop(0))
                new[i].append(s); new[i + 1].append(c)
            q[i] = v + new[i]
    r = [c + [0, 0] for c in q]; assert max(map(len, q)) <= 2
    return add(A, [x[0] for x in r], [x[1] for x in r], kind)[:width]


def multiplier(kind):
    A = Aig(128); c = [[] for _ in range(128)]
    for i in range(64):
        for j in range(64): c[i + j].append(A.AND(A.pi(i), A.pi(64 + j)))
    A.outs = columns(A, c, 128, kind); return A


def square(kind):
    A = Aig(64); c = [[] for _ in range(129)]
    for i in range(64):
        c[2 * i].append(A.pi(i))
        for j in range(i): c[i + j + 1].append(A.AND(A.pi(i), A.pi(j)))
    A.outs = columns(A, c, 128, kind); return A


def voter(kind):
    A = Aig(1001); s = columns(A, [[A.pi(i) for i in range(1001)]], 10, kind); t = 501; ge = 1     # count >= 501
    for i in range(10): ge = A.AND(s[i], ge) if t >> i & 1 else A.OR(s[i], ge)
    A.outs = [ge]; return A


PRE = ["sklansky", "koggestone", "brentkung", "hancarlson", "knowles1", "knowles2", "knowles3"]
GEN = {"adder": {k: lambda k=k: adder(k) for k in PRE},
       "max": {f"{s}{r}": lambda s=s, r=r: maxi(r, s) for s in ("onehot", "tournament") for r in (2, 3, 4)},
       "priority": {k: lambda k=k: priority(k) for k in ("tree", "sklansky", "koggestone", "brentkung", "knowles2")},
       **{b: {k: lambda k=k, f=f: f(k) for k in PRE[:4]} for b, f in (("square", square), ("multiplier", multiplier), ("voter", voter))}}


def gen(t):
    b, k = t; os.makedirs(f"{D}/{b}", exist_ok=True); A = GEN[b][k](); f = f"{D}/{b}/{k}.aig"; A.write(f)
    n, o, a = read(f"{g.R}/benchmarks/{b}.aig"); assert (n, len(o)) == (A.n, len(A.outs)), (b, n, len(o)); w = 4096; R = random.Random(b + k); bad = 0
    n2, o2, a2 = read(f); assert a2 == A.ands
    for r in range(6):
        den = (1, 1, 2, 4, 6, 1)[r]; v = [R.getrandbits(w) for _ in range(n)]           # also sparse patterns, and equal operands for the carry chains
        for _ in range(den - 1): v = [x & R.getrandbits(w) for x in v]
        if r == 5 and n in (256, 512): v = [v[i % 128] ^ (R.getrandbits(w) & R.getrandbits(w) & R.getrandbits(w) & R.getrandbits(w) & R.getrandbits(w) & R.getrandbits(w)) for i in range(n)]
        bad += sum(x != y for x, y in zip(simulate(n, o, a, v, w), simulate(n, o2, a2, v, w)))
    q = g.sh([g.ABC, "-c", f"&r {f}; &cec {g.R}/benchmarks/{b}.aig"], int(os.environ.get("CEC_T", 50)))
    c = "ok" if "Networks are equivalent" in q else "BAD" if "NOT EQUIVALENT" in q.upper() else "open"
    return b, k, len(A.ands), max(A.lev), "simulation " + ("ok" if not bad else f"{bad} outputs differ"), c


MAPS = {"dch": "strash; dch; map", "map": "strash; map", "emo2": "; ".join(["st; if -g -K 6 -C 8; st; dch; map"] * 2)}


def est(t):
    b, k, m = t; d = f"{D}/{b}/{k}-{m}{Z}"; os.makedirs(d, exist_ok=True)
    g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read_aiger {D}/{b}/{k}.aig; {g.AB['f8'] + '; ' + g.MAP['dch'] if m == 'f8' else MAPS[m]}; topo; write_verilog {d}/raw.v"])
    o = g.sh([g.ABC, "-c", f"read_lib -w {g.LIB}; read -m {d}/raw.v; {g.SIZE}; write_verilog {d}/sized.v; topo; stime"]); x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", o)[-1]
    json.dump({"sized": [float(x[1]), float(x[0])]}, open(f"{d}/sta.json", "w")); return b, k, m, float(x[1]), float(x[0])


if __name__ == "__main__":
    B = sys.argv[2:] or list(GEN); T = [(b, k) for b in B for k in GEN[b]]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 8))) as ex:
        if sys.argv[1] == "gen":
            for r in ex.map(gen, T): print(*r, flush=True)
        else:
            R = list(ex.map(est, [(b, k, m) for b, k in T for m in ("dch", "map", "emo2", "f8")])); os.makedirs(O, exist_ok=True)
            with open(f"{O}/arith{Z}.csv", "w") as f: w = csv.writer(f); w.writerow("circuit architecture mapping sized_delay sized_area".split()); w.writerows(R)
            import s22_mixed_search as m
            md = ["# Textbook architectures against the ABC recipes and the search (sized STA, ps, no wires)", "", "| circuit | best of 4 recipes (area) | search, 60 evaluations: best seed (area) | best textbook (area) | which |", "|---" * 5 + "|"]
            for b in B:
                x = min(json.load(open(p))["sized"] for q in g.BASE if os.path.exists(p := f"{g.C}/{b}/{g.name(q)}/sta.json"))
                s = [json.load(open(p))["best"] for S in ("aig", "mixed") for i in "123" if os.path.exists(p := f"{m.C}/{b}/{S}_{i}/log.json")]
                y = min((r for r in R if r[0] == b), key=lambda r: r[3]); show = lambda v: f"{v[0]:.0f} ({v[1]:.0f})"
                md.append(f"| {b} | {show(x)} | {show(min(s)) if s else '–'} | {show(y[3:])} | {y[1]}, `{y[2]}` |")
            open(f"{O}/arith{Z}.md", "w").write("\n".join(md) + "\n"); print("\n".join(md)); print()
            for b in B: print(b, {k: [round(r[3]) for r in R if r[:2] == (b, k)] for k in GEN[b]})
