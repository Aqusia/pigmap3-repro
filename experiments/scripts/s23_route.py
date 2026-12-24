#!/usr/bin/env python3
"""Route the netlists of s21 (recipes, emap) and s22 (searches) with one clock per circuit.
  jobs [circuit...]   -> route22/<circuit>/<method>/{netlist.v,config.mk,top.sdc}, route22/prjobs.lst
                      then: scripts/podrun.sh bash -c "xargs -P 8 -L 1 bash /work/scripts/pr_seed.sh < /work/route22/prjobs.lst"
  check               equivalence of every routed netlist
  report              -> results_s22/routed.{csv,md}
Methods: r4 = the known recipe with the lowest estimate; aig<s>, mix<s> = winner of search seed s."""
import csv, json, math, os, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor
import s20_compare as p, s21_represent as g, s22_mixed_search as m
D = f"{g.E}/route22"; SEEDS = (0, 2, 3); S = ("1", "2", "3")
FIX = {"f8": "f8|dch", "f8map": "f8|map", "f8emap": "f8|emap", "emo": "|emo", "orfs": "|orfs"}
load = lambda f: json.load(open(f)) if os.path.exists(f) else None


def nets(b):
    """method -> (netlist, estimated delay)"""
    o = {k: (f"{g.C}/{b}/{g.name(f)}/sized.v", load(f"{g.C}/{b}/{g.name(f)}/sta.json")["sized"][0]) for k, f in FIX.items()}
    o["r4"] = min(((f"{g.C}/{b}/{g.name(f)}/sized.v", load(f"{g.C}/{b}/{g.name(f)}/sta.json")["sized"][0]) for f in g.BASE), key=lambda x: x[1])
    for s in S:
        for k, n in (("aig", "aig"), ("mix", "mixed")):
            j = load(f"{m.C}/{b}/{n}_{s}/log.json")
            if j and j["cec"] == "ok": o[k + s] = (f"{m.C}/{b}/{n}_{s}/best.v", j["best"][0])
    return o


def jobs(B):
    out, per = [], {}      # clock = 0.9 x lowest estimate + 30 ps for the port buffers P&R adds
    for b in B:
        N = nets(b); P = per[b] = round(0.9 * min(d for _, d in N.values()) + 30, 1); seen = {}
        for k, (v, _) in N.items():
            d = f"{D}/{b}/{k}"; os.makedirs(d, exist_ok=True); p.normalize(v, f"{d}/netlist.v"); t = open(f"{d}/netlist.v").read()
            if t in seen: json.dump(seen[t], open(f"{d}/same_as.json", "w")); continue
            seen[t] = k; w = f"/work/route22/{b}/{k}"
            open(f"{d}/top.sdc", "w").write(f"create_clock -name clk -period {P}\nset_input_delay 0 -clock clk [all_inputs]\nset_output_delay 0 -clock clk [all_outputs]\n")
            open(f"{d}/config.mk", "w").write("".join(f"export {x} = {y}\n" for x, y in {"PLATFORM": "asap7", "DESIGN_NAME": "top", "DESIGN_NICKNAME": b, "FLOW_VARIANT": k, "VERILOG_FILES": f"{w}/netlist.v",
                "SYNTH_NETLIST_FILES": f"{w}/netlist.v", "SDC_FILE": f"{w}/top.sdc", "CORE_UTILIZATION": 20, "CORE_ASPECT_RATIO": 1, "CORE_MARGIN": 2, "PLACE_DENSITY": 0.60, "TNS_END_PERCENT": 100, "GPL_PLACE_IOS": 1}.items()))
            out += [f"route22 {b}/{k} {s}" for s in SEEDS]
    json.dump(per, open(f"{D}/period.json", "w"), indent=1); open(f"{D}/prjobs.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs", per)


def check(t):
    """the netlist that is really routed (sized, renamed) against the benchmark"""
    b, k = t; d = f"{D}/{b}/{k}"; v = open(f"{d}/netlist.v").read()
    v = re.sub(r"TIE(HI|LO)x1_ASAP7_75t_R\s+\w+\(\s*\.[HL]\s*\((.*?)\)\s*\)\s*;", lambda x: f"assign {x[2].strip()} = 1'b{int(x[1] == 'HI')};", v); assert "TIE" not in v
    open(f"{d}/cec.v", "w").write(v)
    q = g.sh([g.ABC, "-c", f"read_lib -w {g.LIB}; read -m {d}/cec.v; strash; write_aiger {d}/cec.aig; cec -n {d}/cec.aig {g.R}/benchmarks/{b}.aig"], 120)
    return b, k, "Networks are equivalent" in q


def report():
    per = load(f"{D}/period.json"); T, A, met, n = {}, {}, {}, 0
    for b in per:
        for k in list(FIX) + ["r4"] + [x + s for x in ("aig", "mix") for s in S]:
            if not os.path.isdir(f"{D}/{b}/{k}"): continue
            q = [load(f"{D}/work/logs/asap7/{b}/{load(f'{D}/{b}/{k}/same_as.json') or k}_seed{s}/6_report.json") for s in SEEDS]; q = [x for x in q if x]; n += len(q)
            if len(q) < 2: continue
            T[b, k], A[b, k] = st.mean(per[b] - x["finish__timing__setup__ws"] for x in q), st.mean(x["finish__design__instance__area__stdcell"] for x in q)
            met[b] = met.get(b, 0) + sum(x["finish__timing__setup__ws"] >= 0 for x in q)
        for x in ("aig", "mix"):
            v = [k for k in (x + s for s in S) if (b, k) in T]
            if v: T[b, x], A[b, x] = (st.mean(Z[b, k] for k in v) for Z in (T, A))
    est = {b: nets(b) for b in per}; e = lambda b, k: st.mean(est[b][k + s][1] for s in S if k + s in est[b]) if k in ("aig", "mix") else est[b][k][1]
    gm = lambda v: f"{(math.exp(st.mean(map(math.log, v))) - 1) * 100:+.1f}%"; K = ["f8map", "f8emap", "f8", "emo", "orfs", "r4", "aig", "mix"]
    L = dict(f8map="8 steps, ABC `map`", f8emap="8 steps, `emap`", f8="8 steps, `dch; map`", emo="E-morphic baseline", orfs="ORFS script", r4="best of 4 recipes by estimate", aig="search, AIG moves (3 seeds)", mix="search, mixed moves (3 seeds)")
    md = ["# Routed delay (ps), mean over P&R seeds 0, 2, 3", "", "| method | " + " | ".join(f"{b} ({per[b]:.0f})" for b in per) + " |", "|---" * (len(per) + 1) + "|"]
    md += [f"| {L[k]} | " + " | ".join(f"{T[b, k]:.0f}" if (b, k) in T else "–" for b in per) + " |" for k in K]
    md += ["", "| A vs B | estimate | **routed** | median | better/tie/worse | area | circuits |", "|---" * 7 + "|"]
    for x, y in (("f8emap", "f8map"), ("f8emap", "f8"), ("aig", "r4"), ("mix", "r4"), ("mix", "aig"), ("r4", "f8")):
        B = [b for b in per if (b, x) in T and (b, y) in T]; r = [T[b, x] / T[b, y] for b in B]; w, l = sum(v < .99 for v in r), sum(v > 1.01 for v in r)
        if B: md.append(f"| {L[x]} vs {L[y]} | {gm([e(b, x) / e(b, y) for b in B])} | **{gm(r)}** | {(st.median(r) - 1) * 100:+.1f}% | {w}/{len(r) - w - l}/{l} | {gm([A[b, x] / A[b, y] for b in B])} | {len(B)} |")
    md += ["", f"{n} (circuit, method, seed) results; reached the clock: {met}."]
    with open(f"{m.O}/routed.csv", "w") as f:
        w = csv.writer(f); w.writerow("circuit clock_ps method estimated_delay route_delay route_area".split())
        for (b, k), v in T.items(): w.writerow([b, per[b], k, f"{e(b, k):.2f}", f"{v:.2f}", f"{A[b, k]:.2f}"])
    open(f"{m.O}/routed.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1] == "jobs": jobs(sys.argv[2:])
    elif sys.argv[1] == "check":
        with ThreadPoolExecutor(4) as ex: r = list(ex.map(check, [(b, k) for b in load(f"{D}/period.json") for k in sorted(os.listdir(f"{D}/{b}"))]))
        print(sum(x[2] for x in r), "of", len(r), "equivalent", [x[:2] for x in r if not x[2]])
    else: report()
