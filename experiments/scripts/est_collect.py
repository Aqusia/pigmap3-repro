#!/usr/bin/env python3
"""Which pre-route estimator ranks netlists like the routed result? -> results_est/summary.md, per_bench.csv

Uses every routed netlist in postroute/ (9 small EPFL circuits) and postroute2/ (9 larger ones).
Per bench, over distinct netlists: Spearman rho(estimate, route delay) and regret (how much slower after
route the netlist the estimate would pick is, vs the best routed netlist). Delay = period - WNS.
"""
import csv, hashlib, json, math, os, statistics as st

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# (stage, what it is)
EST = [
    ("map", "mapped netlist, mapped sizes, no wires (= mapper STA)"),
    ("abc_buf", "ABC: + fanout buffering, no wires"),
    ("abc_size", "ABC: + buffering + gate sizing, no wires"),
    ("fp", "ORFS floorplan repair_timing (unbuffer/sizeup/swap), no wires"),
    ("coord_centroid", "Poracle positions, mapped sizes, HPWL-type RC"),
    ("coord_fp", "Poracle positions, floorplan sizes"),
    ("coord_rsz", "Poracle positions + OpenROAD repair_design + repair_timing"),
    ("gp_orig", "real ORFS global-placement positions, mapped sizes"),
    ("gp_fast", "fresh GP of the mapped netlist: port buffers + timing-driven GP (keeps repair_design), no routability"),
    ("gp", "the flow's own global placement incl. its timing-driven resizing/buffering"),
    ("rsz", "+ repair_design (3_4_place_resized)"),
    ("place", "+ detailed placement (3_place)"),
]


def spearman(x, y):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    rx, ry = rank(x), rank(y)
    mx, my = st.mean(rx), st.mean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else float("nan")


def read(pr, b, job, stage, P):
    f = f"{W}/{pr}/{b}/{job}/sta_{stage}.txt"
    if not os.path.exists(f) or not os.path.getsize(f):
        return None
    d = dict(l.split()[:2] for l in open(f) if l.strip())
    return P - float(d["wns"])


def bench_rows(pr):
    meta = json.load(open(f"{W}/{pr}/meta.json"))
    for b, mt in meta.items():
        P = mt["period_ps"]
        jobs = sorted(set((mt.get("job") or {m: m for m in mt["source"]}).values()))
        seen, rows = set(), []
        for job in jobs:
            nf = f"{W}/{pr}/{b}/{job}/netlist.v"
            if not os.path.exists(nf):
                continue
            h = hashlib.md5(open(nf, "rb").read()).hexdigest()
            if h in seen:
                continue
            r = {"job": job, "route": read(pr, b, job, "route", P)}
            if r["route"] is None:
                continue
            seen.add(h)
            for e, _ in EST:
                r[e] = read(pr, b, job, e, P)
            rows.append(r)
        yield ("small" if pr == "postroute" else "large"), b, rows


def main():
    per = []
    for pr in ("postroute", "postroute2"):
        for size, b, rows in bench_rows(pr):
            if len(rows) < 3:
                continue
            best = min(r["route"] for r in rows)
            rec = {"set": size, "bench": b, "n": len(rows)}
            for e, _ in EST:
                rr = [r for r in rows if r[e] is not None]
                if len(rr) < len(rows):   # estimator incomplete for this bench
                    rec[f"rho_{e}"] = rec[f"regret_{e}"] = None
                    continue
                rec[f"rho_{e}"] = spearman([r[e] for r in rr], [r["route"] for r in rr])
                pick = min(rr, key=lambda r: r[e])["route"]
                rec[f"regret_{e}"] = (pick - best) / best * 100
            per.append(rec)
    os.makedirs(f"{W}/results_est", exist_ok=True)
    with open(f"{W}/results_est/per_bench.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(per[0])); w.writeheader(); w.writerows(per)

    def mean(xs):
        xs = [x for x in xs if x is not None and not math.isnan(x)]
        return st.mean(xs) if xs else None

    md = ["# Which pre-route estimator predicts post-route timing?", "",
          "Spearman ρ between each estimate and the routed delay (period − WNS), per bench over its distinct "
          "netlists, then averaged. Regret = post-route slowdown of the netlist the estimate would pick vs the best "
          "routed one. small = 9 EPFL circuits (117 netlists → 5–12 distinct per bench), large = 9 larger EPFL "
          "circuits (6–18 distinct per bench).", "",
          "| estimator | what | ρ small | ρ large | ρ all | regret small | regret large | benches |",
          "|---|---|---|---|---|---|---|---|"]
    f = lambda x, p="": "–" if x is None else (f"{x:+.2f}" if p == "" else f"{x:.1f}%")
    for e, what in EST:
        rs = [r[f"rho_{e}"] for r in per if r["set"] == "small"]
        rl = [r[f"rho_{e}"] for r in per if r["set"] == "large"]
        gs = [r[f"regret_{e}"] for r in per if r["set"] == "small"]
        gl = [r[f"regret_{e}"] for r in per if r["set"] == "large"]
        nb = sum(1 for r in per if r[f"rho_{e}"] is not None)
        md.append(f"| `{e}` | {what} | {f(mean(rs))} | {f(mean(rl))} | {f(mean(rs + rl))} | "
                  f"{f(mean(gs), '%')} | {f(mean(gl), '%')} | {nb} |")
    md += ["", "## Per bench ρ", "", "| set | bench | n | " + " | ".join(e for e, _ in EST) + " |",
           "|---|---|---|" + "---|" * len(EST)]
    for r in per:
        md.append(f"| {r['set']} | {r['bench']} | {r['n']} | " + " | ".join(f(r[f'rho_{e}']) for e, _ in EST) + " |")
    open(f"{W}/results_est/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
