#!/usr/bin/env python3
"""Full-adder cells used well.  FAx1 of ASAP7 has two inverted outputs, so s28's trees need about two inverters per full adder.  A full adder is
self-dual, FA(~a,~b,~c) = (~s,~c): with all inputs inverted the inverted outputs are the true ones, and no inverter is needed.
  d_*   the Dadda tree of s28, only the polarity of every full adder chosen
  t_*   column by column in order of arrival time (three-greedy, delays of the library), polarity and input pins chosen together
  m_*   order of arrival with the delay tables of the library (slew, load, wire): a full adder is weak, and an inverter after its sum output makes the next
        one faster, so the polarity is chosen for time;  n_* the same tree, inverters saved where there is slack
  p_*   the tree of m_*, and the final adder built for the arrival times that the tree leaves (cap<k>: at most k levels more than Sklansky)
  x_*   full adders found automatically in the EPFL netlist (XOR3 and majority over the same three signals); x0_* the same netlist without them
  gen [circuit...]    write route26/<circuit>/<variant>/top.v after simulation against the benchmark, print inverters and estimated arrival
  find [circuit...]   how many full adders are found in a benchmark
  check [circuit...]  final netlists after P&R;   report  -> results_s29/routed.{csv,md}"""
import bisect, csv, itertools, math, os, random, re, statistics as st, sys
import s28_yosys as s
a, g, x, r = s.a, s.g, s.x, s.r; O = f"{g.E}/results_s29"; INV, NAND, GATE = 11.0, 11.0, 18.0


def fa_delays():
    """max over arcs and edges of FAx1, 20 ps input slew, 2.88 fF load: {(input, output): ps}"""
    t = open(g.LIB).read(); i = re.search(r"cell\s*\(FAx1_ASAP7_75t_R\)", t).start(); n = re.compile(r"\n\s*cell\s*\(").search(t, i + 10).start(); D = {}
    for q in re.split(r"\n\s*pin\s*\(", t[i:n])[1:]:
        o = q[:q.index(")")].strip()
        for z in re.split(r"\n\s*timing\s*\(\s*\)", q)[1:]:
            p = re.search(r'related_pin\s*:\s*"(\w+)"', z)[1]
            for v in re.findall(r"cell_(?:rise|fall)\s*\([^)]*\)\s*\{(.*?)\}", z, re.S): w = [list(map(float, u.replace(" ", "").strip(",").split(","))) for u in re.findall(r'"([^"]+)"', v)[2:]]; D[p, o] = max(D.get((p, o), 0), w[2][2])
    return D


class Net(a.Aig):
    """AND nodes and full-adder cells. at[node] = (arrival of the node, arrival of its complement); a full adder is two nodes, SN and CON as the cell gives them"""
    D = None
    def __init__(s, n, polarity=True): super().__init__(n); s.pol = polarity; s.at = [(0, 0)] + [(0, INV)] * n; s.inv = set(); s.D = Net.D = Net.D or fa_delays()
    def t(s, l): return s.at[l >> 1][l & 1]
    def AND(s, p, q):
        k = len(s.ands); o = super().AND(p, q)
        if len(s.ands) > k: m = max(s.t(p), s.t(q)); s.at.append((m + GATE, m + NAND))
        return o
    def free(s, l): return l < 2 or s.at[l >> 1][l & 1] <= s.at[l >> 1][l & 1 ^ 1]
    def cell(s, v, p):
        """(output time, inverters, pins) of a full adder on the literals v, all inverted if p"""
        v = [l ^ p for l in v]; k = min(itertools.permutations(v), key=lambda q: max(s.t(l) + s.D[i, o] for l, i in zip(q, ("A", "B", "CI")) for o in ("SN", "CON"))) if s.pol else v
        return max(s.t(l) + s.D[i, o] for l, i in zip(k, ("A", "B", "CI")) for o in ("SN", "CON")), sum(not s.free(l) for l in v), k
    def FA(s, x, y, z):
        p = min((0, 1), key=lambda p: s.cell((x, y, z), p)[1::-1]) if s.pol else 0; k = s.cell((x, y, z), p)[2]; s.inv |= {l for l in k if not s.free(l)}
        s.ands += [tuple(k), ()]; l = max(s.lev[q >> 1] for q in k); s.lev += [l + 4, l + 3]; i = s.n + len(s.ands)
        for o in ("SN", "CON"): m = max(s.t(l) + s.D[c, o] for l, c in zip(k, ("A", "B", "CI"))); s.at.append((m, m + INV))
        return 2 * (i - 1) + (not p), 2 * i + (not p)


def tables(cell):
    """{(input, output): (slews, loads, delay, output slew)}, the worst over edges and side inputs"""
    t = open(g.LIB).read(); i = re.search(r"cell\s*\(" + cell + r"\)", t).start(); n = re.compile(r"\n\s*cell\s*\(").search(t, i + 10).start(); D = {}
    for q in re.split(r"\n\s*pin\s*\(", t[i:n])[1:]:
        for z in re.split(r"\n\s*timing\s*\(\s*\)", q)[1:]:
            k = re.search(r'related_pin\s*:\s*"(\w+)"', z)[1], q[:q.index(")")].strip()
            for w, h in enumerate((r"cell_(?:rise|fall)", r"(?:rise|fall)_transition")):
                for v in re.findall(h + r"\s*\([^)]*\)\s*\{(.*?)\}", z, re.S):
                    X, Y, *V_ = [list(map(float, u.replace(" ", "").strip(",").split(","))) for u in re.findall(r'"([^"]+)"', v)]; e = D.setdefault(k, [X, Y, None, None])
                    e[2 + w] = V_ if e[2 + w] is None else [[max(c, d) for c, d in zip(p, o)] for p, o in zip(e[2 + w], V_)]
    return D


def look(e, sl, c):
    """(delay, output slew) by bilinear interpolation"""
    X, Y, *V_ = e; i = min(max(bisect.bisect(X, sl) - 1, 0), len(X) - 2); j = min(max(bisect.bisect(Y, c) - 1, 0), len(Y) - 2); p = (sl - X[i]) / (X[i + 1] - X[i]); q = (c - Y[j]) / (Y[j + 1] - Y[j])
    return [(1 - p) * ((1 - q) * v[i][j] + q * v[i][j + 1]) + p * ((1 - q) * v[i + 1][j] + q * v[i + 1][j + 1]) for v in V_]


class Real(Net):
    """at[node] = for the node and for its complement: (arrival, slew) at the input of the next full adder. WIRE fF on every net, INVx2 as inverter"""
    WIRE, CIN, CINV, T_ = 1.0, 2.2, 1.35, {}
    def __init__(s, n):
        super().__init__(n); s.T_.update({} if s.T_ else {k: tables(k + "_ASAP7_75t_R") for k in ("FAx1", "INVx2", "NAND2xp5")}); s.at = [((0, 20), (0, 20))] * (n + 1); s.tight = None; s.memo = {}
    def t(s, l): return s.at[l >> 1][l & 1][0]
    def free(s, l): return l <= 2 * s.n + 1 or l & 1 == (len(s.ands[(l >> 1) - s.n - 1]) == 2)
    def through(s, e, z): d, w = look(e, z[1], s.WIRE + s.CIN); return z[0] + d, w
    def AND(s, p, q):
        k = len(s.ands); o = super(Net, s).AND(p, q)
        if len(s.ands) > k: z = max(s.at[l >> 1][l & 1] for l in (p, q)); e = s.T_["NAND2xp5"]["A", "Y"]; s.at.append((s.via(e, z), s.through(e, z)))
        return o
    def via(s, e, z): d, w = look(e, z[1], s.CINV + .3); return s.through(s.T_["INVx2"]["A", "Y"], (z[0] + d, w))
    def outs_(s, v):
        """SN and CON, each directly and through an inverter, for literals v on A, B, CI"""
        F = s.T_["FAx1"]; r = []; Z = [(s.at[l >> 1][l & 1], c) for l, c in zip(v, ("A", "B", "CI"))]; pin = [max((z[0] + look(F[c, "CON"], z[1], s.CIN + s.WIRE)[0], look(F[c, "CON"], z[1], s.CIN + s.WIRE)[1]) for z, c in Z)]
        for o in ("SN", "CON"): r.append(tuple((max(q[0] for q in u), max(q[1] for q in u)) for u in zip(*[(s.through(F[c, o], z), s.via(F[c, o], z)) for z, c in Z])))
        return r
    def cell(s, v, p):
        v = tuple(sorted((l ^ p for l in v), key=s.t)); v = (v[0], v[1], v[2])
        if v not in s.memo: s.memo[v] = s.outs_(v)
        r = s.memo[v]; return max(min(q[0] for q in r[0]), min(q[0] for q in r[1])), sum(not s.free(l) for l in v), v
    def FA(s, x, y, z):
        """p: invert the inputs. For time; for fewer inverters if this full adder has slack (list `tight` of an earlier pass)"""
        i = len(s.ands); time = s.tight is None or s.tight[i]; p = min((0, 1), key=lambda p: s.cell((x, y, z), p)[:2] if time else s.cell((x, y, z), p)[1::-1]); k = s.cell((x, y, z), p)[2]; s.inv |= {l for l in k if not s.free(l)}
        s.at += s.memo[k]; s.ands += [k, ()]; l = max(s.lev[q >> 1] for q in k); s.lev += [l + 4, l + 3]; i = s.n + len(s.ands); return 2 * (i - 1) + (not p), 2 * i + (not p)


def arrival(A): return max(A.t(l) for l in A.rows)


def tails(A):
    """longest time from every full adder to the inputs of the final adder"""
    T = [None] * len(A.at)
    for l in A.rows: T[l >> 1] = 0
    for i in range(len(A.ands) - 1, -1, -1):
        q = A.ands[i]; d = A.n + 1 + i
        if len(q) == 3: up = [(T[d + j], min(z[0] for z in A.at[d + j])) for j in (0, 1) if T[d + j] is not None]
        elif q and T[d] is not None: up = [(T[d], min(z[0] for z in A.at[d]))]
        else: continue
        for l in q:
            if up: T[l >> 1] = max(T[l >> 1] or 0, max(t_ + o - A.t(l) for t_, o in up))
    return T


def fit(A, gg, pp, relax, cap, L=20):
    """prefix carries for bits that arrive at different times: best split of every range by dynamic programming (L ps per level), then nodes shared where the time allows"""
    n = len(gg); made = {(i, i): (gg[i], pp[i]) for i in range(n)}; fan = {}; T = [max(A.t(p), A.t(q)) for p, q in zip(gg, pp)]
    def best(T):
        D = [[0] * n for _ in range(n)]
        for i in range(n): D[i][i] = T[i]
        for w in range(1, n):
            for j in range(n - w): D[j + w][j] = min(max(D[j + w][k], D[k - 1][j]) for k in range(j + 1, j + w + 1)) + L
        return D, max(D[i][0] for i in range(n))
    D, R = best(T); full = math.ceil(math.log2(n)) + (cap or 0)
    while cap is not None:                                                                  # ABC sees levels, not arrival times: count early bits as late enough for an adder of `full` levels
        D, S = best([max(q, R - full * L) for q in T])
        if S <= R + 1e-6: break
        R += 2
    R += relax; at = {(i, i): D[i][i] for i in range(n)}; built = 0
    def ready(i, j, req): return at.get((i, j), 1e9) <= req + 1e-6                  # a node can be shared only if it is early enough here
    def node(i, j, req):
        nonlocal built
        if not ready(i, j, req):
            ok = [k for k in range(j + 1, i + 1) if max(D[i][k], D[k - 1][j]) + L <= req + 1e-6]
            k = min(ok, key=lambda k: ((not ready(i, k, req - L)) * (i - k) + (not ready(k - 1, j, req - L)) * (k - 1 - j), fan.get((k - 1, j), 0), max(D[i][k], D[k - 1][j])))
            u, v = node(i, k, req - L), node(k - 1, j, req - L); fan[k - 1, j] = fan.get((k - 1, j), 0) + 1; built += 1
            made[i, j] = A.OR(u[0], A.AND(u[1], v[0])), A.AND(u[1], v[1]) if j else 0; at[i, j] = max(at[i, k], at[k - 1, j]) + L; assert at[i, j] <= req + 1e-6
        return made[i, j]
    r = [node(i, 0, R)[0] for i in range(n - 1, -1, -1)][::-1]; A.fit = built, max(fan.values()), round(R); return r


def replay(A, tight):
    """same tree, polarities chosen again: for time in the full adders marked tight, for few inverters elsewhere"""
    N = Real(A.n); N.tight = tight; m = {i: 2 * i for i in range(A.n + 1)}; lit = lambda l: m[l >> 1] ^ (l & 1)
    for i, q in enumerate(A.ands):
        d = A.n + 1 + i
        if len(q) == 2: m[d] = N.AND(*map(lit, q))
        elif q: u, v = N.FA(*map(lit, q)); m[d], m[d + 1] = u ^ 1, v ^ 1
    assert len(N.ands) == len(A.ands); N.outs = [lit(o) for o in A.outs]; N.rows = [lit(l) for l in A.rows]; N.tat = arrival(N); return N


def save(A, slack=3, parts=24):
    """fewer inverters without making the tree more than `slack` ps slower: the full adders with most slack first, in groups that are halved when they do not fit"""
    T = tails(A); F = [i for i, q in enumerate(A.ands) if len(q) == 3]; k = lambda i: max([A.t(2 * (A.n + 1 + i + j)) + T[A.n + 1 + i + j] for j in (0, 1) if T[A.n + 1 + i + j] is not None] or [0])
    F.sort(key=k); n = -(-len(F) // parts); todo = [F[i:i + n] for i in range(0, len(F), n)][::-1]; tight = [True] * len(A.ands); best = A
    while todo:
        c = todo.pop(); w = list(tight)
        for i in c: w[i] = False
        N = replay(A, w)
        if N.tat <= A.tat + slack and len(N.inv) <= len(best.inv): best, tight = N, w
        elif len(c) > max(12, len(F) // 200): todo += [c[len(c) // 2:], c[:len(c) // 2]]
    return best


def verilog(b, A):
    v = s.verilog(b, A); return re.sub(r"wire s(\d+), c\d+, n\d+ = ~s\d+, n(\d+) = ~c\d+; (FAx1_ASAP7_75t_R u\d+ \(.*?), \.SN\(s\d+\), \.CON\(c\d+\)\);", r"wire n\1, n\2; \3, .SN(n\1), .CON(n\2));", v)


def simulate(A, v, w):
    M = (1 << w) - 1; V = [0] + v; lit = lambda l: V[l >> 1] ^ (M if l & 1 else 0)
    for q in A.ands:
        if len(q) == 2: V.append(lit(q[0]) & lit(q[1]))
        elif q: i, j, k = map(lit, q); V += [i ^ j ^ k ^ M, (i & j | i & k | j & k) ^ M]
    return [lit(o) for o in A.outs]


def timed(slack):
    """columns() of s24 with the order of arrival: the three earliest bits of a column, or later ones (at most `slack` ps) if that saves inverters"""
    def columns(A, col, width, kind):
        q = [list(c) for c in col[:width]] + [[] for _ in range(width + 1 - len(col))]; real = isinstance(A, Real); T = lambda l: min(A.at[l >> 1])[0] if real else min(A.at[l >> 1])
        for i in range(width):
            v = q[i]
            if len(v) > 2 and len(v) & 1: v.sort(key=T); p, z = v.pop(0), v.pop(0); v.append(A.XOR(p, z)); q[i + 1].append(A.AND(p, z))
            while len(v) > 2:
                v.sort(key=T); w = [l for l in v if T(l) <= T(v[2]) + slack][:5 if real else 9]
                def cost(c): e, n, _ = min((A.cell(c, p) for p in (0, 1)), key=lambda z: z[:2] if real else z[1::-1]); return (e, n) if real else (n, e)
                c = min(itertools.combinations(w, 3), key=cost)
                for l in c: v.remove(l)
                u, k = A.FA(*c); v.append(u); q[i + 1].append(k)
        e = [c + [0, 0] for c in q[:width]]; return a.add(A, [c[0] for c in e], [c[1] for c in e], kind)[:width]
    return columns


def build(b, kind, tree):
    """tree: 's28' (no polarity), 'd' (Dadda + polarity) or the slack of timed()"""
    old = a.Aig, a.columns, a.add, a.prefix; a.prefix = lambda A, G, P, k: fit(A, G, P, 0, int(k[3:]) if k[3:] else None) if k[:3] in ("fit", "cap") else old[3](A, G, P, k); a.Aig = Real if tree in ("m", "n") else lambda n: Net(n, tree != "s28")
    def add(A, p, q, kind, cin=None): A.rows = p + q; A.cut = len(A.ands); A.tat = max(A.t(l) if tree in ('m', 'n') else min(A.at[l >> 1]) for l in p + q); return old[2](A, p, q, kind, cin)
    a.add = add
    if tree not in ("s28", "d"): a.columns = timed(6 if tree in ("m", "n") else tree)
    try: A = getattr(a, b)(kind); return save(A) if tree == "n" else A
    finally: a.Aig, a.columns, a.add, a.prefix = old


def extract(f, use=True):
    """full adders of an AIG: nodes that are XOR3 and majority (up to complemented inputs) of the same three signals become one cell"""
    n, outs, ands = a.read(f); V = (0b10101010, 0b11001100, 0b11110000); cuts = [[]] + [[((i,), 0b10)] for i in range(1, n + 1)]; X, J = {}, {}
    def grow(tt, src, dst):
        o = 0
        for m in range(1 << len(dst)):
            k = sum((m >> dst.index(l) & 1) << i for i, l in enumerate(src)); o |= (tt >> k & 1) << m
        return o
    MAJ = {}
    for c in range(8):
        m = sum((sum((k >> i & 1) ^ (c >> i & 1) for i in range(3)) >= 2) << k for k in range(8)); MAJ.setdefault(m, (c, 0)); 
    for i, (p, q) in enumerate(ands):
        d = n + 1 + i; S = {}
        for (u, tu), (w, tw) in itertools.product(cuts[p >> 1], cuts[q >> 1]) if p > 1 and q > 1 else []:
            L = tuple(sorted(set(u) | set(w)))
            if len(L) > 3 or L in S: continue
            M = (1 << (1 << len(L))) - 1; S[L] = (grow(tu, u, L) ^ (M if p & 1 else 0)) & (grow(tw, w, L) ^ (M if q & 1 else 0))
        for L, t in S.items():
            if len(L) == 3:
                if t in (0x96, 0x69): X.setdefault(L, []).append((d, t == 0x69))
                elif t in MAJ: J.setdefault(L, []).append((d, MAJ[t][0]))
        cuts.append(sorted(S.items(), key=lambda z: len(z[0]))[:14] + [((d,), 0b10)])
    root = {}
    if use:
        for L in X:
            if L in J:
                for d, c in J[L]:
                    e, neg = X[L][0]
                    if d not in root and not (e in root and root[e][0] != L): root[d] = (L, "c", c, 0); root[e] = (L, "s", 0, neg)
    need = set(); todo = [o >> 1 for o in outs]                       # only what the outputs still use
    while todo:
        d = todo.pop()
        if d in need or d <= n: continue
        need.add(d); todo += list(root[d][0]) if d in root else [l >> 1 for l in ands[d - n - 1]]
    A = Net(n); A.at = A.at[:n + 1]; m = {i: 2 * i for i in range(n + 1)}; made = {}; lit = lambda l: m[l >> 1] ^ (l & 1)
    for d in sorted(need):
        if d not in root: m[d] = A.AND(*map(lit, ands[d - n - 1])); continue
        L, w, c, neg = root[d]
        if w == "s":                                                   # any polarity of the inputs gives the sum: take one already made for a majority
            k = next((k for k in made if k[0] == L), None) or (L, next(c for d2, c in J[L] if root.get(d2, (0,))[0] == L))
        else: k = (L, c)
        if k not in made: made[k] = A.FA(*[m[l] ^ (k[1] >> i & 1) for i, l in enumerate(L)])
        u, v = made[k]; m[d] = v if w == "c" else u ^ (bin(k[1]).count("1") & 1) ^ neg
    A.outs = [lit(o) for o in outs]; return A


def check(b, A):
    n, y, z = a.read(f"{g.R}/benchmarks/{b}.aig"); w = 4096; R = random.Random(b); bad = 0
    for i in range(6):
        v = [R.getrandbits(w) for _ in range(n)]
        for _ in range(i // 2): v = [c & R.getrandbits(w) for c in v] if i % 2 else [c | R.getrandbits(w) for c in v]
        bad += sum(c != d for c, d in zip(a.simulate(n, y, z, v, w), simulate(A, v, w)))
    return "simulation " + (f"BAD {bad}" if bad else "ok")


V = {"d_sk": ("sklansky", "d"), "t_sk": ("sklansky", 12), "t_bk": ("brentkung", 12), "m_sk": ("sklansky", "m"), "m_bk": ("brentkung", "m"), "n_sk": ("sklansky", "n"), "p_fit": ("fit", "m"), "p_cap1": ("cap1", "m"), "p_cap2": ("cap2", "m")}


def info(b, k, A): f = sum(len(q) == 3 for q in A.ands); print(f"{b:11s}{k:14s} FA {f:5d}  AND {sum(len(q) == 2 for q in A.ands):6d}  FA inputs through an inverter {len(A.inv):5d}  tree arrival {getattr(A, 'tat', 0):.0f}", check(b, A), getattr(A, "fit", ""), flush=True)


def gen(B, extra):
    """ONLY=m_sk,m_bk,... restricts the variants; one job list per circuit, so circuits can be generated in parallel"""
    out = []; only = os.environ.get("ONLY", ",".join(V) + ",x").split(",")
    for b in B:
        if b in s.AB:
            info(b, "s28 (Dadda)", build(b, "sklansky", "s28"))
            for k, (kind, tree) in V.items():
                if k not in only: continue
                A = build(b, kind, tree); info(b, k, A); T = verilog(b, A)
                for m, e in s.AREA.items(): d = s.config(b, f"{k}_{m}", e); open(f"{d}/top.v", "w").write(T); out += [f"route26 {b}/{k}_{m} {q}" for q in r.SEEDS]
        if "x" in only and (b in s.AB or b in extra):
            for k, u in (("x", True), ("x0", False)):
                A = extract(f"{g.R}/benchmarks/{b}.aig", u); info(b, k, A); T = verilog(b, A)
                d = s.config(b, f"{k}_area", s.AREA["area"]); open(f"{d}/top.v", "w").write(T); out += [f"route26 {b}/{k}_area {q}" for q in r.SEEDS]
    os.makedirs(O, exist_ok=True); open(f"{x.D}/prjobs_s29_{"_".join(B)}.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs")


NAME = {"rtl_area": "ORFS from RTL, best setting", "f_sklansky": "s28: Dadda tree, an inverter after every output", "f_brentkung": "s28, Brent-Kung adder", "d_sk": "same tree, inverters removed", "t_sk": "order of arrival (fixed delays), inverters removed", "t_bk": "t_sk with Brent-Kung",
        "m_sk": "order of arrival (delay tables), polarity for time", "m_bk": "m_sk with Brent-Kung", "n_sk": "m_sk, inverters removed where there is slack", "p_fit": "m tree, adder by arrival, any depth", "p_cap1": "m tree, adder by arrival, one level more than Sklansky", "p_cap2": "m tree, adder by arrival, two levels more",
        "x0": "EPFL netlist, no full adders given", "x": "EPFL netlist, full adders found automatically"}


def report():
    per = s.load(f"{x.D}/period.json"); rows = []; md = ["# Trees of full-adder cells, routed", "", "Mean over P&R seeds 0, 2, 3; all of ORFS on every row, clock as in s28. spd / area: ABC_AREA=0 / 1. Cells of seed 0. Fastest first."]
    for b in ("voter", "square", "multiplier"):
        q = []
        for k in NAME:
            for m in ("",) if k == "rtl_area" else ("_spd", "_area"):
                v = x.logs(b, k + m)
                if not v: continue
                c = open(f"{x.D}/work/results/asap7/{b}/{k + m}_seed0/6_final.v").read(); n = [len(re.findall(rf"^\s*(?:{p})", c, re.M)) for p in ("FAx1", "INVx", "BUFx|HB")]; assert len(v) == 3
                q.append((st.mean(per[b] - j["finish__timing__setup__ws"] for j in v), k + m, st.mean(j["finish__design__instance__area__stdcell"] for j in v), st.stdev(per[b] - j["finish__timing__setup__ws"] for j in v), *n))
        q.sort(); ref = next(z for z in q if z[1] == "f_sklansky_area"); rows += [(b, k, f"{d:.2f}", f"{sd:.2f}", f"{ar:.2f}", *n) for d, k, ar, sd, *n in q]
        md += ["", f"## {b}", "", "| variant | what | delay (ps) | sd | area | FA | inverters | buffers | delay vs s28 best | area |", "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        md += [f"| {k} | {NAME.get(k) or NAME[k.rsplit('_', 1)[0]]} | {d:.0f} | {sd:.0f} | {ar:.0f} | {n[0]} | {n[1]} | {n[2]} | {(d / ref[0] - 1) * 100:+.1f}% | {(ar / ref[2] - 1) * 100:+.1f}% |" for d, k, ar, sd, *n in q]
    os.makedirs(O, exist_ok=True); open(f"{O}/routed.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/routed.csv", "w") as f: w = csv.writer(f); w.writerow("circuit variant route_delay sd route_area full_adders inverters buffers".split()); w.writerows(rows)


def final_check(B):
    """final netlists against the benchmark (cec, else 262,144 random vectors) -> results_s29/check_<circuit>.csv"""
    for b in B:
        K = sorted(p for p in os.listdir(f"{x.D}/work/results/asap7/{b}") if re.match(r"(d_sk|t_sk|t_bk|m_sk|m_bk|n_sk|p_fit|p_cap\d|x0?)_(spd|area)_seed", p))
        with s.ThreadPoolExecutor(3) as ex: R = list(ex.map(s.same, [(b, k) for k in K]))
        open(f"{O}/check_{b}.csv", "w").write("circuit,netlist,result\n" + "".join(",".join(q) + "\n" for q in R)); [print(*q) for q in R]


if __name__ == "__main__":
    if sys.argv[1] == "gen": gen(sys.argv[2:] or ["voter", "square", "multiplier"], ())
    elif sys.argv[1] == "find":
        for b in sys.argv[2:]: A = extract(f"{g.R}/benchmarks/{b}.aig"); info(b, "extracted", A)
    elif sys.argv[1] == "report": report()
    elif sys.argv[1] == "check": final_check(sys.argv[2:] or ["voter", "square", "multiplier"])
