#!/usr/bin/env python3
"""Fair control for stage 6: ABC `dch; map` + ABC sizing on every structure that PigMap got in stage 6.

Is the stage 6 gain from the structure (ABC would get it too) or from PigMap's mapper?
Jobs: stage7/<b>/abc_<tag> for tag in dm + stage 6 NEW; orig is stage0 abc_dch_map_size.

Usage: s7_gen.py jobs | report
"""
import json, os, re, statistics as st, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH, GENLIB, LIB, abc  # noqa: E402
from s0_report import rd  # noqa: E402
import s1_gen, s6_gen  # noqa: E402
from s1_gen import gm, wtl  # noqa: E402

TAGS = ["dm"] + s6_gen.NEW
SFX = ("_seed0", "_seed2", "_seed3")


def make(b, tag):
    os.makedirs(f"{W}/stage7/maps", exist_ok=True)
    m = f"{W}/stage7/maps/{b}_{tag}.v"
    if not os.path.exists(m):
        abc(f"read_genlib {GENLIB}; read_aiger {W}/bench/{b}_{tag}.aig; strash; dch; map; topo; write_verilog {m}",
            f"{W}/stage7/maps/{b}_{tag}.log")
    return s1_gen.make(b, f"abc_{tag}", m, True, "stage7")


def where(b, tag, mapper):
    """(root, job) of the routed sized netlist"""
    if mapper == "abc":
        return ("stage0", "abc_dch_map_size") if tag == "orig" else ("stage7", f"abc_{tag}")
    return s6_gen.job_root(tag)


def sta(root, b, job):
    d = f"{W}/{root}/{b}/{job}"
    if os.path.exists(f"{d}/raw.v") and not os.path.exists(f"{d}/stime.log"):
        abc(f"read_lib -w {LIB}; read -m {d}/raw.v; topo; stime", f"{d}/stime.log")
    m = re.findall(r"Delay\s*=\s*([\d.]+)", re.sub(r"\x1b\[[0-9;]*m", "", open(f"{d}/stime.log").read())) \
        if os.path.exists(f"{d}/stime.log") else []
    return float(m[-1]) if m else None


def report():
    meta = json.load(open(f"{W}/postroute2/meta.json"))
    ALL = ["orig"] + TAGS
    md = ["# Structure choice, fair: ABC dch+map vs PigMap (no search), both + ABC sizing, on the same structures", "",
          "Route delay (ps) = period − WNS, mean over 3 placement seeds. Each cell: ABC / PigMap on that structure. "
          "\"pick\" = the structure with the lowest sized STA (no routing), for each mapper.", "",
          "| bench | " + " | ".join(ALL) + " | ABC pick | PigMap pick | ABC best | PigMap best |",
          "|---" * (5 + len(ALL)) + "|"]
    rows = {}
    for b in BENCH:
        P = meta[b]["period_ps"]
        r = {}
        for mp in ("abc", "pm"):
            for t in ALL:
                root, j = where(b, t, mp)
                r[(mp, t)] = (rd(f"{W}/{root}/work/logs/asap7/{b}/{j}", SFX, P), sta(root, b, j))
        pick = {}
        for mp in ("abc", "pm"):
            ok = [t for t in ALL if r[(mp, t)][0] is not None and r[(mp, t)][1] is not None]
            pick[mp] = r[(mp, min(ok, key=lambda t: r[(mp, t)][1]))][0]
            pick[mp + "_best"] = min(r[(mp, t)][0] for t in ok)
            pick[mp + "_tag"] = min(ok, key=lambda t: r[(mp, t)][1])
        rows[b] = dict(pick, per={t: (r[("abc", t)][0], r[("pm", t)][0]) for t in ALL})
        f = lambda x: "–" if x is None else f"{x:.0f}"
        md.append(f"| {b} | " + " | ".join(f"{f(r[('abc', t)][0])} / {f(r[('pm', t)][0])}" for t in ALL) +
                  f" | {f(pick['abc'])} ({pick['abc_tag']}) | {f(pick['pm'])} ({pick['pm_tag']}) | "
                  f"{f(pick['abc_best'])} | {f(pick['pm_best'])} |")
    md += ["", "| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |",
           "|---|---|---|---|---|"]

    def line(name, pairs_by_bench):
        p = [v for b, v in pairs_by_bench if None not in v]
        q = [v for b, v in pairs_by_bench if None not in v and b != "mem_ctrl"]
        if p:
            md.append(f"| {name} | {gm(p):+.1f}% | {wtl(p)} | {len(p)} | " + (f"{gm(q):+.1f}% |" if q else "– |"))

    orig_abc = {b: rows[b]["per"]["orig"][0] for b in BENCH}
    line("ABC, pick structure by sized STA vs ABC on orig (= stage 0 ABC dch+map+size)",
         [(b, (rows[b]["abc"], orig_abc[b])) for b in BENCH])
    line("ABC, best structure (oracle) vs ABC on orig", [(b, (rows[b]["abc_best"], orig_abc[b])) for b in BENCH])
    line("PigMap, pick by sized STA vs ABC, pick by sized STA (both choose structures)",
         [(b, (rows[b]["pm"], rows[b]["abc"])) for b in BENCH])
    line("PigMap best vs ABC best (oracles)", [(b, (rows[b]["pm_best"], rows[b]["abc_best"])) for b in BENCH])
    line("PigMap vs ABC on the same structure (all bench × structure pairs)",
         [(b, rows[b]["per"][t][::-1]) for b in BENCH for t in ALL])
    for t in ALL:
        line(f"PigMap vs ABC on {t}", [(b, rows[b]["per"][t][::-1]) for b in BENCH])
    os.makedirs(f"{W}/results_s7", exist_ok=True)
    open(f"{W}/results_s7/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


def main():
    if sys.argv[1] == "report":
        return report()
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 8))) as ex:
        for r in ex.map(lambda x: make(*x), [(b, t) for b in BENCH for t in TAGS]):
            print(r, flush=True)
    order = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]
    lines = [f"stage7 {b}/abc_{t} {s}" for b in order for t in TAGS
             if os.path.exists(f"{W}/stage7/{b}/abc_{t}/netlist.v") for s in (0, 2, 3)]
    open(f"{W}/stage7/prjobs.lst", "w").write("\n".join(lines) + "\n")
    print(len(lines), "P&R jobs")


if __name__ == "__main__":
    main()
