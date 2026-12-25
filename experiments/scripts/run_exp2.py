#!/usr/bin/env python3
"""Larger EPFL circuits, two rewards: is MCTS better than simpler search?

Same variants as run_exp.py (dp, dp_repair, fixed_a0..3, random, mcts_orig), 3 seeds, each run with
  nw : released reward (ABC stime, no wire load)
  rsz: sizing-aware reward (PIGMAP_REWARD_CMD -> scripts/reward_rsz.py: Poracle positions + repair_design +
       repair_timing in OpenROAD, then STA)
  w  : wire-aware reward (PIGMAP_WIRE_LIB -> phyLS stime_of_res: cap += 0.166 fF/um * HPWL
       at Poracle coordinates). Every evaluation also prints the no-wire delay (WIRE_STA line).

Usage: run_exp2.py [benchmarks...]   writes runs2/<bench>/<rw>/<variant>_s<seed>/run.log, results2/results.csv
"""
import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHYLS = os.environ.get("PHYLS_BIN", f"{W}/phyLS/build/bin/phyLS")
GENLIB = f"{W}/lib/asap7_ff.genlib"
LIB = f"{W}/lib/asap7_ff.lib"
WIRE_LIB = f"{W}/lib/asap7_ff_wire.lib"
SEEDS = [int(x) for x in os.environ.get("SEEDS", "1,2,3").split(",")]
DEFAULT_BENCH = ["bar", "sin", "arbiter", "voter", "square", "sqrt", "multiplier", "log2", "mem_ctrl"]


def variants():
    yield "dp", 0, {"PIGMAP_MODE": "dp"}
    yield "dp_repair", 0, {"PIGMAP_MODE": "dp_repair"}
    for k in range(4):
        yield f"fixed_a{k}", 0, {"PIGMAP_MODE": "fixed", "PIGMAP_ACTION": str(k), "PIGMAP_ITERS": "1"}
    for s in SEEDS:
        yield "random", s, {"PIGMAP_MODE": "random", "PIGMAP_SEED": str(s)}
        yield "mcts_orig", s, {"PIGMAP_MODE": "mcts", "PIGMAP_SEED": str(s)}
        # released reward is always INT_MIN, so only this one lets the (wire) reward steer the tree
        yield "mcts_fixed_c1", s, {"PIGMAP_MODE": "mcts", "PIGMAP_REWARD": "fixed", "PIGMAP_PUCT": "1",
                                   "PIGMAP_SEED": str(s)}


EVAL_RE = re.compile(r"^EVAL it=(\d+) depth=(\d+) action=(-?\d+) delay=([-\d.e+]+)")
WIRE_RE = re.compile(r"^WIRE_STA nowire=([-\d.e+]+) wire=([-\d.e+]+)")


def run_one(job):
    bench, rw, name, seed, env_extra = job
    d = f"{W}/{os.environ.get('RUNS', 'runs2')}/{bench}/{rw}/{name}_s{seed}"
    os.makedirs(d, exist_ok=True)
    log = f"{d}/run.log"
    if not (os.path.exists(log) and "BEST delay=" in open(log, errors="replace").read()):
        env = dict(os.environ, **env_extra)
        env.pop("PIGMAP_WIRE_LIB", None)
        if rw == "w":
            env["PIGMAP_WIRE_LIB"] = WIRE_LIB
        if rw == "rsz":   # sizing-aware reward: Poracle positions + OpenROAD repair (scripts/reward_rsz.py)
            env["PIGMAP_REWARD_CMD"] = f"python3 {W}/scripts/reward_rsz.py"
            env["PIGMAP_BENCH"] = bench
        cmd = (f"read_genlib {GENLIB}; read_aiger {W}/bench/{bench}.aig; "
               f"imap --flow released -l {LIB} -d {W}/bench/{bench}.def -r {d}/best.v -t {d}")
        with open(log, "w") as f:
            subprocess.run([PHYLS, "-c", cmd], stdout=f, stderr=subprocess.STDOUT, env=env, cwd=d)
        # the R*.v snapshots (one per evaluated state) are large on big circuits; keep only best.v
        for fn in ([] if os.environ.get("KEEP_R") else os.listdir(d)):
            if fn.startswith("R") and fn.endswith(".v"):
                os.remove(f"{d}/{fn}")
    evals, nowire, wire, best = [], [], [], None
    for line in open(log, errors="replace"):
        m = EVAL_RE.match(line)
        if m:
            evals.append(float(m.group(4)))
            continue
        m = WIRE_RE.match(line)
        if m:
            nowire.append(float(m.group(1)))
            wire.append(float(m.group(2)))
        elif line.startswith("BEST delay="):
            best = float(line.split("=")[1].split()[0])
    return {"bench": bench, "reward": rw, "variant": name, "seed": seed,
            "best": min(evals) if evals else None, "evals": len(evals), "ok": best is not None,
            "n_wire_sta": len(wire), "mismatch": sum(x > 1e100 for x in wire)}


def main():
    benches = sys.argv[1:] or DEFAULT_BENCH
    only = os.environ.get("VARIANTS")
    jobs = [(b, rw, n, s, e) for b in benches for rw in os.environ.get("REWARDS", "nw,w").split(",")
            for n, s, e in variants() if not only or n in only.split(",")]
    # biggest circuits first so the long runs start early
    order = {b: i for i, b in enumerate(DEFAULT_BENCH)}
    jobs.sort(key=lambda j: -order.get(j[0], 0))
    os.makedirs(f"{W}/results2", exist_ok=True)
    out_csv = os.environ.get("OUT_CSV", f"{W}/results2/results.csv")
    rows = []
    with ThreadPoolExecutor(max_workers=int(os.environ.get("JOBS", "48"))) as ex:
        for r in ex.map(run_one, jobs):
            rows.append(r)
            print(f"{r['bench']:10s} {r['reward']:2s} {r['variant']:10s} s{r['seed']} best={r['best']} "
                  f"evals={r['evals']} ok={r['ok']} mismatch={r['mismatch']}", flush=True)
    with open(out_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote results2/results.csv")


if __name__ == "__main__":
    main()
