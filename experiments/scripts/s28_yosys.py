#!/usr/bin/env python3
"""Does the textbook gain survive against a synthesis tool that starts from RTL (rtl/*.v, `a * b` and so on)?
  gen     Yosys, every adder choice, with and without Booth -> cmp28/<rtl>/<choice>.aig, checked against the benchmark
  est, table   the four mappings and sizing set 50 of s24 on each -> results_s28/yosys.{csv,md}
  jobs    route26/<circuit>/{ys,...}: lowest estimate through our back end; orfs_rtl, orfs_swap: the whole ORFS flow from RTL
  area, fa     textbook circuits as Verilog through the whole ORFS flow, without / with full-adder cells; area_report
  check   final netlists against the benchmark; report  -> results_s28/routed.{csv,md}"""
import csv, glob, json, math, os, random, re, statistics as st, subprocess, sys
os.environ["SIZING"] = "3"
from concurrent.futures import ThreadPoolExecutor
import s20_compare as p, s21_represent as g, s23_route as r, s24_arith as a, s26_route as x
D, O = f"{g.E}/cmp28", f"{g.E}/results_s28"; load = r.load
RTL = {"adder": "adder", "max": "max", "max_onehot": "max", "priority": "priority", "square": "square", "multiplier": "multiplier", "voter": "voter"}
SHARE = subprocess.run(["yosys-config", "--datdir"], capture_output=True, text=True).stdout.strip()
LCU = {"brentkung": "", "koggestone": f"-extra-map {SHARE}/choices/kogge-stone.v", "hancarlson": f"-extra-map {SHARE}/choices/han-carlson.v", "sklansky": f"-extra-map {SHARE}/choices/sklansky.v"}
KIND = {k: (v, "") for k, v in LCU.items()} | {k + "-booth": (v, "-booth") for k, v in LCU.items()}
kinds = lambda t: ["brentkung"] if t == "priority" else [k for k in KIND if "booth" not in k or t in ("square", "multiplier")]
a.D, a.Z = D, "-z"; MAP = ("dch", "map", "emo2", "f8")


def gen(q):
    t, k = q; b = RTL[t]; f = f"{D}/{t}/{k}.aig"; os.makedirs(f"{D}/{t}", exist_ok=True); m, bo = KIND[k]
    o = g.sh(["yosys", "-p", f"read_verilog {g.E}/rtl/{t}.v; synth -flatten -top top -noabc {bo} {m}; aigmap; opt_clean -purge; write_aiger {f}"], 900)
    n, y, z = a.read(f"{g.R}/benchmarks/{b}.aig"); n2, y2, z2 = a.read(f); assert (n, len(y)) == (n2, len(y2)), (t, k, n2, len(y2)); w = 4096; R = random.Random(t + k); bad = 0
    for i in range(6):
        v = [R.getrandbits(w) for _ in range(n)]
        for _ in range(i // 2): v = [c & R.getrandbits(w) for c in v] if i % 2 else [c | R.getrandbits(w) for c in v]
        if i == 5 and n in (256, 512): v = [v[j % 128] ^ (v[j] & R.getrandbits(w) & R.getrandbits(w) & R.getrandbits(w)) for j in range(n)]
        bad += sum(c != d for c, d in zip(a.simulate(n, y, z, v, w), a.simulate(n, y2, z2, v, w)))
    c = g.sh([g.ABC, "-c", f"&r {f}; &cec {g.R}/benchmarks/{b}.aig"], 60); lev = [0] * (n2 + 1)
    for c0, c1 in z2: lev.append(max(lev[c0 >> 1], lev[c1 >> 1]) + 1)
    return t, k, len(z2), max(lev), f"simulation {'ok' if not bad else 'BAD ' + str(bad)}", "proved" if "Networks are equivalent" in c else "NOT EQUIVALENT" if "NOT EQUIVALENT" in c.upper() else "open"


def sta(t, k, m): return load(f"{D}/{t}/{k}-{m}-z/sta.json")["sized"]


def best(t):
    """(delay, area, choice, mapping) with the lowest estimate for one RTL file"""
    return min((*sta(t, k, m), k, m) for k in kinds(t) for m in MAP if os.path.exists(f"{D}/{t}/{k}-{m}-z/sta.json"))


def table():
    os.makedirs(O, exist_ok=True); md = ["# Yosys architectures through our mapping and sizing (estimate, ps, no wires; area in brackets)", "", "| RTL | best Yosys choice | best textbook (s24) | best of 4 recipes, better sizing | Yosys, all adder choices (best mapping each) |", "|---" * 5 + "|"]; R = []
    for t, b in RTL.items():
        q = best(t); N = x.nets(b); f = json.load(open(os.path.dirname(N["text"][0]) + "/sta.json"))["sized"]; by = {k: min(sta(t, k, m) for m in MAP) for k in kinds(t)}
        R += [(t, k, m, *sta(t, k, m)) for k in kinds(t) for m in MAP]
        md.append(f"| {t} | {q[0]:.0f} ({q[1]:.0f}) {q[2]}, `{q[3]}` | {f[0]:.0f} ({f[1]:.0f}) | {N['r4z'][1]:.0f} | " + ", ".join(f"{k} {v[0]:.0f}" for k, v in by.items()) + " |")
    open(f"{O}/yosys.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/yosys.csv", "w") as f: w = csv.writer(f); w.writerow("rtl choice mapping sized_delay sized_area".split()); w.writerows(R)


FLOW = {"rtl": "", "swap": "export SWAP_ARITH_OPERATORS = 1\nexport OPENROAD_HIERARCHICAL = 1\n", "booth": "export SYNTH_ARGS = -booth\n"}
var = lambda t, k: k + ("_1h" if t == "max_onehot" else "")


def config(b, k, extra=None):
    d = f"{x.D}/{b}/{k}"; ref = f"{x.D}/{b}/text"; os.makedirs(d, exist_ok=True); open(f"{d}/top.sdc", "w").write(open(f"{ref}/top.sdc").read())
    c = open(f"{ref}/config.mk").read().replace(f"/{b}/text/", f"/{b}/{k}/").replace("FLOW_VARIANT = text", f"FLOW_VARIANT = {k}")
    if extra is not None: c = re.sub(r"export SYNTH_NETLIST_FILES.*\n", "", c).replace("netlist.v", "top.v") + extra
    open(f"{d}/config.mk", "w").write(c); return d


def jobs(part, B):
    """native: the ORFS flow from RTL (default; operator swapping; Booth). ys: lowest estimate of Yosys + our back end. Clock of s26"""
    out = []
    for t in B:
        b = RTL[t]
        if part == "native":
            for f, e in FLOW.items():
                if f == "booth" and b not in ("square", "multiplier"): continue
                d = config(b, var(t, f), e); open(f"{d}/top.v", "w").write(open(f"{g.E}/rtl/{t}.v").read()); out += [f"route26 {b}/{var(t, f)} {s}" for s in r.SEEDS]
        elif part == "adders":                               # every adder choice of Yosys, best mapping by estimate, as the textbook side had
            for k in kinds(t):
                m = min(MAP, key=lambda m: sta(t, k, m)); d = config(b, f"y_{k}"); p.normalize(f"{D}/{t}/{k}-{m}-z/sized.v", f"{d}/netlist.v"); out += [f"route26 {b}/y_{k} {s}" for s in r.SEEDS]
        else: q = best(t); d = config(b, var(t, "ys")); p.normalize(f"{D}/{t}/{q[2]}-{q[3]}-z/sized.v", f"{d}/netlist.v"); out += [f"route26 {b}/{var(t, 'ys')} {s}" for s in r.SEEDS]
    open(f"{x.D}/prjobs_{part}.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs")


def same(t):
    """final routed netlist of the ORFS runs (operators may be swapped during P&R), or the netlist given to P&R, against the benchmark"""
    b, k = t; f = f"{x.D}/{b}/{k}/cec.aig"
    if "_seed" in k:
        d = f"{x.D}/work/results/asap7/{b}/{k}"; f = f"{d}/final.aig"
        if not os.path.exists(f): g.sh(["yosys", "-p", f"read_verilog {g.E}/rtl/{b}.v; rename top rtl; read_liberty -ignore_miss_func {g.LIB}; read_verilog {d}/6_final.v; hierarchy -top top; delete t:TAPCELL* t:FILLER* t:DECAP*; proc; flatten; aigmap; opt_clean -purge; write_aiger {f}"], 300)
    else: r.D = x.D; r.check((b, k))                          # (the RTL is read first only to fix the port order: P&R writes ports in another one)
    q = g.sh([g.ABC, "-c", f"&r {f}; &cec {g.R}/benchmarks/{b}.aig"], 45)
    if "Networks are equivalent" in q: return b, k, "proved"
    if "NOT EQUIVALENT" in q.upper(): return b, k, "BAD"
    n, y, z = a.read(f"{g.R}/benchmarks/{b}.aig"); n2, y2, z2 = a.read(f); assert (n, len(y)) == (n2, len(y2)); w = 1 << 15; R = random.Random(b + k); bad = 0
    for i in range(8):
        v = [R.getrandbits(w) for _ in range(n)]
        for _ in range(i // 2): v = [c & R.getrandbits(w) for c in v] if i % 2 else [c | R.getrandbits(w) for c in v]
        bad += sum(c != d for c, d in zip(a.simulate(n, y, z, v, w), a.simulate(n, y2, z2, v, w)))
    return b, k, "BAD" if bad else f"no difference in {8 * w} vectors"


def report():
    per = load(f"{x.D}/period.json"); C = ["adder", "max", "priority", "square", "voter", "multiplier"]; rows = []
    M = [("r4", "EPFL netlist, best of 4 recipes"), ("text", "textbook, lowest estimate"), ("sk", "textbook, Sklansky inside"), ("rtl", "ORFS from RTL, default"), ("booth", "ORFS from RTL, Booth"), ("swap", "ORFS from RTL, operator swapping"), ("rtl_area", "ORFS from RTL, area mode"), ("ys", "Yosys architecture, our mapping and sizing"),
         ("rtl_1h", "ORFS default, all pairs compared at once in RTL"), ("swap_1h", "ORFS swapping, all pairs in RTL"), ("rtl_1h_area", "ORFS area mode, all pairs in RTL"), ("ys_1h", "Yosys + ours, all pairs in RTL")]
    SK = {"adder": "v_sklansky-dch", "square": "v_sklansky-map", "voter": "v_sklansky-dch", "multiplier": "v_sklansky-map"}; T = {}
    for b in C:
        for k, _ in M:
            j = SK.get(b) if k == "sk" else k
            v = x.logs(b, j) if j else []
            if v: T[b, k] = st.mean(per[b] - q["finish__timing__setup__ws"] for q in v), st.mean(q["finish__design__instance__area__stdcell"] for q in v), len(v); rows.append((b, j, len(v), f"{T[b, k][0]:.2f}", f"{T[b, k][1]:.2f}"))
    cell = lambda b, k: "–" if (b, k) not in T else f"{T[b, k][0]:.0f} ({T[b, k][1]:.0f})" + ("" if T[b, k][2] == 3 else f" [{T[b, k][2]}]")
    md = ["# Routed delay in ps (cell area), mean over P&R seeds 0, 2, 3; same clock, floorplan and router", "", "| flow | " + " | ".join(f"{b} ({per[b]:.0f})" for b in C) + " |", "|---" * (len(C) + 1) + "|"] + [f"| {n} | " + " | ".join(cell(b, k) for b in C) + " |" for k, n in M]
    F = sorted(glob.glob(f"{D}/check_*.csv")); os.makedirs(O, exist_ok=True); open(f"{O}/check.csv", "w").write("circuit,netlist,result\n" + "".join(sorted({l for f in F for l in open(f)})))
    q = [(k, x.logs("adder", f"y_{k}")) for k in kinds("adder")]; q = [(k, v) for k, v in q if v]
    if q: md += ["", "Adder, every Yosys choice through our mapping and sizing: " + ", ".join(f"{k} {st.mean(per['adder'] - z['finish__timing__setup__ws'] for z in v):.0f} ({st.mean(z['finish__design__instance__area__stdcell'] for z in v):.0f})" for k, v in q) + "."]; rows += [("adder", f"y_{k}", len(v), f"{st.mean(per['adder'] - z['finish__timing__setup__ws'] for z in v):.2f}", f"{st.mean(z['finish__design__instance__area__stdcell'] for z in v):.2f}") for k, v in q]
    os.makedirs(O, exist_ok=True); open(f"{O}/routed.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/routed.csv", "w") as f: w = csv.writer(f); w.writerow("circuit method seeds route_delay route_area".split()); w.writerows(rows)


AREA = {"spd": "", "area": "export ABC_AREA = 1\n"}; AB = ("square", "voter", "multiplier"); ARCH = ("sklansky", "brentkung")


def verilog(t, aig):
    """the AND/NOT netlist of a textbook architecture with the ports of rtl/<t>.v, so that ORFS synthesises it like any RTL"""
    n, y, z = a.read(aig) if isinstance(aig, str) else (aig.n, aig.outs, aig.ands); h = re.search(r"module top\(.*?\);", open(f"{g.E}/rtl/{t}.v").read(), re.S)[0]; I, O_, cur = [], [], None
    for q in h[len("module top("):-2].split(","):
        m = re.match(r"\s*(?:(input|output)\s*(?:\[(\d+):0\])?\s*)?(\w+)\s*$", q)
        if m[1]: cur = (I if m[1] == "input" else O_, m[2])
        cur[0].extend([m[3]] if cur[1] is None else [f"{m[3]}[{i}]" for i in range(int(cur[1]) + 1)])
    assert (len(I), len(O_)) == (n, len(y)); N = ["1'b0"] + I + [f"n{i}" for i in range(len(z))]; lit = lambda l: "~" * (l & 1) + N[l >> 1]
    body = lambda i, q: f"wire n{i} = {lit(q[0])} & {lit(q[1])};\n" if len(q) == 2 else f"wire s{i}, c{i}, n{i} = ~s{i}, n{i + 1} = ~c{i}; FAx1_ASAP7_75t_R u{i} (.A({lit(q[0])}), .B({lit(q[1])}), .CI({lit(q[2])}), .SN(s{i}), .CON(c{i}));\n" if len(q) == 3 else ""
    return h + "\n" + "".join(body(i, q) for i, q in enumerate(z)) + "".join(f"assign {o} = {lit(l)};\n" for o, l in zip(O_, y)) + "endmodule\n"


class FaAig(a.Aig):
    """keeps the full adders of the textbook trees as the full-adder cell of ASAP7, which is what ORFS maps them to when it synthesises `a * b`"""
    def FA(s, x, y, z): s.ands += [(x, y, z), ()]; l = max(s.lev[q >> 1] for q in (x, y, z)); s.lev += [l + 4, l + 3]; i = s.n + len(s.ands); return 2 * (i - 1), 2 * i


def fa_jobs(B):
    """f_<architecture>_<mode>: as e_*, with full-adder cells"""
    out, old = [], a.Aig
    for b in B:
        for k in ARCH:
            a.Aig = FaAig; A = a.GEN[b][k](); a.Aig = old
            for m, e in AREA.items(): d = config(b, f"f_{k}_{m}", e); open(f"{d}/top.v", "w").write(verilog(b, A)); out += [f"route26 {b}/f_{k}_{m} {s}" for s in r.SEEDS]
    out.sort(key=lambda q: "brentkung" in q); open(f"{x.D}/prjobs_fa.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs")


def area_jobs(T):
    """same back end on both sides (all of ORFS), normal and area mode: e_<architecture>_<mode> = textbook (three large circuits only), rtl_area = RTL"""
    out = []
    for t in T:
        b = RTL[t]; L = [(f"e_{k}_{m}", verilog(b, f"{g.E}/cmp24/{b}/{k}.aig"), e) for k in ARCH for m, e in AREA.items()] if b in AB else []
        L.append((var(t, "rtl") + "_area", open(f"{g.E}/rtl/{t}.v").read(), AREA["area"]))
        for k, v, e in L: d = config(b, k, e); open(f"{d}/top.v", "w").write(v); out += [f"route26 {b}/{k} {s}" for s in r.SEEDS]
    open(f"{x.D}/prjobs_area.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs")


def area_report():
    """every ORFS result of the large circuits, textbook with (f_) and without (e_) full-adder cells and RTL -> results_s28/area.{csv,md}"""
    per = load(f"{x.D}/period.json"); rows = []; md = ["# Same tool flow (ORFS) on both sides: textbook architecture against RTL", "", "Mean over P&R seeds 0, 2, 3. FA = full-adder cells in the final netlist (seed 0). Fastest first."]
    for b in AB:
        q = []
        for k in [f"{u}_{c}_{m}" for u in "fe" for c in ARCH for m in AREA] + ["rtl", "rtl_area", "booth", "swap"]:
            v = x.logs(b, k); n = f"{x.D}/work/results/asap7/{b}/{k}_seed0/6_final.v"
            if v: q.append((k, st.mean(per[b] - j["finish__timing__setup__ws"] for j in v), st.mean(j["finish__design__instance__area__stdcell"] for j in v), len(v), len(re.findall(r"^\s*FAx1", open(n).read(), re.M))))
        q.sort(key=lambda z: z[1]); R = [z for z in q if z[0][:2] not in ("f_", "e_")]; ref = R[0]
        md += ["", f"## {b}", "", f"| netlist | delay (ps) | area | FA | delay vs {ref[0]} | area vs {ref[0]} |", "|---|---:|---:|---:|---:|---:|"] + [f"| {k} | {d:.0f} | {s_:.0f} | {fa} | {(d / ref[1] - 1) * 100:+.1f}% | {(s_ / ref[2] - 1) * 100:+.1f}% |" for k, d, s_, _, fa in q]
        rows += [(b, k, n, f"{d:.2f}", f"{s_:.2f}", fa) for k, d, s_, n, fa in q]
    open(f"{O}/area.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/area.csv", "w") as f: w = csv.writer(f); w.writerow("circuit netlist seeds route_delay route_area full_adders".split()); w.writerows(rows)


if __name__ == "__main__":
    B = [z for z in sys.argv[2:] if z in RTL] or list(RTL); T = [(t, k) for t in B for k in kinds(t)]
    if sys.argv[1] == "gen":
        with ThreadPoolExecutor(8) as ex:
            for q in ex.map(gen, T): print(*q, flush=True)
    elif sys.argv[1] == "est":
        with ThreadPoolExecutor(int(os.environ.get("JOBS", 9))) as ex: list(ex.map(a.est, [(t, k, m) for t, k in T for m in MAP if not os.path.exists(f"{D}/{t}/{k}-{m}-z/sta.json")]))
    elif sys.argv[1] == "table": table()
    elif sys.argv[1] == "area": area_jobs(B)
    elif sys.argv[1] == "area_report": area_report()
    elif sys.argv[1] == "fa": fa_jobs([b for b in B if b in AB])
    elif sys.argv[1] == "jobs": jobs(sys.argv[2], B)          # jobs native | ys | adders [rtl...]
    elif sys.argv[1] == "report": report()
    elif sys.argv[1] == "check":                             # needs route26/work/results/asap7/*/*/6_final.v
        L = sorted({(p.split("/")[-3], p.split("/")[-2]) for p in glob.glob(f"{x.D}/work/results/asap7/*/*/6_final.v")} | {(b, k) for b in set(RTL.values()) for k in ("ys", "ys_1h", *(f"y_{c}" for c in LCU)) if os.path.isdir(f"{x.D}/{b}/{k}")})
        for b in sorted({q[0] for q in L if not sys.argv[2:] or q[0] in sys.argv[2:]}):             # one file per circuit, so circuits can be checked in parallel
            with ThreadPoolExecutor(int(os.environ.get("JOBS", 8))) as ex: R = list(ex.map(same, [q for q in L if q[0] == b]))
            open(f"{D}/check_{b}.csv", "w").write("".join(",".join(q) + "\n" for q in R)); [print(*q, flush=True) for q in R]
