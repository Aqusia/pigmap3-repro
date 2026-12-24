#!/usr/bin/env python3
"""Build ORFS jobs for the post-route check: one P&R run per (bench, method netlist).

Methods: dp, dp_repair (no search), pile (best of the 4 single-pile runs),
random_s1..5, mcts_orig_s1..5 (best netlist each run found).
Clock: virtual clock, period = 0.8 x the smallest mapper delay among these netlists
(so every netlist is timing-critical and ORFS repair works on all of them).
Writes postroute/<bench>/<method>/{netlist.v,top.sdc,config.mk} and postroute/jobs.lst.
"""
import json, os, re, sys

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PR = f"{W}/postroute"
BENCH = sys.argv[1:] or ["ctrl", "int2float", "router", "cavlc", "dec", "priority", "i2c", "adder", "max"]
SEEDS = [1, 2, 3, 4, 5]
SCALE = 0.8


def best_delay(run):
    for line in open(f"{W}/runs/{run}/run.log", errors="replace"):
        if line.startswith("BEST delay="):
            return float(line.split("=")[1].split()[0])


def netlist(run):
    f = f"{W}/runs/{run}/best.v"
    return f if os.path.exists(f) else f"{W}/runs/{run}/temp.v"


def fix_consts(text):
    text = re.sub(r"_const0_(\s+\w+)\(\s*\.z\s*\(", r"TIELOx1_ASAP7_75t_R\1( .L (", text)
    return re.sub(r"_const1_(\s+\w+)\(\s*\.z\s*\(", r"TIEHIx1_ASAP7_75t_R\1( .H (", text)


def main():
    jobs, meta = [], {}
    for b in BENCH:
        picks = {"dp": f"{b}/dp_s0", "dp_repair": f"{b}/dp_repair_s0"}
        piles = {k: best_delay(f"{b}/fixed_a{k}_s0") for k in range(4)}
        k = min(piles, key=piles.get)
        picks["pile"] = f"{b}/fixed_a{k}_s0"
        for s in SEEDS:
            picks[f"random_s{s}"] = f"{b}/random_s{s}"
            picks[f"mcts_orig_s{s}"] = f"{b}/mcts_orig_s{s}"
        delays = {m: best_delay(r) for m, r in picks.items()}
        period = round(SCALE * min(delays.values()), 1)
        meta[b] = {"period_ps": period, "mapper_delay": delays, "source": picks}
        for m, run in picks.items():
            d = f"{PR}/{b}/{m}"
            os.makedirs(d, exist_ok=True)
            open(f"{d}/netlist.v", "w").write(fix_consts(open(netlist(run)).read()))
            open(f"{d}/top.sdc", "w").write(
                f"create_clock -name clk -period {period}\n"
                "set_input_delay 0 -clock clk [all_inputs]\n"
                "set_output_delay 0 -clock clk [all_outputs]\n")
            open(f"{d}/config.mk", "w").write(f"""export PLATFORM          = asap7
export DESIGN_NAME       = top
export DESIGN_NICKNAME   = {b}
export FLOW_VARIANT      = {m}
export VERILOG_FILES     = /work/postroute/{b}/{m}/netlist.v
export SYNTH_NETLIST_FILES = /work/postroute/{b}/{m}/netlist.v
export SDC_FILE          = /work/postroute/{b}/{m}/top.sdc
export CORE_UTILIZATION  = 40
export CORE_ASPECT_RATIO = 1
export CORE_MARGIN       = 2
export PLACE_DENSITY     = 0.60
export TNS_END_PERCENT   = 100
export GPL_PLACE_IOS     = 1
""")
            jobs.append(f"{b}/{m}")
    os.makedirs(PR, exist_ok=True)
    old = json.load(open(f"{PR}/meta.json")) if os.path.exists(f"{PR}/meta.json") else {}
    old.update(meta)
    json.dump(old, open(f"{PR}/meta.json", "w"), indent=1)
    open(f"{PR}/jobs.lst", "w").write("\n".join(jobs) + "\n")
    print(len(jobs), "jobs;", {b: meta[b]["period_ps"] for b in meta})


if __name__ == "__main__":
    main()
