#!/usr/bin/env python3
"""Same-budget comparison: is PigMap3's MCTS better than simpler search?

Variants (all run inside phyLS `imap`, same STA for every evaluated state):
  dp          no search: nothing committed, whole circuit by the mapper's delay DP
  dp_repair   dp + the same whole-network exact-area pass the search runs after 60% is committed
  fixed_aK    always take from pile K (0=delay,1=area,2=maxwire,3=totalwire), 1 round
  random      pick a pile uniformly at random each step, 10 rounds
  mcts_orig   released MCTS (reward as released: baseline 0, int cast -> INT_MIN)
  mcts_fixed  reward fixed (baseline = initial delay, signed double R), PUCT 50
  mcts_fixed_c1  reward fixed, PUCT 1 (so the reward, not exploration, drives selection)

Usage: run_exp.py [benchmarks...]   (writes runs/<bench>/<variant>_s<seed>.log, results/results.csv)
"""
import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PHYLS = f"{W}/phyLS/build/bin/phyLS"
GENLIB = f"{W}/lib/asap7_ff.genlib"
LIB = f"{W}/lib/asap7_ff.lib"
SEEDS = [1, 2, 3, 4, 5]
DEFAULT_BENCH = ["ctrl", "int2float", "router", "cavlc", "dec", "priority", "i2c", "adder", "max"]


def variants():
    yield "dp", 0, {"PIGMAP_MODE": "dp"}
    yield "dp_repair", 0, {"PIGMAP_MODE": "dp_repair"}
    for k in range(4):
        yield f"fixed_a{k}", 0, {"PIGMAP_MODE": "fixed", "PIGMAP_ACTION": str(k), "PIGMAP_ITERS": "1"}
    for s in SEEDS:
        yield "random", s, {"PIGMAP_MODE": "random", "PIGMAP_SEED": str(s)}
        yield "mcts_orig", s, {"PIGMAP_MODE": "mcts", "PIGMAP_SEED": str(s)}
        yield "mcts_fixed", s, {"PIGMAP_MODE": "mcts", "PIGMAP_REWARD": "fixed", "PIGMAP_SEED": str(s)}
        yield "mcts_fixed_c1", s, {"PIGMAP_MODE": "mcts", "PIGMAP_REWARD": "fixed",
                                   "PIGMAP_PUCT": "1", "PIGMAP_SEED": str(s)}


EVAL_RE = re.compile(r"^EVAL it=(\d+) depth=(\d+) action=(-?\d+) delay=([-\d.e+]+) R=(\S+) best_so_far=([-\d.e+]+)")


def run_one(job):
    bench, name, seed, env_extra = job
    d = f"{W}/runs/{bench}/{name}_s{seed}"
    os.makedirs(d, exist_ok=True)
    log = f"{d}/run.log"
    if not (os.path.exists(log) and "BEST delay=" in open(log, errors="replace").read()):
        env = dict(os.environ, **env_extra)
        cmd = (f"read_genlib {GENLIB}; read_aiger {W}/bench/{bench}.aig; "
               f"imap --flow released -l {LIB} -d {W}/bench/{bench}.def -r {d}/best.v -t {d}")
        with open(log, "w") as f:
            subprocess.run([PHYLS, "-c", cmd], stdout=f, stderr=subprocess.STDOUT, env=env, cwd=d)
    evals, best, initial = [], None, None
    for line in open(log, errors="replace"):
        m = EVAL_RE.match(line)
        if m:
            evals.append(float(m.group(4)))
        elif line.startswith("BEST delay="):
            best = float(line.split("=")[1].split()[0])
        elif line.startswith("INITIAL delay="):
            initial = float(line.split("=")[1])
    return {
        "bench": bench, "variant": name, "seed": seed,
        "best": min(evals) if evals else None, "evals": len(evals),
        "first": evals[0] if evals else None, "initial": initial, "ok": best is not None,
    }


def main():
    benches = sys.argv[1:] or DEFAULT_BENCH
    jobs = [(b, n, s, e) for b in benches for n, s, e in variants()]
    os.makedirs(f"{W}/results", exist_ok=True)
    rows = []
    with ThreadPoolExecutor(max_workers=int(os.environ.get("JOBS", "8"))) as ex:
        for r in ex.map(run_one, jobs):
            rows.append(r)
            print(f"{r['bench']:10s} {r['variant']:14s} s{r['seed']} best={r['best']} evals={r['evals']} ok={r['ok']}",
                  flush=True)
    out = f"{W}/results/results.csv"
    old = []
    if os.path.exists(out):
        old = [r for r in csv.DictReader(open(out)) if r["bench"] not in benches]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        for r in old + rows:
            w.writerow(r)
    print("wrote", out)


if __name__ == "__main__":
    main()
