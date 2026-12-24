#!/usr/bin/env python3
"""Route what s24 (textbook architectures), s25 (sizing) and the searches built on them give, on one clock per circuit.
  jobs [circuit...] / big [circuit...] / new [circuit...] / check / sim / report    as in s23_route.py; folder route26, results_s26/routed.{csv,md}
  r4      best of the four known recipes, default sizing        r4z     the same mapped netlist, sizing set 50
  aig<s>  s22 search, default sizing                            z<s>    the same search scored with sizing set 50
  text    best textbook architecture, sizing set 50, no search  zt<s>   search that may also start from the textbook ones"""
import csv, json, math, os, re, statistics as st, sys
import s20_compare as p, s21_represent as g, s23_route as r
r.D = D = f"{g.E}/route26"; O = f"{g.E}/results_s26"; S = "123"; load = r.load
GROUP = {"r4": ["r4"], "r4z": ["r4z"], "aig": ["aig" + s for s in S], "z": ["z" + s for s in S], "text": ["text"], "zt": ["zt" + s for s in S]}
LAB = {"r4": "best of 4 recipes", "r4z": "+ better sizing", "aig": "search", "z": "search + better sizing", "text": "textbook + better sizing, no search", "zt": "search from textbook + better sizing"}


def nets(b):
    o = {}; f = min(g.BASE, key=lambda f: load(f"{g.C}/{b}/{g.name(f)}/sta.json")["sized"][0]); d = f"{g.C}/{b}/{g.name(f)}"; o["r4"] = (f"{d}/sized.v", load(f"{d}/sta.json")["sized"][0])
    z = f"{D}/src/{b}_r4z"; os.makedirs(f"{D}/src", exist_ok=True)
    if not os.path.exists(z + ".json"):
        q = g.sh([g.ABC, "-c", f"read_lib -w {g.LIB}; read -m {d}/raw.v; {g.SIZE3}; write_verilog {z}.v; topo; stime"]); json.dump(float(re.findall(r"Delay\s*=\s*([\d.]+)", q)[-1]), open(z + ".json", "w"))
    o["r4z"] = (z + ".v", load(z + ".json"))
    for k, c in (("aig", "cmp22"), ("z", "cmp22_z"), ("zt", "cmp22_zt")):
        for s in S:
            j = load(f"{g.E}/{c}/{b}/aig_{s}/log.json")
            if j and j["cec"] == "ok": o[k + s] = (f"{g.E}/{c}/{b}/aig_{s}/best.v", j["best"][0])
    t = f"{g.E}/cmp24/{b}"; q = [(load(f"{t}/{x}/sta.json")["sized"][0], f"{t}/{x}/sized.v") for x in os.listdir(t) if x.endswith("-z")] if os.path.isdir(t) else []
    if q: o["text"] = min(q)[::-1]
    return o


def big(B):
    """larger circuits: r4 and aig are routed by s23 (route22); only add r4z and text, on the clock used there"""
    per, out = load(f"{g.E}/route22/period.json"), []; mine = load(f"{D}/period.json")
    for b in B:
        N = nets(b); mine[b] = P = per[b]
        for k in ("r4z", "text"):
            if k not in N: continue
            d = f"{D}/{b}/{k}"; os.makedirs(d, exist_ok=True); p.normalize(N[k][0], f"{d}/netlist.v"); ref = f"{g.E}/route22/{b}/f8"
            open(f"{d}/top.sdc", "w").write(open(f"{ref}/top.sdc").read()); assert f"-period {P}\n" in open(f"{d}/top.sdc").read()
            open(f"{d}/config.mk", "w").write(open(f"{ref}/config.mk").read().replace(f"route22/{b}/f8", f"route26/{b}/{k}").replace("FLOW_VARIANT = f8", f"FLOW_VARIANT = {k}")); out += [f"route26 {b}/{k} {s}" for s in r.SEEDS]
    json.dump(mine, open(f"{D}/period.json", "w"), indent=1); open(f"{D}/prjobs_big.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs")


def new(B):
    """a circuit s23 did not route: only r4, r4z and text, same clock rule"""
    out, mine = [], load(f"{D}/period.json")
    for b in B:
        N = {k: v for k, v in nets(b).items() if k in ("r4", "r4z", "text")}; mine[b] = P = round(0.9 * min(v[1] for v in N.values()) + 30, 1)
        for k in N:
            d = f"{D}/{b}/{k}"; os.makedirs(d, exist_ok=True); p.normalize(N[k][0], f"{d}/netlist.v"); ref = f"{D}/adder/text"
            open(f"{d}/top.sdc", "w").write(re.sub(r"-period \S+", f"-period {P}", open(f"{ref}/top.sdc").read()))
            open(f"{d}/config.mk", "w").write(open(f"{ref}/config.mk").read().replace("adder/text", f"{b}/{k}").replace("NICKNAME = adder", f"NICKNAME = {b}").replace("VARIANT = text", f"VARIANT = {k}")); out += [f"route26 {b}/{k} {s}" for s in r.SEEDS]
    json.dump(mine, open(f"{D}/period.json", "w"), indent=1); open(f"{D}/prjobs_new.lst", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs", {b: mine[b] for b in B})


def sim(B, w=1 << 16, rounds=8, k="text"):
    """netlists whose equivalence check does not finish: compare the routed netlist with the benchmark on random vectors, dense to sparse"""
    import random, s24_arith as a
    for b in B:
        r.check((b, k)); n, o, x = a.read(f"{g.R}/benchmarks/{b}.aig"); n2, o2, x2 = a.read(f"{D}/{b}/{k}/cec.aig"); R = random.Random(b); bad = 0; assert (n, len(o)) == (n2, len(o2))
        for i in range(rounds):
            v = [R.getrandbits(w) for _ in range(n)]
            for _ in range(i // 2): v = [y & R.getrandbits(w) for y in v] if i % 2 else [y | R.getrandbits(w) for y in v]
            bad += sum(p != q for p, q in zip(a.simulate(n, o, x, v, w), a.simulate(n, o2, x2, v, w)))
        print(b, k, w * rounds, "vectors, outputs that differ:", bad, flush=True)


def logs(b, k):
    for R in (D, f"{g.E}/route22"):
        if os.path.isdir(f"{R}/{b}/{k}"):
            v = [load(f"{R}/work/logs/asap7/{b}/{load(f'{R}/{b}/{k}/same_as.json') or k}_seed{s}/6_report.json") for s in r.SEEDS]; return [x for x in v if x]
        if b not in ("arbiter", "sin", "voter", "square"): break
    return []


def report():
    per = load(f"{D}/period.json"); T, A, E, met, n = {}, {}, {}, {}, 0
    for b in per:
        N = nets(b)
        for m, K in GROUP.items():
            q = []
            for k in K:
                v = logs(b, k) if k in N else []
                if len(v) < 2: continue
                n += len(v); met[b] = met.get(b, 0) + sum(x["finish__timing__setup__ws"] >= 0 for x in v)
                q.append((st.mean(per[b] - x["finish__timing__setup__ws"] for x in v), st.mean(x["finish__design__instance__area__stdcell"] for x in v), N[k][1]))
            if q: T[b, m], A[b, m], E[b, m] = (st.mean(x[i] for x in q) for i in range(3))
    os.makedirs(O, exist_ok=True); gm = lambda v: f"{(math.exp(st.mean(map(math.log, v))) - 1) * 100:+.1f}%"
    md = ["# Routed delay (ps), mean over P&R seeds 0, 2, 3 (searches: also over 3 search seeds)", "", "| method | " + " | ".join(f"{b} ({per[b]:.0f})" for b in per) + " |", "|---" * (len(per) + 1) + "|"]
    md += [f"| {LAB[m]} | " + " | ".join(f"{T[b, m]:.0f}" if (b, m) in T else "–" for b in per) + " |" for m in GROUP]
    md += ["", "| A vs B | estimate | **routed** | median | better/tie/worse | area | circuits |", "|---" * 7 + "|"]
    for x, y in (("r4z", "r4"), ("aig", "r4"), ("z", "r4"), ("z", "aig"), ("text", "r4"), ("text", "aig"), ("zt", "z"), ("zt", "text"), ("zt", "r4")):
        B = [b for b in per if (b, x) in T and (b, y) in T]
        if not B: continue
        q = [T[b, x] / T[b, y] for b in B]; w, l = sum(v < .99 for v in q), sum(v > 1.01 for v in q)
        md.append(f"| {LAB[x]} vs {LAB[y]} | {gm([E[b, x] / E[b, y] for b in B])} | **{gm(q)}** | {(st.median(q) - 1) * 100:+.1f}% | {w}/{len(q) - w - l}/{l} | {gm([A[b, x] / A[b, y] for b in B])} | {len(B)} |")
    md += ["", f"{n} (circuit, method, seed) results; reached the clock: {met}."]
    with open(f"{O}/routed.csv", "w") as f: w = csv.writer(f); w.writerow("circuit clock_ps method estimated_delay route_delay route_area".split()); [w.writerow([b, per[b], m, *(f"{Z[b, m]:.2f}" for Z in (E, T, A))]) for b, m in T]
    open(f"{O}/routed.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    r.nets = nets
    if sys.argv[1] == "jobs": r.jobs(sys.argv[2:]); os.system(f"sed -i.bak 's/^route22/route26/' {D}/prjobs.lst; sed -i.bak 's#/route22/#/route26/#' {D}/*/*/config.mk; rm {D}/prjobs.lst.bak {D}/*/*/config.mk.bak")
    elif sys.argv[1] == "big": big(sys.argv[2:])
    elif sys.argv[1] == "new": new(sys.argv[2:])
    elif sys.argv[1] == "sim": sim(sys.argv[2:])
    elif sys.argv[1] == "check":
        with r.ThreadPoolExecutor(4) as ex: q = list(ex.map(r.check, [(b, k) for b in load(f"{D}/period.json") for k in sorted(os.listdir(f"{D}/{b}"))]))
        print(sum(x[2] for x in q), "of", len(q), "proved equivalent; not proved in the time limit:", [x[:2] for x in q if not x[2]])
    else: report()
