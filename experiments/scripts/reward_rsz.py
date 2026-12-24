#!/usr/bin/env python3
"""External reward for phyLS (PIGMAP_REWARD_CMD): sizing-aware Poracle estimate of one netlist.

Usage: reward_rsz.py <netlist.v>      env: PIGMAP_BENCH (bench name)
Steps: TIE cells for constants -> Poracle positions (coord_pos.py) -> ORFS synth (netlist import) ->
OpenROAD: cells at Poracle positions, repair_design + repair_timing, placement parasitics, STA
(scripts/sta_est.tcl, stage coord_rsz). Prints the delay (clock period - WNS, ps) as the last line.
Runs in a private work dir next to the netlist; removed afterwards. Must live under experiments/ (mounted at /work).
"""
import json, os, re, shutil, subprocess, sys, uuid

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMAGE = "docker.io/openroad/orfs:26Q4-615-g8ba54e723"


def fix_consts(text):
    text = re.sub(r"_const0_(\s+\w+)\(\s*\.z\s*\(", r"TIELOx1_ASAP7_75t_R\1( .L (", text)
    return re.sub(r"_const1_(\s+\w+)\(\s*\.z\s*\(", r"TIEHIx1_ASAP7_75t_R\1( .H (", text)


def main():
    net = os.path.abspath(sys.argv[1])
    b = os.environ["PIGMAP_BENCH"]
    P = json.load(open(f"{W}/postroute2/meta.json"))[b]["period_ps"]
    tag = "e" + uuid.uuid4().hex[:10]
    d = f"{os.path.dirname(net)}/rsz_{tag}"
    os.makedirs(d)
    wd = "/work/" + os.path.relpath(d, W)          # same dir inside the container
    try:
        open(f"{d}/netlist.v", "w").write(fix_consts(open(net).read()))
        open(f"{d}/top.sdc", "w").write(f"create_clock -name clk -period {P}\nset_input_delay 0 -clock clk "
                                        "[all_inputs]\nset_output_delay 0 -clock clk [all_outputs]\n")
        open(f"{d}/config.mk", "w").write(f"""export PLATFORM = asap7
export DESIGN_NAME = top
export DESIGN_NICKNAME = {b}
export FLOW_VARIANT = {tag}
export VERILOG_FILES = {wd}/netlist.v
export SYNTH_NETLIST_FILES = {wd}/netlist.v
export SDC_FILE = {wd}/top.sdc
export CORE_UTILIZATION = 40
export CORE_ASPECT_RATIO = 1
export CORE_MARGIN = 2
export PLACE_DENSITY = 0.60
export TNS_END_PERCENT = 100
export GPL_PLACE_IOS = 1
export LEC_CHECK = 0
""")
        subprocess.run(["python3", f"{W}/scripts/coord_pos.py", b, f"{d}/netlist.v", f"{d}/coord"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        inner = (f"cd /OpenROAD-flow-scripts/flow && export WORK_HOME={wd}/work NUM_CORES=2 POS_DIR={wd} && "
                 f"make DESIGN_CONFIG={wd}/config.mk synth > {wd}/synth.log 2>&1 && "
                 f"STAGE=coord_rsz OUT={wd}/sta.txt make DESIGN_CONFIG={wd}/config.mk run "
                 f"RUN_SCRIPT=/work/scripts/sta_est.tcl RUN_LOG_NAME_STEM=sta > {wd}/sta.log 2>&1")
        subprocess.run(["podman", "run", "--rm", "-v", f"{W}:/work", IMAGE, "bash", "-c", inner],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        wns = float(dict(l.split()[:2] for l in open(f"{d}/sta.txt") if l.strip())["wns"])
        print(P - wns)
    except Exception as e:  # phyLS falls back to its own delay when nothing numeric is printed
        print(f"reward_rsz failed: {e}", file=sys.stderr)
    finally:
        if not os.environ.get("KEEP_RSZ"):
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    main()
