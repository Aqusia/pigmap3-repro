#!/usr/bin/env python3
"""Sizing-aware estimator inside ABC (cheap enough to call from the mapper).

For every routed job of a postroute dir, read the mapped netlist into ABC and record the STA delay
  abc_buf  : after `buffer -p` (fanout buffering)
  abc_size : after `buffer -p; upsize; dnsize` (gate sizing, no wires)
Writes <pr>/<bench>/<job>/sta_abc_{buf,size}.txt as "wns <period - delay>" (same format as the OpenROAD stages).
Usage: est_abc.py postroute|postroute2 [jobs]
"""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ABC = f"{W}/phyLS/build/lib/abc/abc"
LIB = f"{W}/lib/asap7_ff.lib"
DELAY = re.compile(r"Delay =\s+([\d.]+) ps")


def source_netlist(pr, src):
    runs = "runs" if pr == "postroute" else "runs2"
    for f in ("best.v", "temp.v"):
        p = f"{W}/{runs}/{src}/{f}"
        if os.path.exists(p):
            return p


def one(args):
    pr, b, job, src, period = args
    d = f"{W}/{pr}/{b}/{job}"
    if os.path.exists(f"{d}/sta_abc_size.txt"):
        return
    net = source_netlist(pr, src)
    cmd = f"read_lib -w {LIB}; read -m {net}; topo; stime; buffer -p; topo; stime; upsize; dnsize; stime"
    out = subprocess.run([ABC, "-c", cmd], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, universal_newlines=True).stdout
    ds = [float(x) for x in DELAY.findall(out)]
    if len(ds) < 3:
        print("FAIL", b, job, ds, flush=True); return
    for name, v in (("abc_buf", ds[1]), ("abc_size", ds[2])):
        open(f"{d}/sta_{name}.txt", "w").write(f"wns {period - v}\n")
    print(b, job, ds, flush=True)


def main():
    pr = sys.argv[1]
    meta = json.load(open(f"{W}/{pr}/meta.json"))
    jobs = []
    for b, mt in meta.items():
        job_of = mt.get("job") or {m: m for m in mt["source"]}
        seen = set()
        for m, job in job_of.items():
            if job in seen or not os.path.exists(f"{W}/{pr}/{b}/{job}/make.log"):
                continue
            seen.add(job)
            jobs.append((pr, b, job, mt["source"][job if job in mt["source"] else m], mt["period_ps"]))
    with ThreadPoolExecutor(int(os.environ.get("JOBS", "8"))) as ex:
        list(ex.map(one, jobs))


if __name__ == "__main__":
    main()
