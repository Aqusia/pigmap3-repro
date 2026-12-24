#!/usr/bin/env python3
"""Other logic representations (SOP / ESOP / XAG / MIG / XMG rewriting) and another mapper (emap), before and after ABC's fixed 8 steps.

A flow is `structure>structure>...|mapper`. Every netlist is sized the same way and checked with cec against the benchmark.
  est [circuit...]   map and size every flow           -> cmp21/<circuit>/<flow>/{raw.v,sta.json}
  recheck            longer equivalence check for results left open
  table              estimated delay (sized STA, no wires) -> results_s21/estimated.{csv,md}
Needs build/bin/restructure (experiments/src/build.sh). JOBS = parallel runs, CEC_T = seconds per equivalence check.
"""
import csv, json, math, os, re, statistics as st, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
E = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.dirname(E); C = f"{E}/cmp21"; O = f"{E}/results_s21"
ABC, TOOL, GEN, LIB = f"{R}/build/lib/abc/abc", f"{R}/build/bin/restructure", f"{R}/lib_asap7/asap7_ff.genlib", f"{R}/lib_asap7/asap7_ff.lib"
SEEN = ["bar", "sin", "arbiter", "voter", "square", "multiplier", "log2", "mem_ctrl"]        # the 8 steps were chosen on these
HELD = ["adder", "max", "cavlc", "ctrl", "dec", "i2c", "int2float", "priority", "router", "sqrt", "div"]
SIZE = "topo; buffer -p; topo; upsize; dnsize"
SIZE3 = "topo; buffer -p -G 200; topo; upsize -W 5 -R 2 -J 200 -B 5; dnsize -I 5; upsize -W 5 -R 2 -J 200; dnsize -I 5; upsize -W 1 -R 10 -J 200; dnsize -I 5"     # set 50 of s25_sizing.py
if os.environ.get("SIZING") == "3": SIZE = SIZE3
R1 = "if -g -K 6; strash; if -x -K 6; strash; refactor; refactor -z; balance; rewrite; rewrite -z; balance"
AB = {"f8": f"{R1}; {R1}; strash", "r1": f"{R1}; strash"}                                       # ABC structure steps
MAP = {"map": "strash; map", "dch": "strash; dch; map", "emo": "; ".join(["st; if -g -K 6 -C 8; st; dch; map"] * 4),
       "orfs": "&get -n; &st; &dch; &nf; " + "&st; &syn2; &if -g -K 6; &synch2; &nf; " * 5 + "&put"}
MT = ["sop", "esop", "xagbal", "xag", "mig", "xmg"]                                             # mockturtle structure steps
BASE = ["|dch", "|emo", "|orfs", "f8|dch"]
FLOWS = BASE + [f"{m}|dch" for m in MT] + [f"{m}>f8|dch" for m in MT] + [f"f8>{m}|dch" for m in MT] + \
    ["|map", "|emap", "f8|map", "f8|emap", "xag|map", "xag|emap", "f8>xag|emap"]
if os.environ.get("FLOWS"): FLOWS = os.environ["FLOWS"].split()
name = lambda f: f.replace(">", "_").replace("|", "-") if f[0] != "|" else "orig" + f.replace("|", "-")


def sh(cmd, t=600):
    try: o = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=t, cwd=R).stdout.decode("utf8", "replace")
    except subprocess.TimeoutExpired: return "TIMEOUT"
    return re.sub(r"\x1b\[[0-9;]*m", "", o)


def structure(b, steps):
    """AIG after `steps`; intermediate results are shared between flows, so every prefix is computed once"""
    f = f"{R}/benchmarks/{b}.aig"
    for i in range(len(steps)):
        g = f"{C}/{b}/aig/{'_'.join(steps[:i + 1])}.aig"
        if not os.path.exists(g):
            tmp = f"{g[:-4]}.{os.getpid()}.{time.time_ns()}.aig"; s = steps[i]
            o = sh([ABC, "-c", f"read_aiger {f}; strash; {AB[s]}; write_aiger {tmp}"]) if s in AB else sh([TOOL, s, f, tmp])
            if not os.path.exists(tmp): raise RuntimeError(f"{s}: {o[-200:]}")
            os.replace(tmp, g)
        f = g
    return f


def one(t):
    b, fl = t; d = f"{C}/{b}/{name(fl)}"; os.makedirs(d, exist_ok=True); os.makedirs(f"{C}/{b}/aig", exist_ok=True)
    if os.path.exists(f"{d}/sta.json"): return b, fl, json.load(open(f"{d}/sta.json"))
    t0 = time.time(); steps, m = fl.split("|"); a = structure(b, [s for s in steps.split(">") if s]); raw = f"{d}/raw.v"
    if m == "emap": o = sh([TOOL, "emap", a, raw, GEN])
    else: o = sh([ABC, "-c", f"read_genlib {GEN}; read_aiger {a}; {MAP[m]}; topo; write_verilog {raw}"])
    if not os.path.exists(raw): raise RuntimeError(o[-200:])
    s = {"map_s": round(time.time() - t0, 1)}
    for k, pre in (("mapped", "topo"), ("sized", SIZE)):
        o = sh([ABC, "-c", f"read_lib -w {LIB}; read -m {raw}; {pre}; write_verilog {d}/{k}.v; topo; stime"])
        x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", o); s[k] = [float(x[-1][1]), float(x[-1][0])]
    q = sh([ABC, "-c", f"read_genlib {GEN}; read -m {raw}; strash; write_aiger {d}/cec.aig; cec -n {d}/cec.aig {R}/benchmarks/{b}.aig"], int(os.environ.get("CEC_T", 60)))
    s["cec"] = "ok" if "Networks are equivalent" in q else "BAD" if "NOT EQUIVALENT" in q.upper() else "open"
    json.dump(s, open(f"{d}/sta.json", "w")); return b, fl, s


def recheck(t):
    """second, longer equivalence check (`&cec`) for results the first one left open"""
    b, f = t; d = f"{C}/{b}/{name(f)}"; s = json.load(open(f"{d}/sta.json"))
    q = sh([ABC, "-c", f"&r {d}/cec.aig; &cec {R}/benchmarks/{b}.aig"], int(os.environ.get("CEC_T", 480)))
    s["cec"] = "ok" if "Networks are equivalent" in q else "BAD" if "NOT EQUIVALENT" in q.upper() else "open"
    json.dump(s, open(f"{d}/sta.json", "w")); return b, f, s["cec"], q.strip()[-90:]


def table():
    D = {}
    for b in SEEN + HELD:
        for f in FLOWS:
            p = f"{C}/{b}/{name(f)}/sta.json"
            if os.path.exists(p): D[b, f] = json.load(open(p))
    os.makedirs(O, exist_ok=True)
    with open(f"{O}/estimated.csv", "w") as h:
        w = csv.writer(h); w.writerow("circuit group flow mapped_delay mapped_area sized_delay sized_area equivalent seconds".split())
        for (b, f), s in D.items(): w.writerow([b, "seen" if b in SEEN else "held", f, *s["mapped"], *s["sized"], s["cec"], s["map_s"]])
    gm = lambda v: f"{(math.exp(st.mean(map(math.log, v))) - 1) * 100:+.1f}%"
    md = ["# Estimated delay (sized STA, no wires) against the fixed 8 steps (`f8|dch`)", "", "| flow | seen 8 | held-out | all: delay | median | better/tie/worse | area | circuits |", "|---" * 8 + "|"]
    for f in FLOWS:
        B = [b for b in SEEN + HELD if (b, f) in D and (b, "f8|dch") in D]; q = lambda S, i=0: [D[b, f]["sized"][i] / D[b, "f8|dch"]["sized"][i] for b in B if b in S]
        if not q(SEEN) or not q(HELD): continue
        a = q(B); w, l = sum(x < .99 for x in a), sum(x > 1.01 for x in a)
        md.append(f"| `{f}` | {gm(q(SEEN))} | {gm(q(HELD))} | {gm(a)} | {(st.median(a) - 1) * 100:+.1f}% | {w}/{len(a) - w - l}/{l} | {gm(q(B, 1))} | {len(B)} |")
    pf = lambda b, F: min(D[b, f]["sized"][0] for f in F if (b, f) in D)
    B = [b for b in SEEN + HELD if all((b, f) in D for f in BASE)]
    md += ["", "Best of several flows, picked by the estimate, against the best of the four known recipes (`" + "`, `".join(BASE) + "`):", ""]
    for l, F in (("+ all new structures", [f for f in FLOWS if f.endswith("|dch") and any(m in re.split(r"[>|]", f) for m in MT)]), *((f"+ `{f}`", [f]) for f in FLOWS if f not in BASE)):
        r = [pf(b, BASE + F) / pf(b, BASE) for b in B]; md.append(f"- {l}: {gm(r)}, better on {sum(x < .99 for x in r)} of {len(B)}")
    md += ["", f"Equivalence: {sum(s['cec'] == 'ok' for s in D.values())} proved, {sum(s['cec'] == 'open' for s in D.values())} not finished in time, {sum(s['cec'] == 'BAD' for s in D.values())} failed."]
    open(f"{O}/estimated.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1] == "table": table(); sys.exit()
    if sys.argv[1] == "recheck":
        T = [(b, f) for b in SEEN + HELD for f in FLOWS if os.path.exists(p := f"{C}/{b}/{name(f)}/sta.json") and json.load(open(p))["cec"] == "open"]
        with ThreadPoolExecutor(int(os.environ.get("JOBS", 6))) as ex:
            for x in ex.map(recheck, T): print(*x, flush=True)
        sys.exit()
    B = sys.argv[2:] or SEEN + HELD
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 8))) as ex:
        for b, f, r in [(b, f, ex.submit(one, (b, f))) for b in B for f in FLOWS]:
            try: r = r.result()[2]; print(b, f, r["sized"], r["cec"], r["map_s"], flush=True)
            except Exception as e: print("FAILED", b, f, type(e).__name__, str(e)[-160:].replace("\n", " "), flush=True)
