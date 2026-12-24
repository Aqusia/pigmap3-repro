#!/usr/bin/env python3
"""Collect every netlist the searches evaluated (runs3/<b>/nw/<variant>_s<k>/R*.v) plus the no-search
netlists (dp, dp_repair from runs2), dedupe by content per bench, and set each up for scoring:
cand/<b>/c<k>/{netlist.v, top.sdc, config.mk, coord.*.pos}; cand/<b>/index.json maps c<k> -> sources.
Usage: cand_gen.py <bench...>
"""
import glob, hashlib, json, os, re, subprocess, sys

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = f"{W}/cand"


def fix_consts(text):
    text = re.sub(r"_const0_(\s+\w+)\(\s*\.z\s*\(", r"TIELOx1_ASAP7_75t_R\1( .L (", text)
    return re.sub(r"_const1_(\s+\w+)\(\s*\.z\s*\(", r"TIEHIx1_ASAP7_75t_R\1( .H (", text)


def main():
    meta = json.load(open(f"{W}/postroute2/meta.json"))
    jobs = []
    for b in sys.argv[1:]:
        P = meta[b]["period_ps"]
        srcs = [(f"nosearch/{m}", f"{W}/runs2/{b}/nw/{m}_s0/temp.v") for m in ("dp", "dp_repair")]
        for f in sorted(glob.glob(f"{W}/runs3/{b}/nw/*_s*/R*.v")):
            run = f.split("/")[-2]
            srcs.append((f"{run}/{os.path.basename(f)[:-2]}", f))
        index, by_md5 = {}, {}
        for src, f in srcs:
            text = fix_consts(open(f).read())
            h = hashlib.md5(text.encode()).hexdigest()
            if h not in by_md5:
                c = f"c{len(by_md5)}"
                by_md5[h] = c
                d = f"{C}/{b}/{c}"
                os.makedirs(d, exist_ok=True)
                open(f"{d}/netlist.v", "w").write(text)
                open(f"{d}/top.sdc", "w").write(
                    f"create_clock -name clk -period {P}\nset_input_delay 0 -clock clk [all_inputs]\n"
                    "set_output_delay 0 -clock clk [all_outputs]\n")
                open(f"{d}/config.mk", "w").write(f"""export PLATFORM          = asap7
export DESIGN_NAME       = top
export DESIGN_NICKNAME   = {b}
export FLOW_VARIANT      = {c}
export VERILOG_FILES     = /work/cand/{b}/{c}/netlist.v
export SYNTH_NETLIST_FILES = /work/cand/{b}/{c}/netlist.v
export SDC_FILE          = /work/cand/{b}/{c}/top.sdc
export CORE_UTILIZATION  = 40
export CORE_ASPECT_RATIO = 1
export CORE_MARGIN       = 2
export PLACE_DENSITY     = 0.60
export TNS_END_PERCENT   = 100
export GPL_PLACE_IOS     = 1
export LEC_CHECK         = 0
""")
                subprocess.run(["python3", f"{W}/scripts/coord_pos.py", b, f"{d}/netlist.v", f"{d}/coord"],
                               stdout=subprocess.DEVNULL, check=True)
                jobs.append(f"{b}/{c}")
            index.setdefault(by_md5[h], {"md5": h, "sources": []})["sources"].append(src)
        json.dump({"period_ps": P, "cands": index}, open(f"{C}/{b}/index.json", "w"), indent=1)
        print(b, len(srcs), "netlists,", len(by_md5), "distinct", flush=True)
    with open(f"{C}/jobs.lst", "a") as f:
        f.write("\n".join(jobs) + "\n")


if __name__ == "__main__":
    main()
