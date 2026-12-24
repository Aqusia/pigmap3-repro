#!/usr/bin/env python3
"""Route every textbook variant of s24 (not only the one with the lowest estimate), on the clock of s26.
  jobs / check / report / jobs2 / sim2 / report2    folder route26/<circuit>/v_<architecture>-<mapping>, results_s27/variants.{csv,md}
The *2 commands test on square, voter and multiplier what the adder showed: for each prefix architecture the mapping with the lowest estimate.
Picking after routing is made honest by choosing on P&R seed 0 and scoring on seeds 2 and 3."""
import csv, itertools, os, statistics as st, sys
import s20_compare as p, s21_represent as g, s23_route as r, s26_route as x
D = x.D; O = f"{g.E}/results_s27"; B = ("adder", "max", "priority"); B2 = ("square", "voter", "multiplier"); ARCH = ("sklansky", "brentkung", "hancarlson", "koggestone"); load = r.load
est = lambda b, k: load(f"{g.E}/cmp24/{b}/{k}-z/sta.json")["sized"][0]


def variants(b): return sorted(q[:-2] for q in os.listdir(f"{g.E}/cmp24/{b}") if q.endswith("-z"))


def perarch(b): return [min((k for k in variants(b) if k.startswith(a)), key=lambda k: est(b, k)) for a in ARCH]


def jobs(B=B, variants=variants, lst="prjobs_var.lst"):
    out = []
    for b in B:
        for k in variants(b):
            if B is B2 and est(b, k) == min(est(b, q) for q in variants(b)): continue      # already routed as `text`
            d = f"{D}/{b}/v_{k}"; ref = f"{D}/{b}/text"; os.makedirs(d, exist_ok=True); p.normalize(f"{g.E}/cmp24/{b}/{k}-z/sized.v", f"{d}/netlist.v")
            open(f"{d}/top.sdc", "w").write(open(f"{ref}/top.sdc").read())
            open(f"{d}/config.mk", "w").write(open(f"{ref}/config.mk").read().replace(f"/{b}/text/", f"/{b}/v_{k}/").replace("FLOW_VARIANT = text", f"FLOW_VARIANT = v_{k}")); out += [f"route26 {b}/v_{k} {s}" for s in r.SEEDS]
    open(f"{D}/{lst}", "w").write("\n".join(out) + "\n"); print(len(out), "P&R runs")


def rank(a, b):
    """Kendall tau: share of pairs ordered the same way minus share ordered the other way"""
    q = [(a[i] - a[j]) * (b[i] - b[j]) for i, j in itertools.combinations(range(len(a)), 2)]; return (sum(v > 0 for v in q) - sum(v < 0 for v in q)) / len(q)


def report():
    per = load(f"{D}/period.json"); R = []; md = ["# Every textbook variant routed (ps, sizing set 50, P&R seeds 0, 2, 3)", ""]; os.makedirs(O, exist_ok=True)
    s = ["| circuit | variants | tau, estimate vs routed | lowest estimate: routed | picked on seed 0, scored on seeds 2+3 | best of 4 recipes, seeds 2+3 | search, seeds 2+3 |", "|---" * 7 + "|"]; full = []
    dl = lambda b, k, S: [per[b] - load(f"{D}/work/logs/asap7/{b}/{k}_seed{i}/6_report.json")["finish__timing__setup__ws"] for i in S]
    for b in B:
        Q = []
        for k in variants(b):
            v = [load(f"{D}/work/logs/asap7/{b}/v_{k}_seed{i}/6_report.json") for i in r.SEEDS]
            if all(v): Q.append((b, k, load(f"{g.E}/cmp24/{b}/{k}-z/sta.json")["sized"][0], *(per[b] - q["finish__timing__setup__ws"] for q in v), st.mean(q["finish__design__instance__area__stdcell"] for q in v)))
        if not Q: continue
        R += Q; m = lambda q: st.mean(q[3:6]); e, c = min(Q, key=lambda q: q[2]), min(Q, key=lambda q: q[3]); G = lambda q: f"{st.mean(q[4:6]):.0f} ({q[6]:.0f})"
        s.append(f"| {b} | {len(Q)} | {rank([q[2] for q in Q], [m(q) for q in Q]):+.2f} | {e[1]}: {G(e)} | {c[1]}: **{G(c)}** | {st.mean(dl(b, 'r4', (2, 3))):.0f} | {st.mean(st.mean(dl(b, 'aig' + i, (2, 3))) for i in '123'):.0f} |")
        full += ["", f"## {b}", "", "| variant | estimate | routed | area |", "|---|---|---|---|"] + [f"| {q[1]} | {q[2]:.0f} | {m(q):.0f} | {q[6]:.0f} |" for q in sorted(Q, key=m)]
    md += s + ["", "In brackets: cell area after routing."] + full
    with open(f"{O}/variants.csv", "w") as f: w = csv.writer(f); w.writerow("circuit variant estimated_delay routed_seed0 routed_seed2 routed_seed3 routed_area".split()); w.writerows([*q[:2], *(f"{v:.2f}" for v in q[2:])] for q in R)
    open(f"{O}/variants.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


def report2():
    per = load(f"{D}/period.json"); md = ["# Prefix architecture inside square, voter and multiplier (routed ps, seeds 0, 2, 3; area in brackets)", "", "| circuit | best of 4 recipes | + better sizing | " + " | ".join(ARCH) + " |", "|---" * 7 + "|"]; rows = []
    def cell(b, k):
        v = x.logs(b, k)
        if not v: return "–"
        d, a = st.mean(per[b] - q["finish__timing__setup__ws"] for q in v), st.mean(q["finish__design__instance__area__stdcell"] for q in v); rows.append([b, k, len(v), f"{d:.2f}", f"{a:.2f}"]); return f"{d:.0f} ({a:.0f})" + ("" if len(v) == 3 else f" [{len(v)} seeds]")
    for b in B2:
        lo = min(est(b, q) for q in variants(b)); md.append(f"| {b} | {cell(b, 'r4')} | {cell(b, 'r4z')} | " + " | ".join(f"{cell(b, 'text' if est(b, k) == lo else 'v_' + k)}, est. {est(b, k):.0f}" for k in perarch(b)) + " |")
    open(f"{O}/prefix.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))
    with open(f"{O}/prefix.csv", "w") as f: w = csv.writer(f); w.writerow("circuit method seeds route_delay route_area".split()); w.writerows(rows)


if __name__ == "__main__":
    if sys.argv[1] == "jobs": jobs()
    elif sys.argv[1] == "jobs2": jobs(B2, perarch, "prjobs_var2.lst")
    elif sys.argv[1] == "sim2":
        [x.sim([b], k="v_" + k) for b in sys.argv[2:] or B2 for k in perarch(b) if os.path.isdir(f"{D}/{b}/v_{k}")]
    elif sys.argv[1] == "report2": report2()
    elif sys.argv[1] == "check":
        with r.ThreadPoolExecutor(6) as ex: q = list(ex.map(r.check, [(b, f"v_{k}") for b in B for k in variants(b)]))
        print(sum(t[2] for t in q), "of", len(q), "equivalent", [t[:2] for t in q if not t[2]])
    else: report()
