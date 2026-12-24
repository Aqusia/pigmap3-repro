#!/usr/bin/env python3
"""PigMap3 (released, as in the paper, and with single-cell moves) against public code and ABC recipes.

Same input AIG, same library, every netlist checked with `cec`, every netlist through the same P&R.
  fix8    write the AIGs restructured by the fixed 8 steps -> cmp/fix8/<circuit>.aig
          then place each with scripts/place.sh (repo root)  -> cmp/fix8/<circuit>/bench/<circuit>.def
  map     map every circuit with every method            -> cmp/<circuit>/<method>/netlist.v, sta.json
  jobs    write the OpenROAD-flow-scripts jobs            -> cmp/<circuit>/<method>/{config.mk,top.sdc}, cmp/prjobs.lst
          then, with podman or docker: scripts/podrun.sh bash -c "xargs -P 8 -L 1 bash /work/scripts/pr_seed.sh < /work/cmp/prjobs.lst"
  report  collect cmp/work/logs/asap7/...                 -> results_s20/summary.md, results.csv
Environment: IMAP=repo root with build/ and lib_asap7/ ; LEVELSYN=its abc/abc (github.com/zhoujy22/PhysicalAwareSynthesis);
CRISTAL=folder with the <circuit>.v files of run_cristal.sh; JOBS=parallel runs.
"""
import csv, json, math, os, re, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
E = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.environ.get("IMAP", os.path.dirname(E)); C = f"{E}/cmp"
sys.path.insert(0, f"{E}/scripts")
ABC, GEN, LIB = f"{R}/build/lib/abc/abc", f"{R}/lib_asap7/asap7_ff.genlib", f"{R}/lib_asap7/asap7_ff.lib"
LEV, CRI = os.environ.get("LEVELSYN", ""), os.environ.get("CRISTAL", "")
BENCH = ["ctrl", "int2float", "router", "cavlc", "dec", "priority", "i2c", "adder", "max"]
SEEDS = [0, 2, 3]
R1 = "if -g -K 6; strash; if -x -K 6; strash; refactor; refactor -z; balance; rewrite; rewrite -z; balance"
FIX8 = f"{R1}; {R1}; strash"
SIZE = "topo; buffer -p; topo; upsize; dnsize"
ABC_M = {"abc_map": "strash; map", "abc_dch": "strash; dch; map",
         "abc_emo": "; ".join(["st; if -g -K 6 -C 8; st; dch; map"] * 4), "abc_fix8": f"strash; {FIX8}; dch; map"}
PM = {"pm_released": "--flow released", "pm_nosearch": "-n 0", "pm_mcts": "-n 100", "pm_refine": "-n 0 --refine 400"}
LV = {"lev_pfmap": "pfmap", "lev_pwmap": "pwmap"}
S8 = {"fix8_pm_nosearch": "-n 0", "fix8_pm_mcts": "-n 100", "fix8_pm_refine": "-n 0 --refine 400"}   # PigMap3 on the restructured AIG
METHODS = [*ABC_M, *LV, *PM, *S8] + (["cristal"] if CRI else [])
LABEL = {"abc_map": "ABC `map`", "abc_dch": "ABC `dch; map`", "abc_emo": "ABC, E-morphic's baseline (4 × `if -g; dch; map`)",
         "abc_fix8": "ABC, fixed 8 steps, `dch; map`", "lev_pfmap": "LevelSyn `pfmap` (max wire)", "lev_pwmap": "LevelSyn `pwmap` (total wire)",
         "pm_released": "PigMap3 released", "pm_nosearch": "PigMap3 paper flow, no search", "pm_mcts": "PigMap3 paper flow, MCTS",
         "pm_refine": "PigMap3 + single-cell moves", "fix8_pm_nosearch": "8 steps → PigMap3, no search", "fix8_pm_mcts": "8 steps → PigMap3, MCTS",
         "fix8_pm_refine": "8 steps → PigMap3 + single-cell moves", "cristal": "CRISTAL"}


def sh(cmd, log=None, timeout=1500):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout, cwd=R)
    o = re.sub(r"\x1b\[[0-9;]*m", "", p.stdout.decode("utf8", "replace"))
    if log: open(log, "w").write(o)
    return o


def abc(script, exe=ABC, log=None): return sh([exe, "-c", script], log)


def normalize(src, dst):
    """module `top`, ports x<i> / y<i> in declaration order; constant outputs become tie cells"""
    t = open(src).read()
    names = lambda kw: [x.strip() for d in re.findall(rf"\b{kw}\s+([^;]*);", t) for x in d.split(",") if x.strip()]
    ren = {n: f"x{i}" for i, n in enumerate(names("input"))}; ren.update({n: f"y{i}" for i, n in enumerate(names("output"))})
    t = re.sub(r"\bmodule\s+(\\\S+\s|[A-Za-z_][\w$]*)", "module top ", t, count=1)
    t = re.sub(r"(?<![.\w\\])(\\\S+\s|[A-Za-z_][\w$]*\b)", lambda m: ren.get(m[0].strip(), m[0].strip()) + m[0][len(m[0].strip()):], t)
    for bit, cell, pin in (("1", "TIEHIx1_ASAP7_75t_R", "H"), ("0", "TIELOx1_ASAP7_75t_R", "L")):
        t = re.sub(rf"^\s*assign\s+(\w+)\s*=\s*1'b{bit}\s*;", rf"  {cell} tie_\1( .{pin} (\1) );", t, flags=re.M)
        t = re.sub(rf"_const{bit}_(\s+\w+)\(\s*\.z\s*\(", rf"{cell}\1( .{pin} (", t)
    open(dst, "w").write(t)


b_name = lambda f: os.path.basename(f)


def positions(aig, deff, out):
    """Poracle positions keyed by LevelSyn's node names. The k-th AND of the file is DEF instance g<k> and ABC object base+k.
    The BLIF of the same network names most nodes by that number; the fanins of all of them are compared with the AIGER file, so a wrong order cannot pass."""
    from aig2and2v import read_aig
    nin, outs, ands = read_aig(aig)[:3]
    f = out + ".blif"; abc(f"read_aiger {aig}; write_blif {f}", LEV)     # no strash: it renumbers the nodes
    t = open(f).read().replace("\\\n", " ")
    pis = re.search(r"^\.inputs(.*)$", t, re.M)[1].split(); assert len(pis) == nin
    plain = lambda n: re.sub(r"^new_(n\d+)$", r"\1", n); num = lambda n: re.fullmatch(r"n\d+", n)
    rows = [r for r in ([plain(x) for x in l.split()] for l in re.findall(r"^\.names (.*)$", t, re.M)) if len(r) == 3 and num(r[2])]
    def matches(base):
        name = {i + 1: p for i, p in enumerate(pis)}; name.update({nin + 1 + k: f"n{base + k}" for k in range(len(ands))})
        for x, y, o in rows:                          # a node that drives an output carries the output's name in the BLIF
            k = int(o[1:]) - base
            if not 0 <= k < len(ands): return False
            want = {name[ands[k][0] >> 1], name[ands[k][1] >> 1]}
            if any(z not in want for z in (x, y) if num(z) or z in pis): return False
        return True
    base = [q for q in range(nin + len(outs) - 1, nin + len(outs) + 5) if matches(q)]
    assert len(base) == 1 and len(rows) > len(ands) / 10, (b_name(aig), base, len(rows), len(ands)); base = base[0]
    d = open(deff).read()
    comp = {m[1]: (int(m[2]), int(m[3])) for m in re.finditer(r"- (g\d+) \S+ \+ PLACED \( (-?\d+) (-?\d+) \)", d)}
    pins = {m[1]: (int(m[2]), int(m[3])) for m in re.finditer(r"- (x\d+) \+ NET.*?PLACED \( (-?\d+) (-?\d+) \)", d, re.S)}
    pos = {p: pins[f"x{i}"] for i, p in enumerate(pis)}
    pos.update({f"n{base + k}": comp[f"g{k}"] for k in range(len(ands))})
    json.dump({k: [max(0, x) / 1000, max(0, y) / 1000] for k, (x, y) in pos.items()}, open(out, "w"))
    return len(pos)


def one(t):
    b, m = t; d = f"{C}/{b}/{m}"; os.makedirs(d, exist_ok=True)
    if os.path.exists(f"{d}/sta.json"): return b, m, "exists"
    aig = f"{E}/bench/{b}.aig"; raw = f"{d}/raw.v"
    if m in ABC_M: abc(f"read_genlib {GEN}; read_aiger {aig}; {ABC_M[m]}; topo; write_verilog {raw}", log=f"{d}/map.log")
    elif m in LV:
        n = positions(aig, f"{E}/bench/{b}.def", f"{d}/pos.json")
        o = abc(f"read_genlib {GEN}; read_aiger {aig}; read_physical -v {d}/pos.json; {LV[m]}; topo; write_verilog {raw}", LEV, f"{d}/map.log")
        got = o.count("Set coordinates for"); assert n - got <= 1, (b, m, n, got)   # ctrl: one node is not found (it has a constant output)
    elif m == "cristal": raw = f"{CRI}/{b}.v"
    else:
        a, de, opt = (f"{C}/fix8/{b}.aig", f"{C}/fix8/{b}/bench/{b}.def", S8[m]) if m in S8 else (aig, f"{E}/bench/{b}.def", PM[m])
        sh(["sh", f"{R}/scripts/run_imap.sh", a, de, f"{d}/imap", *opt.split()], f"{d}/map.log"); raw = f"{d}/imap/best.v"
    normalize(raw, f"{d}/netlist.v")
    t = open(f"{d}/netlist.v").read()                  # ABC reads a tie cell as a black box, i.e. as an extra input: write constants for cec
    t = re.sub(r"TIE(HI|LO)x1_ASAP7_75t_R\s+\w+\(\s*\.[HL]\s*\((.*?)\)\s*\)\s*;", lambda x: f"assign {x[2].strip()} = 1'b{int(x[1] == 'HI')};", t)
    assert "TIE" not in t; open(f"{d}/cec.v", "w").write(t)
    q = abc(f"read_genlib {GEN}; read -m {d}/cec.v; strash; write_aiger {d}/cec.aig; cec -n {d}/cec.aig {aig}", log=f"{d}/cec.log")
    s = {"cec": "Networks are equivalent" in q}
    for key, pre in (("mapped", "topo"), ("sized", SIZE)):
        x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", abc(f"read_lib -w {LIB}; read -m {d}/cec.v; {pre}; stime"))
        s[key] = {"area": float(x[-1][0]), "delay": float(x[-1][1])}
    json.dump(s, open(f"{d}/sta.json", "w")); return b, m, s


def jobs():
    out, per = [], {}
    for b in BENCH:
        S = {m: json.load(open(f"{C}/{b}/{m}/sta.json")) for m in METHODS if os.path.exists(f"{C}/{b}/{m}/sta.json")}
        assert all(s["cec"] for s in S.values()), b
        per[b] = P = round(0.8 * min(s["mapped"]["delay"] for s in S.values()), 1); seen = {}
        for m in S:
            d = f"{C}/{b}/{m}"; body = open(f"{d}/netlist.v").read()
            if body in seen: json.dump(seen[body], open(f"{d}/same_as.json", "w")); continue
            seen[body] = m
            open(f"{d}/top.sdc", "w").write(f"create_clock -name clk -period {P}\nset_input_delay 0 -clock clk [all_inputs]\nset_output_delay 0 -clock clk [all_outputs]\n")
            w = f"/work/cmp/{b}/{m}"
            open(f"{d}/config.mk", "w").write("".join(f"export {k} = {v}\n" for k, v in {
                "PLATFORM": "asap7", "DESIGN_NAME": "top", "DESIGN_NICKNAME": b, "FLOW_VARIANT": m, "VERILOG_FILES": f"{w}/netlist.v",
                "SYNTH_NETLIST_FILES": f"{w}/netlist.v", "SDC_FILE": f"{w}/top.sdc", "CORE_UTILIZATION": 20, "CORE_ASPECT_RATIO": 1,
                "CORE_MARGIN": 2, "PLACE_DENSITY": 0.60, "TNS_END_PERCENT": 100, "GPL_PLACE_IOS": 1}.items()))
            out += [f"cmp {b}/{m} {s}" for s in SEEDS]
    json.dump(per, open(f"{C}/period.json", "w"), indent=1); open(f"{C}/prjobs.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs", per)


def report():
    per = json.load(open(f"{C}/period.json")); D, A, X = {}, {}, {}
    for b in BENCH:
        for m in METHODS:
            d = f"{C}/{b}/{m}"
            if not os.path.exists(f"{d}/sta.json"): continue
            src = json.load(open(f"{d}/same_as.json")) if os.path.exists(f"{d}/same_as.json") else m
            v = []
            for s in SEEDS:
                f = f"{C}/work/logs/asap7/{b}/{src}_seed{s}/6_report.json"
                if os.path.exists(f):
                    j = json.load(open(f)); v.append((per[b] - j["finish__timing__setup__ws"], j["finish__design__instance__area__stdcell"], j["finish__timing__setup__ws"]))
            X[b, m] = json.load(open(f"{d}/sta.json"))
            if v: D[b, m], A[b, m] = st.mean(x[0] for x in v), st.mean(x[1] for x in v); X[b, m].update(n=len(v), met=sum(x[2] >= 0 for x in v))
    os.makedirs(f"{E}/results_s20", exist_ok=True)
    M = [m for m in METHODS if any((b, m) in D for b in BENCH)]
    with open(f"{E}/results_s20/results.csv", "w") as f:
        w = csv.writer(f); w.writerow("circuit method clock_ps mapped_delay mapped_area sized_delay sized_area route_delay route_area runs met_clock".split())
        for (b, m), x in X.items(): w.writerow([b, m, per[b], x["mapped"]["delay"], x["mapped"]["area"], x["sized"]["delay"], x["sized"]["area"], *(f"{q[b, m]:.2f}" if (b, m) in q else "" for q in (D, A)), x.get("n", 0), x.get("met", 0)])
    gm = lambda r: (math.exp(st.mean(map(math.log, r))) - 1) * 100
    md = ["# PigMap3 against public code and ABC recipes, after routing", "", f"Route delay (ps) = clock − WNS after OpenROAD-flow-scripts, ASAP7, mean over {len(SEEDS)} placement seeds.", "",
          "| method | " + " | ".join(f"{b} ({per[b]:.0f})" for b in BENCH) + " |", "|---" * (len(BENCH) + 1) + "|"]
    for m in M: md.append(f"| {LABEL[m]} | " + " | ".join(f"{D[b, m]:.0f}" if (b, m) in D else "–" for b in BENCH) + " |")
    def table(ref, ms):
        md.extend(["", f"Versus {LABEL[ref]} (negative = faster / smaller, geometric mean, ±1% counts as a tie):", "", "| method | mapped STA | sized STA | **route** | better/tie/worse | route area | circuits |", "|---|---|---|---|---|---|---|"])
        for m in ms:
            B = [b for b in BENCH if (b, m) in D and (b, ref) in D]
            if m == ref or not B: continue
            r = [D[b, m] / D[b, ref] for b in B]; w = sum(x < .99 for x in r); l = sum(x > 1.01 for x in r)
            md.append(f"| {LABEL[m]} | {gm([X[b, m]['mapped']['delay'] / X[b, ref]['mapped']['delay'] for b in B]):+.1f}% | {gm([X[b, m]['sized']['delay'] / X[b, ref]['sized']['delay'] for b in B]):+.1f}% | **{gm(r):+.1f}%** | {w}/{len(B) - w - l}/{l} | {gm([A[b, m] / A[b, ref] for b in B]):+.1f}% | {len(B)} |")
    table("abc_dch", M); table("pm_mcts", [m for m in M if m.startswith("pm_")]); table("abc_fix8", [m for m in M if m.startswith("fix8_") or m in ("abc_emo", "cristal")])
    md += ["", f"P&R runs missing: {sum(len(SEEDS) - X[b, m].get('n', 0) for b, m in X)} of {len(X) * len(SEEDS)}; runs that met the clock: {sum(x.get('met', 0) for x in X.values())}."]
    open(f"{E}/results_s20/summary.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    s = sys.argv[1]
    if s == "fix8":                                   # restructured AIGs for the fix8_* methods; place them with scripts/place.sh
        os.makedirs(f"{C}/fix8", exist_ok=True)
        for b in BENCH: print(abc(f"read_aiger {E}/bench/{b}.aig; strash; {FIX8}; write_aiger {C}/fix8/{b}.aig; cec -n {E}/bench/{b}.aig").strip().split("\n")[-1])
    elif s == "map":
        T = [(b, m) for b in BENCH for m in METHODS if not (m in S8 and not os.path.exists(f"{C}/fix8/{b}/bench/{b}.def"))
             and not (m == "cristal" and not os.path.exists(f"{CRI}/{b}.v"))]
        with ThreadPoolExecutor(int(os.environ.get("JOBS", 6))) as ex:
            for f in [ex.submit(one, t) for t in T]:
                try: print(*f.result(), flush=True)
                except Exception as e: print("FAILED", type(e).__name__, str(e)[:300], flush=True)
    elif s == "jobs": jobs()
    else: report()
