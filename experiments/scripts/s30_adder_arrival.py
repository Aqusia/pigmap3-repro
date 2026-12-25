#!/usr/bin/env python3
"""Does it help to tell the mapper when the bits reach the final adder?  ABC's map ignores input arrival times; mockturtle's emap takes them.
Same tree as m_* of s29, same adder structure, the final adder mapped by emap and written as cells (the rest is still synthesised by ORFS):
  a_<structure>   emap gets the arrival times of the tree        z_<structure>   emap gets none (all bits at 0), the control
  gen [circuit...]     write route26/<circuit>/<variant>_area/top.v after simulation, and the job list
  check [circuit...]   final netlists after P&R;   report  -> results_s29/adder_arrival.{csv,md}"""
import csv, os, re, statistics as st, subprocess, sys, tempfile
import s29_fulladder as f
a, g, x, r, s, O = f.a, f.g, f.x, f.r, f.s, f.O; KIND = {"sk": "sklansky", "cap1": "cap1", "fit": "fit"}; B = ("voter", "square", "multiplier")


def split(A):
    """the final adder as a circuit of its own: (its AIG, nodes of the tree that feed it, outputs of the whole circuit that it makes)"""
    c = A.n + 1 + A.cut; todo = [o >> 1 for o in A.outs if o >> 1 >= c]; need = set()
    while todo:
        d = todo.pop()
        if d >= c and d not in need: need.add(d); q = A.ands[d - A.n - 1]; assert len(q) == 2; todo += [l >> 1 for l in q]
    I = sorted({l >> 1 for d in need for l in A.ands[d - A.n - 1] if 0 < l >> 1 < c}); N = a.Aig(len(I)); m = {0: 0} | {d: 2 * (i + 1) for i, d in enumerate(I)}
    for d in sorted(need): p, q = A.ands[d - A.n - 1]; m[d] = N.AND(m[p >> 1] ^ (p & 1), m[q >> 1] ^ (q & 1))
    P = sorted({o for o in A.outs if o >> 1 >= c}); N.outs = [m[o >> 1] ^ (o & 1) for o in P]; return N, I, P


def emap(N, times):
    with tempfile.TemporaryDirectory() as d:
        N.write(f"{d}/a.aig"); open(f"{d}/t", "w").write(" ".join(f"{t:.2f}" for t in times)); o = g.sh([g.TOOL, "emap", f"{d}/a.aig", f"{d}/o.v", g.GEN, f"{d}/t"]); v = open(f"{d}/o.v").read()
        q = g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read -m {d}/o.v; strash; write_aiger {d}/b.aig; cec -n {d}/b.aig {d}/a.aig"]); assert "are equivalent" in q, q
    return v, float(re.search(r"delay=([\d.]+)", o)[1])


def verilog(b, A, N, I, P, v):
    """top.v of the whole circuit: tree and partial products as before, the adder as cells"""
    k = A.n + 1 + A.cut; T = f.Net(A.n); T.ands = A.ands[:A.cut]; T.outs = [o if o >> 1 < k else 0 for o in A.outs]; t = f.verilog(b, T); L = re.findall(r"assign (\S+) = .*?;\n", t); t = t[:t.index("assign " + L[0] + " =")]
    pi = re.search(r"module top\((.*?)\);", t, re.S)[1]; names = []; cur = None
    for q in pi.split(","):
        m = re.match(r"\s*(?:(input|output)\s*(?:\[(\d+):0\])?\s*)?(\w+)\s*$", q)
        if m[1]: cur = m[1], m[2]
        if cur[0] == "input": names += [m[3]] if cur[1] is None else [f"{m[3]}[{i}]" for i in range(int(cur[1]) + 1)]
    N_ = ["1'b0"] + names + [f"n{i}" for i in range(A.cut)]; lit = lambda l: "~" * (l & 1) + N_[l >> 1]
    cells = re.findall(r"^\s*(\w+_ASAP7\w*)\s+(g\d+)\((.*?)\);", v, re.M); const = re.findall(r"^\s*assign\s+(\w+)\s*=\s*(.+?);", v, re.M)
    w = lambda e: re.sub(r"\bx(\d+)\b", lambda m: N_[I[int(m[1])]], re.sub(r"\bn(\d+)\b", r"q\1", re.sub(r"\by(\d+)\b", r"o\1", e)))
    out = "".join(f"wire o{i};\n" for i in range(len(P))) + "".join(f"wire q{n};\n" for n in sorted({n for c in cells for n in re.findall(r"\((n\d+)\)", c[2])})).replace("wire qn", "wire q")
    out += "".join(f"{c} fa_{n} ({w(p)});\n" for c, n, p in cells) + "".join(f"assign {w(l)} = {w(e)};\n" for l, e in const); at = {o: f"o{i}" for i, o in enumerate(P)}
    return t + out + "".join(f"assign {n} = {at[o] if o in at else lit(o)};\n" for n, o in zip(L, A.outs)) + "endmodule\n", len(cells)


def same(b, F):
    """the written Verilog against the benchmark: 6 x 4,096 random vectors"""
    with tempfile.TemporaryDirectory() as d:
        g.sh(["yosys", "-p", f"read_verilog {g.E}/rtl/{b}.v; rename top rtl; read_liberty -ignore_miss_func {g.LIB}; read_verilog {F}; hierarchy -top top; proc; flatten; aigmap; opt_clean -purge; write_aiger {d}/a.aig"], 300); n, y, z = a.read(f"{g.R}/benchmarks/{b}.aig"); n2, y2, z2 = a.read(f"{d}/a.aig")
    import random; R = random.Random(b); w = 4096; bad = 0; assert (n, len(y)) == (n2, len(y2))
    for i in range(6):
        v = [R.getrandbits(w) for _ in range(n)]
        for _ in range(i // 2): v = [c & R.getrandbits(w) for c in v] if i % 2 else [c | R.getrandbits(w) for c in v]
        bad += sum(c != e for c, e in zip(a.simulate(n, y, z, v, w), a.simulate(n2, y2, z2, v, w)))
    return "ok" if not bad else f"BAD {bad}"


def gen(C):
    out = []
    for b in C:
        for k, kind in KIND.items():
            A = f.build(b, kind, "m"); N, I, P = split(A); T = [A.at[d][0][0] if d > A.n else 0. for d in I]
            for m, t in (("a", T), ("z", [0.] * len(I))):
                v, e = emap(N, t); d = s.config(b, f"{m}_{k}_area", s.AREA["area"]); q, n = verilog(b, A, N, I, P, v); open(f"{d}/top.v", "w").write(q)
                print(f"{b:11s}{m}_{k:5s} adder inputs {len(I)}, arrive {min(T):.0f}..{max(T):.0f} ps; {n} cells, estimate {e:.0f}; simulation {same(b, f'{d}/top.v')}", flush=True); out += [f"route26 {b}/{m}_{k}_area {q}" for q in r.SEEDS]
    open(f"{x.D}/prjobs_s30_{'_'.join(C)}.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs")


def report():
    per = s.load(f"{x.D}/period.json"); rows = []; pair = []; W = {"sk": "Sklansky", "cap1": "by arrival, one level more", "fit": "by arrival, any depth"}; OLD = {"sk": "m_sk", "cap1": "p_cap1", "fit": "p_fit"}
    md = ["# Final adder mapped with and without the arrival times of its inputs, routed", "", "Mean over P&R seeds 0, 2, 3, same tree and same adder structure in a row, area mode. Delay in ps (standard deviation), cell area below.", "", "| circuit | adder structure | ORFS maps it (report 9) | emap, no arrival times | emap, arrival times | arrival vs none |", "|---|---|---:|---:|---:|---:|"]
    for b in B:
        for k in KIND:
            c = []
            for v in (OLD[k], "z_" + k, "a_" + k):
                L = x.logs(b, v + "_area"); assert len(L) == 3, (b, v, len(L)); d = [per[b] - j["finish__timing__setup__ws"] for j in L]; q = st.mean(j["finish__design__instance__area__stdcell"] for j in L); c.append((st.mean(d), st.stdev(d), q)); rows.append((b, v + "_area", *(f"{e:.2f}" for e in c[-1])))
            pair += [u / v - 1 for u, v in zip(*[[per[b] - j["finish__timing__setup__ws"] for j in x.logs(b, f"{m}_{k}_area")] for m in "az"])]
            md.append(f"| {b} | {W[k]} | " + " | ".join(f"{d:.0f} ({e:.0f}), {q:.0f}" for d, e, q in c) + f" | {(c[2][0] / c[1][0] - 1) * 100:+.1f}% |")
    md += ["", f"Arrival times against none, over all {len(pair)} pairs (same circuit, structure and seed): {st.mean(pair) * 100:+.1f}% on average (standard error {st.stdev(pair) / len(pair) ** .5 * 100:.1f}%), faster in {sum(q < 0 for q in pair)}."]
    open(f"{O}/adder_arrival.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/adder_arrival.csv", "w") as h: w = csv.writer(h); w.writerow("circuit variant route_delay sd route_area".split()); w.writerows(rows)


def check(C):
    for b in C:
        K = sorted(p for p in os.listdir(f"{x.D}/work/results/asap7/{b}") if re.match(r"[az]_(sk|cap1|fit)_area_seed", p))
        with s.ThreadPoolExecutor(3) as ex: R = list(ex.map(s.same, [(b, k) for k in K]))
        open(f"{O}/check_arrival_{b}.csv", "w").write("circuit,netlist,result\n" + "".join(",".join(q) + "\n" for q in R)); [print(*q) for q in R]


if __name__ == "__main__": report() if sys.argv[1] == "report" else {"gen": gen, "check": check}[sys.argv[1]](sys.argv[2:] or list(B))
