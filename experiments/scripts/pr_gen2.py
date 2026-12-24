#!/usr/bin/env python3
"""ORFS jobs for the larger-circuit run (runs2/): one P&R run per distinct netlist.

Methods per bench (rw = nw: no-wire reward, w: wire-aware reward):
  dp, dp_repair                    no search (same netlist under both rewards)
  pile_<rw>                        best of the 4 single-pile runs, judged by that reward
  random_<rw>_sK, mcts_<rw>_sK, mctsc1_<rw>_sK   best netlist each search run found (K = 1..3)
Identical netlists (md5) share one job. Clock: virtual, period = 0.8 x the smallest no-wire
mapper delay among the no-wire picks.
Writes postroute2/<bench>/<job>/{netlist.v,top.sdc,config.mk}, postroute2/jobs.lst, postroute2/meta.json.
"""
import hashlib, json, os, re, sys

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = f"{W}/postroute2"
BENCH = sys.argv[1:] or ["bar", "sin", "arbiter", "voter", "square", "sqrt", "multiplier", "log2", "mem_ctrl"]
SEEDS = [1, 2, 3]
SCALE = 0.8
UTIL = {}  # per-bench CORE_UTILIZATION overrides, e.g. pin-heavy designs


def best_delay(run):
    for line in open(f"{W}/runs2/{run}/run.log", errors="replace"):
        if line.startswith("BEST delay="):
            return float(line.split("=")[1].split()[0])


def fix_consts(text):
    text = re.sub(r"_const0_(\s+\w+)\(\s*\.z\s*\(", r"TIELOx1_ASAP7_75t_R\1( .L (", text)
    return re.sub(r"_const1_(\s+\w+)\(\s*\.z\s*\(", r"TIEHIx1_ASAP7_75t_R\1( .H (", text)


def main():
    jobs, meta = [], {}
    for b in BENCH:
        picks = {"dp": f"{b}/nw/dp_s0", "dp_repair": f"{b}/nw/dp_repair_s0"}
        for rw in ("nw", "w"):
            piles = {k: best_delay(f"{b}/{rw}/fixed_a{k}_s0") for k in range(4)}
            k = min(piles, key=piles.get)
            picks[f"pile_{rw}"] = f"{b}/{rw}/fixed_a{k}_s0"
            for s in SEEDS:
                picks[f"random_{rw}_s{s}"] = f"{b}/{rw}/random_s{s}"
                picks[f"mcts_{rw}_s{s}"] = f"{b}/{rw}/mcts_orig_s{s}"
                picks[f"mctsc1_{rw}_s{s}"] = f"{b}/{rw}/mcts_fixed_c1_s{s}"
        delays = {m: best_delay(r) for m, r in picks.items()}
        nw_delays = [d for m, d in delays.items() if not m.endswith(("_w",)) and "_w_" not in m]
        period = round(SCALE * min(nw_delays), 1)
        job_of, md5_job = {}, {}
        for m, run in picks.items():
            f = f"{W}/runs2/{run}/best.v"
            if not os.path.exists(f):  # dp / dp_repair: one evaluation, written as temp.v
                f = f"{W}/runs2/{run}/temp.v"
            text = fix_consts(open(f).read())
            h = hashlib.md5(text.encode()).hexdigest()
            if h not in md5_job:
                md5_job[h] = m
                d = f"{PR}/{b}/{m}"
                os.makedirs(d, exist_ok=True)
                open(f"{d}/netlist.v", "w").write(text)
                open(f"{d}/top.sdc", "w").write(
                    f"create_clock -name clk -period {period}\n"
                    "set_input_delay 0 -clock clk [all_inputs]\n"
                    "set_output_delay 0 -clock clk [all_outputs]\n")
                open(f"{d}/config.mk", "w").write(f"""export PLATFORM          = asap7
export DESIGN_NAME       = top
export DESIGN_NICKNAME   = {b}
export FLOW_VARIANT      = {m}
export VERILOG_FILES     = /work/postroute2/{b}/{m}/netlist.v
export SYNTH_NETLIST_FILES = /work/postroute2/{b}/{m}/netlist.v
export SDC_FILE          = /work/postroute2/{b}/{m}/top.sdc
export CORE_UTILIZATION  = {UTIL.get(b, 40)}
export CORE_ASPECT_RATIO = 1
export CORE_MARGIN       = 2
export PLACE_DENSITY     = 0.60
export TNS_END_PERCENT   = 100
export GPL_PLACE_IOS     = 1
export LEC_CHECK         = 0
""")
                jobs.append(f"{b}/{m}")
            job_of[m] = md5_job[h]
        meta[b] = {"period_ps": period, "mapper_delay": delays, "source": picks, "job": job_of}
        print(b, "period", period, "distinct", len(md5_job), "of", len(picks), flush=True)
    os.makedirs(PR, exist_ok=True)
    old = json.load(open(f"{PR}/meta.json")) if os.path.exists(f"{PR}/meta.json") else {}
    old.update(meta)
    json.dump(old, open(f"{PR}/meta.json", "w"), indent=1)
    open(f"{PR}/jobs.lst", "w").write("\n".join(jobs) + "\n")
    print(len(jobs), "jobs")


if __name__ == "__main__":
    main()
