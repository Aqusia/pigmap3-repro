#!/usr/bin/env python3
"""Stage 3a: is there room in choosing cell sizes? (ceiling of sizing moves, before building them into the search)

Base netlist per bench = PigMap no search on ABC's structure (stage1/<b>/dm_ns), the same one every time.
It is sized in different ways; each result is checked with ABC cec and routed with 3 placement seeds.
  (stage1)  none       not sized                                  (stage1/<b>/dm_ns)
  (stage1)  abc        topo; buffer -p; topo; upsize; dnsize      (stage1/<b>/dm_ns_size, the default so far)
  abc_g200   buffer -p -G 200 (stronger buffering/sizing), then upsize; dnsize
  abc_g500   buffer -p -G 500 (weaker), then upsize; dnsize
  abc_wide   buffer -p; upsize -W 10 -R 30 (wider critical window, more nodes per step); dnsize
  abc_nodn   buffer -p; upsize (no downsizing afterwards)
  abc_n6     buffer -p -N 6 (fanout limit 6); upsize; dnsize
  or_rsz     OpenROAD repair_design + repair_timing with the cells at their Poracle positions (wire-aware),
             the sized netlist written out (scripts/sta_est.tcl coord_rsz + SIZED_V)

Usage: s4_gen.py jobs   -> stage4/<b>/<v>/ + stage4/prjobs.lst
       s4_gen.py report -> results_s4/summary.md
"""
import json, math, os, re, shutil, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import BENCH, LIB, abc, normalize, fix_consts  # noqa: E402
from s0_report import rd  # noqa: E402
from s1_gen import gm, wtl  # noqa: E402

IMAGE = "docker.io/openroad/orfs:26Q4-615-g8ba54e723"
META = json.load(open(f"{W}/postroute2/meta.json"))
ABCV = {
    "abc_g200": "topo; buffer -p -G 200; topo; upsize; dnsize",
    "abc_g500": "topo; buffer -p -G 500; topo; upsize; dnsize",
    "abc_wide": "topo; buffer -p; topo; upsize -W 10 -R 30; dnsize",
    "abc_nodn": "topo; buffer -p; topo; upsize",
    "abc_n6":   "topo; buffer -p -N 6; topo; upsize; dnsize",
}
VARIANTS = list(ABCV) + ["or_rsz"]


def or_size(b, d, log):
    """OpenROAD sizing at Poracle positions -> d/raw.v"""
    P = META[b]["period_ps"]
    src = f"{W}/stage1/{b}/dm_ns/netlist.v"
    os.makedirs(f"{d}/or", exist_ok=True)
    wd = "/work/" + os.path.relpath(f"{d}/or", W)
    shutil.copy(src, f"{d}/or/netlist.v")
    shutil.copy(f"{W}/stage1/{b}/dm_ns/top.sdc", f"{d}/or/top.sdc")
    open(f"{d}/or/config.mk", "w").write(f"""export PLATFORM = asap7
export DESIGN_NAME = top
export DESIGN_NICKNAME = {b}
export FLOW_VARIANT = or_rsz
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
    r = subprocess.run(["python3", f"{W}/scripts/coord_pos.py", f"{b}_dm", f"{d}/or/netlist.v", f"{d}/or/coord"],
                       stdout=open(log, "a"), stderr=subprocess.STDOUT)
    if r.returncode:
        return
    inner = (f"cd /OpenROAD-flow-scripts/flow && export WORK_HOME={wd}/work NUM_CORES=4 POS_DIR={wd} && "
             f"make DESIGN_CONFIG={wd}/config.mk synth > {wd}/synth.log 2>&1 && "
             f"STAGE=coord_rsz OUT={wd}/sta.txt SIZED_V={wd}/sized.v make DESIGN_CONFIG={wd}/config.mk run "
             f"RUN_SCRIPT=/work/scripts/sta_est.tcl RUN_LOG_NAME_STEM=sta > {wd}/sta.log 2>&1")
    subprocess.run(["podman", "run", "--rm", "-v", f"{W}:/work", IMAGE, "bash", "-c", inner],
                   stdout=open(log, "a"), stderr=subprocess.STDOUT)
    if os.path.exists(f"{d}/or/sized.v"):
        shutil.copy(f"{d}/or/sized.v", f"{d}/raw.v")


def make(b, v):
    d = f"{W}/stage4/{b}/{v}"
    if os.path.exists(f"{d}/netlist.v"):
        return f"{b}/{v} exists"
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    log = f"{d}/gen.log"; aig = f"{W}/bench/{b}.aig"; raw = f"{d}/raw.v"
    if v in ABCV:
        abc(f"read_lib -w {LIB}; read -m {W}/stage1/{b}/dm_ns/pm.v; {ABCV[v]}; write_verilog {raw}; cec -n {aig}", log)
    else:
        or_size(b, d, log)
        if os.path.exists(raw):
            # OpenROAD keeps the port names (x<i>/y<j>) but sorts them: compare by name with the unsized netlist,
            # TIE cells turned back into constants for ABC
            tie = re.sub(r"TIEHIx1_ASAP7_75t_R\s+\S+\s*\(\s*\.H\s*\(\s*(\w+)\s*\)\s*\)\s*;", r"assign \1 = 1'b1;",
                         open(raw).read())
            tie = re.sub(r"TIELOx1_ASAP7_75t_R\s+\S+\s*\(\s*\.L\s*\(\s*(\w+)\s*\)\s*\)\s*;", r"assign \1 = 1'b0;", tie)
            open(f"{d}/cec.v", "w").write(tie)
            abc(f"read_lib -w {LIB}; read -m {d}/cec.v; cec {W}/stage1/{b}/dm_ns/norm.v", log)
    if not os.path.exists(raw) or "Networks are equivalent" not in open(log, errors="replace").read():
        return f"{b}/{v} FAILED (see {log})"
    if v in ABCV:
        normalize(raw, f"{d}/norm.v")
    else:
        shutil.copy(raw, f"{d}/norm.v")
    open(f"{d}/netlist.v", "w").write(fix_consts(open(f"{d}/norm.v").read()))
    shutil.copy(f"{W}/stage1/{b}/dm_ns/top.sdc", f"{d}/top.sdc")
    cfg = open(f"{W}/stage1/{b}/dm_ns/config.mk").read()
    cfg = cfg.replace(f"/work/stage1/{b}/dm_ns/", f"/work/stage4/{b}/{v}/")
    cfg = re.sub(r"FLOW_VARIANT\s*=.*", f"FLOW_VARIANT      = {v}", cfg)
    open(f"{d}/config.mk", "w").write(cfg)
    cells = len(re.findall(r"_ASAP7_75t_R\s+\S+\s*\(", open(f"{d}/netlist.v").read()))
    return f"{b}/{v} ok cells={cells}"


def jobs():
    todo = [(b, v) for b in BENCH for v in VARIANTS]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 16))) as ex:
        for r in ex.map(lambda t: make(*t), todo):
            print(r, flush=True)
    order = ["log2", "mem_ctrl", "multiplier", "square", "voter", "sin", "arbiter", "bar"]
    lines = [f"stage4 {b}/{v} {s}" for b in order for v in VARIANTS
             if os.path.exists(f"{W}/stage4/{b}/{v}/netlist.v") for s in (0, 2, 3)]
    open(f"{W}/stage4/prjobs.lst", "w").write("\n".join(lines) + "\n")
    print(len(lines), "P&R jobs")


def report():
    cols = ["none", "abc"] + VARIANTS
    md = ["# Stage 3a: room in choosing cell sizes (PigMap no search on ABC structure, sized different ways)", "",
          "Route delay (ps) = period − WNS, mean over 3 placement seeds. Bold = best in the row. "
          "\"pick by seed 0\" = the variant that is best on seed 0, scored by its seeds 2, 3 (no selection luck).", "",
          "| bench | " + " | ".join(cols) + " | pick by seed 0 | ABC dch+map + size |", "|---" * (len(cols) + 3) + "|"]
    rows = {}
    for b in BENCH:
        P = META[b]["period_ps"]
        lg = lambda st_, k, sf=("_seed0", "_seed2", "_seed3"): rd(f"{W}/{st_}/work/logs/asap7/{b}/{k}", sf, P)
        val = {"none": lg("stage1", "dm_ns"), "abc": lg("stage1", "dm_ns_size")}
        s0 = {"none": lg("stage1", "dm_ns", ("_seed0", "_seed0")), "abc": lg("stage1", "dm_ns_size", ("_seed0", "_seed0"))}
        s23 = {"none": lg("stage1", "dm_ns", ("_seed2", "_seed3")), "abc": lg("stage1", "dm_ns_size", ("_seed2", "_seed3"))}
        for v in VARIANTS:
            val[v] = lg("stage4", v); s0[v] = lg("stage4", v, ("_seed0", "_seed0")); s23[v] = lg("stage4", v, ("_seed2", "_seed3"))
        ok = [k for k in cols if s0[k] is not None and s23[k] is not None]
        pick = s23[min(ok, key=lambda k: s0[k])] if ok else None
        r = [val[k] for k in cols] + [pick, lg("stage0", "abc_dch_map_size")]
        rows[b] = dict(zip(cols + ["pick", "ABC"], r))
        rows[b]["best"] = min((val[k] for k in VARIANTS + ["abc"] if val[k] is not None), default=None)
        lo = min(x for x in r[:len(cols)] if x is not None)
        f = lambda x: "–" if x is None else (f"**{x:.1f}**" if x == lo else f"{x:.1f}")
        md.append(f"| {b} | " + " | ".join(f(x) for x in r) + " |")
    comps = [(v, "abc", f"{v} vs abc (default sizing)") for v in VARIANTS] + [
        ("best", "abc", "best sizing per bench (3-seed oracle, slightly flattering) vs abc"),
        ("pick", "abc", "pick by seed 0, scored on seeds 2,3 vs abc"),
        ("pick", "ABC", "pick by seed 0 vs ABC dch+map + size")]
    md += ["", "| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |", "|---|---|---|---|---|"]
    for a, c, name in comps:
        p = [(rows[b][a], rows[b][c], b) for b in BENCH if rows[b][a] is not None and rows[b][c] is not None]
        if p:
            q = [(x, y) for x, y, b in p if b != "mem_ctrl"]
            p2 = [(x, y) for x, y, _ in p]
            md.append(f"| {name} | {gm(p2):+.1f}% | {wtl(p2)} | {len(p2)} | {gm(q):+.1f}% |")
    os.makedirs(f"{W}/results_s4", exist_ok=True)
    open(f"{W}/results_s4/summary.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    jobs() if sys.argv[1] == "jobs" else report()
