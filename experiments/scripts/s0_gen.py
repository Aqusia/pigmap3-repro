#!/usr/bin/env python3
"""Stage 0: does any other mapping knob give netlists that route clearly better than PigMap's no-search DP(+repair)?

Usage: s0_gen.py [bench...]   -> stage0/<b>/<knob>/{netlist.v,top.sdc,config.mk,gen.log} + stage0/prjobs.lst
Knobs (no search; one netlist each, checked with ABC cec against the AIG):
  g100_dpr, g400_dpr  PigMap DP + repair with the genlib rebuilt at ABC gain 100 / 400 (default library = gain 200)
  dpr_size            PigMap DP + repair, then ABC buffer -p; upsize; dnsize (pre-sized with the full liberty)
  abc_map             ABC strash; map                         (same 77-gate genlib as PigMap)
  abc_dch_map         ABC strash; dch; map                    (structural choices)
  abc_dch_nf          ABC &dch; &nf                           (newer mapper, with choices)
  abc_dch_mapD        ABC strash; dch; map -D 1.15 x (delay of abc_dch_map)   (delay slack given to area recovery)
  abc_dch_map_size    abc_dch_map, then ABC buffer -p; upsize; dnsize
P&R: same ORFS config as postroute2/<b>/dp_repair, 3 placement seeds (0 = ORFS default, 2, 3).
"""
import os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABC = f"{W}/phyLS/build/lib/abc/abc"
PHYLS = f"{W}/phyLS/build/bin/phyLS"
LIB = f"{W}/lib/asap7_ff.lib"
GENLIB = f"{W}/lib/asap7_ff.genlib"
BENCH = ["bar", "sin", "arbiter", "voter", "square", "multiplier", "log2", "mem_ctrl"]
SIZE = "topo; buffer -p; topo; upsize; dnsize"


def sh(cmd, log, env=None, cwd=None):
    with open(log, "a") as f:
        f.write(f"$ {cmd if isinstance(cmd, str) else ' '.join(cmd)}\n"); f.flush()
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env, cwd=cwd, shell=isinstance(cmd, str))
    return r.returncode


def abc(script, log):
    return sh([ABC, "-c", script], log)


def genlib(g):
    out = f"{W}/lib/asap7_ff_g{g}.genlib"
    if not os.path.exists(out):
        tmp = out + ".tmp"
        subprocess.run([ABC, "-c", f"read_lib -w {LIB}; dump_genlib -M 1 -G {g} {tmp}"], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        text = open(tmp).read()
        open(out, "w").write(re.sub(r"\n\.end\s*$", "\n", text))
        os.remove(tmp)
    return out


def normalize(src, dst):
    """ABC Verilog -> module `top`, ports renamed x<i> / y<i> in declaration order (as in PigMap's netlists)."""
    text = open(src).read()
    ins = [t.strip() for d in re.findall(r"\binput\s+([^;]*);", text) for t in d.split(",") if t.strip()]
    outs = [t.strip() for d in re.findall(r"\boutput\s+([^;]*);", text) for t in d.split(",") if t.strip()]
    ren = {n: f"x{i}" for i, n in enumerate(ins)}
    ren.update({n: f"y{i}" for i, n in enumerate(outs)})
    text = re.sub(r"\bmodule\s+(\\\S+\s|[A-Za-z_][\w$]*)", "module top ", text, count=1)
    def sub(m):
        t = m.group(0); k = t.strip()
        return ren[k] + t[len(k):] if k in ren else t
    text = re.sub(r"(?<![.\w\\])(\\\S+\s|[A-Za-z_][\w$]*\b)", sub, text)
    open(dst, "w").write(text)
    return len(ins), len(outs)


def fix_consts(text):
    # ABC writes constant outputs as `assign y = 1'b1;` -> OpenROAD makes it a power net that cannot be routed
    text = re.sub(r"^\s*assign\s+(\w+)\s*=\s*1'b1\s*;", r"  TIEHIx1_ASAP7_75t_R tie_\1( .H (\1) );", text, flags=re.M)
    text = re.sub(r"^\s*assign\s+(\w+)\s*=\s*1'b0\s*;", r"  TIELOx1_ASAP7_75t_R tie_\1( .L (\1) );", text, flags=re.M)
    text = re.sub(r"_const0_(\s+\w+)\(\s*\.z\s*\(", r"TIELOx1_ASAP7_75t_R\1( .L (", text)
    return re.sub(r"_const1_(\s+\w+)\(\s*\.z\s*\(", r"TIEHIx1_ASAP7_75t_R\1( .H (", text)


def pigmap_dpr(b, d, gl, log):
    env = dict(os.environ, PIGMAP_MODE="dp_repair")
    for k in ("PIGMAP_WIRE_LIB", "PIGMAP_REWARD_CMD"):
        env.pop(k, None)
    t = f"{d}/pm"
    os.makedirs(t, exist_ok=True)
    sh([PHYLS, "-c", f"read_genlib {gl}; read_aiger {W}/bench/{b}.aig; "
        f"imap --flow released -l {LIB} -d {W}/bench/{b}.def -r {t}/best.v -t {t}"], log, env=env, cwd=t)
    return f"{t}/temp.v"


def make(b, knob):
    d = f"{W}/stage0/{b}/{knob}"
    if os.path.exists(f"{d}/netlist.v"):
        return f"{b}/{knob} exists"
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    log = f"{d}/gen.log"; aig = f"{W}/bench/{b}.aig"; raw = f"{d}/raw.v"
    if knob in ("g100_dpr", "g400_dpr"):
        gl = genlib(int(knob[1:4]))
        shutil.copy(pigmap_dpr(b, d, gl, log), raw)
        abc(f"read_genlib {gl}; read -m {raw}; cec -n {aig}", log)
    elif knob == "dpr_size":
        shutil.copy(f"{W}/runs2/{b}/nw/dp_repair_s0/temp.v", f"{d}/pm.v")   # the PigMap DP+repair netlist routed before
        abc(f"read_lib -w {LIB}; read -m {d}/pm.v; {SIZE}; write_verilog {raw}; cec -n {aig}", log)
    elif knob == "abc_map":
        abc(f"read_genlib {GENLIB}; read_aiger {aig}; strash; map; topo; write_verilog {raw}; cec -n {aig}", log)
    elif knob == "abc_dch_map":
        abc(f"read_genlib {GENLIB}; read_aiger {aig}; strash; dch; map; topo; write_verilog {raw}; cec -n {aig}", log)
    elif knob == "abc_dch_nf":
        abc(f"read_genlib {GENLIB}; read_aiger {aig}; &get -n; &dch; &nf; &put; topo; write_verilog {raw}; cec -n {aig}", log)
    elif knob == "abc_dch_mapD":
        abc(f"read_genlib {GENLIB}; read_aiger {aig}; strash; dch; map; print_stats", log)
        dl = float(re.findall(r"delay\s*=\s*([\d.]+)", open(log).read())[-1])
        abc(f"read_genlib {GENLIB}; read_aiger {aig}; strash; dch; map -D {dl * 1.15:.2f}; topo; "
            f"write_verilog {raw}; cec -n {aig}", log)
    elif knob == "abc_dch_map_size":
        abc(f"read_genlib {GENLIB}; read_aiger {aig}; strash; dch; map; topo; write_verilog {d}/m.v", log)
        abc(f"read_lib -w {LIB}; read -m {d}/m.v; {SIZE}; write_verilog {raw}; cec -n {aig}", log)
    lg = open(log).read()
    if not os.path.exists(raw) or "Networks are equivalent" not in lg:
        return f"{b}/{knob} FAILED (see {log})"
    ni, no = normalize(raw, f"{d}/norm.v")
    open(f"{d}/netlist.v", "w").write(fix_consts(open(f"{d}/norm.v").read()))
    P = None
    for l in open(f"{W}/postroute2/{b}/dp_repair/top.sdc"):
        if l.startswith("create_clock"):
            P = l.split("-period")[1].split()[0]
    open(f"{d}/top.sdc", "w").write(open(f"{W}/postroute2/{b}/dp_repair/top.sdc").read())
    cfg = open(f"{W}/postroute2/{b}/dp_repair/config.mk").read()
    cfg = cfg.replace(f"/work/postroute2/{b}/dp_repair/", f"/work/stage0/{b}/{knob}/")
    cfg = re.sub(r"FLOW_VARIANT\s*=.*", f"FLOW_VARIANT      = {knob}", cfg)
    open(f"{d}/config.mk", "w").write(cfg)
    cells = len(re.findall(r"_ASAP7_75t_R\s+\S+\s*\(", open(f"{d}/netlist.v").read()))
    return f"{b}/{knob} ok  pi={ni} po={no} cells={cells} period={P}"


KNOBS = ["g100_dpr", "g400_dpr", "dpr_size", "abc_map", "abc_dch_map", "abc_dch_nf", "abc_dch_mapD", "abc_dch_map_size"]


def main():
    benches = sys.argv[1:] or BENCH
    for g in (100, 400):
        genlib(g)
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 16))) as ex:
        for r in ex.map(lambda bk: make(*bk), [(b, k) for b in benches for k in KNOBS]):
            print(r, flush=True)
    lines = [f"stage0 {b}/{k} {s}" for b in benches for k in KNOBS
             if os.path.exists(f"{W}/stage0/{b}/{k}/netlist.v") for s in (0, 2, 3)]
    open(f"{W}/stage0/prjobs.lst", "w").write("\n".join(lines) + "\n")
    print(len(lines), "P&R jobs")


if __name__ == "__main__":
    main()
