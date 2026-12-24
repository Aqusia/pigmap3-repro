#!/usr/bin/env python3
"""Does a structure search get better when its moves may leave the AIG?  Same start, same rule, same budget; only the move set differs.
  aig    16 ABC commands on the AIG
  mixed  the same 16 + SOP / ESOP / XAG / MIG / XMG rewriting (restructure) + `mix`: current and XAG-rewritten structure as choices
Start: the four known recipes (counted in the budget). Step: take the best state (70%) or one of the best five, apply a random move not
tried on it yet, map + size, keep it in the pool. Cost = delay of the sized netlist (ABC STA, no wires).
  run <budget> <seeds, e.g. 1,2,3> [circuit...]   -> cmp22/<circuit>/<set>_<seed>/{log.json,best.v,best.aig}
  OUT = other output folder, SIZING=3 = better sizing script, TEXTBOOK=1 = textbook architectures as extra starts, MOVES = only these sets
  table                                           -> results_s22/search.{csv,md}
"""
import csv, hashlib, json, math, os, random, re, shutil, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
import s21_represent as g
C, O = f"{g.E}/{os.environ.get('OUT', 'cmp22')}", f"{g.E}/results_s22"
AIG = {"ifg": "if -g -K 6; strash", "ifg8": "if -g -K 6 -C 8; strash", "ifx": "if -x -K 6; strash", "bal": "balance", "rw": "rewrite", "rwz": "rewrite -z", "rf": "refactor", "rfz": "refactor -z",
       "rs": "resub -K 8 -N 2", "dc2": "dc2", "dm": "dch; map; strash", "dma": "dch; map -a; strash", "dchif": "dch; if -g -K 6; strash", "syn2": "&get -n; &syn2; &put", "syn4": "&get -n; &syn4; &put", "speed": "if -K 6; speedup; if -K 6; strash"}
HET = g.MT + ["mix"]
SETS = {"aig": list(AIG), "mixed": list(AIG) + HET}
TEXTBOOK = {"adder": "sklansky koggestone brentkung hancarlson", "max": "onehot2 onehot3 onehot4 tournament4", "priority": "tree sklansky koggestone brentkung",
            **{b: "sklansky koggestone brentkung hancarlson" for b in ("square", "multiplier", "voter")}} if os.environ.get("TEXTBOOK") else {}      # extra starts from s24_arith.py gen
START = {"orig": ("", "dch"), "emo": ("", "emo"), "orfs": ("", "orfs"), "f8": ("f8", "dch")}


def evaluate(a, d, mapper="dch"):
    """AIG file -> (delay, area) of the mapped, sized netlist"""
    o = g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read_aiger {a}; {g.MAP[mapper]}; topo; write_verilog {d}/raw.v; strash; write_aiger {d}/mapped.aig; read_lib -w {g.LIB}; read -m {d}/raw.v; {g.SIZE}; write_verilog {d}/sized.v; topo; stime"])
    x = re.findall(r"Area\s*=\s*([\d.]+).*?Delay\s*=\s*([\d.]+)", o)
    return (float(x[-1][1]), float(x[-1][0])) if x else None


def strip(f):
    """AIGER file without symbols and comment (ABC writes the time there)"""
    d = open(f, "rb").read(); h = d.index(b"\n"); _, _, _, o, a = map(int, d[4:h].split()[:5]); p = h + 1
    for _ in range(o): p = d.index(b"\n", p) + 1
    for _ in range(2 * a):
        while d[p] & 128: p += 1
        p += 1
    return d[:p]


def equivalent(v, b, d):
    q = g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read -m {v}; strash; write_aiger {d}/cec.aig; cec -n {d}/cec.aig {g.R}/benchmarks/{b}.aig"], int(os.environ.get("CEC_T", 120)))
    return "ok" if "Networks are equivalent" in q else "BAD" if "NOT EQUIVALENT" in q.upper() else "open"


def move(m, a, out, d):
    if m in AIG: g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read_aiger {a}; strash; {AIG[m]}; strash; write_aiger {out}"])
    elif m == "mix":
        g.sh([g.TOOL, "xag", a, f"{d}/x.aig"]); n = []
        for i, f in enumerate((a, f"{d}/x.aig")): g.sh([g.ABC, "-c", f"read_aiger {f}; strash; write_aiger {d}/m{i}.aig"]); open(f"{d}/n{i}.aig", "wb").write(strip(f"{d}/m{i}.aig"))
        g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read_aiger {d}/n0.aig; strash; fraig_store; read_aiger {d}/n1.aig; strash; fraig_store; fraig_restore; map; write_blif {d}/mix.blif"])
        if not os.path.exists(f"{d}/mix.blif"): return False
        x = open(f"{d}/mix.blif").read().replace("\\\n", " "); os.remove(f"{d}/mix.blif")      # choices reorder the ports: declare them in index order again
        for kw in ("inputs", "outputs"): x = re.sub(rf"^\.{kw}(.*)$", lambda q: f".{kw} " + " ".join(sorted(q[1].split(), key=lambda n: int(n[2:]))), x, count=1, flags=re.M)
        open(f"{d}/mix2.blif", "w").write(x); g.sh([g.ABC, "-c", f"read_genlib {g.GEN}; read_blif {d}/mix2.blif; strash; write_aiger {out}"])
    else: g.sh([g.TOOL, m, a, out])
    return os.path.exists(out) and os.path.getsize(out) > 0


def run(t):
    b, S, seed, budget = t; d = f"{C}/{b}/{S}_{seed}"
    if os.path.exists(f"{d}/log.json"): return b, S, seed, json.load(open(f"{d}/log.json"))
    shutil.rmtree(d, ignore_errors=True); os.makedirs(d); r = random.Random(f"{b}{seed}"); pool, seen, hist, best, t0, checks = [], set(), [], None, time.time(), {"ok": 0, "BAD": 0, "open": 0}
    def add(a, path, mapper="dch", start=False):
        nonlocal best
        c = evaluate(a, d, mapper)
        if c is None: return
        if best is None or c < best:
            v = equivalent(f"{d}/raw.v", b, d); checks[v] += 1
            if v == "BAD": return
        if start and mapper != "dch": shutil.copy(f"{d}/mapped.aig", a)               # continue from the structure this recipe ended with
        hist.append([*c, path]); pool.append([c[0], c[1], a, path, set()])
        if best is None or c < best: best = c; shutil.copy(f"{d}/sized.v", f"{d}/best.v"); shutil.copy(f"{d}/raw.v", f"{d}/best_raw.v"); shutil.copy(a, f"{d}/best.aig")
    for n, (s, m) in START.items():
        a = f"{d}/s_{n}.aig"; shutil.copy(g.structure(b, [s] if s else []), a); add(a, n, m, True)
    for n in TEXTBOOK.get(b, "").split(): a = f"{d}/s_{n}.aig"; shutil.copy(f"{g.E}/cmp24/{b}/{n}.aig", a); add(a, n, start=True)
    k = 0; tries = 0
    while len(hist) < budget and tries < budget * 6:
        tries += 1; top = sorted(pool, key=lambda p: p[:2])[:5]; top = [p for p in top if len(p[4]) < len(SETS[S])]
        if not top: break
        p = top[0] if r.random() < .7 else r.choice(top); m = r.choice([x for x in SETS[S] if x not in p[4]]); p[4].add(m)
        a = f"{d}/a{k}.aig"; k += 1
        if not move(m, p[2], a, d): continue
        h = hashlib.md5(strip(a)).hexdigest()
        if h in seen: os.remove(a); continue
        seen.add(h); add(a, p[3] + ">" + m)
    j = {"hist": hist, "best": best, "path": min(hist)[2], "tries": tries, "seconds": round(time.time() - t0), "checks": checks, "cec": equivalent(f"{d}/best_raw.v", b, d)}
    json.dump(j, open(f"{d}/log.json", "w"))
    for f in os.listdir(d):
        if re.fullmatch(r"(a|m|n|s_)\w*\.aig|x\.aig|mix2?\.blif|raw\.v|sized\.v|mapped\.aig", f) and f != "best.aig": os.remove(f"{d}/{f}")
    return b, S, seed, j


def table():
    D = {}
    for b in g.SEEN + g.HELD:
        for S in SETS:
            for f in sorted(os.listdir(f"{C}/{b}")) if os.path.isdir(f"{C}/{b}") else []:
                if f.startswith(S + "_") and os.path.exists(f"{C}/{b}/{f}/log.json"): D[b, S, f.split("_")[1]] = json.load(open(f"{C}/{b}/{f}/log.json"))
    B = [b for b in g.SEEN + g.HELD if any(k[0] == b for k in D)]; seeds = sorted({k[2] for k in D}); os.makedirs(O, exist_ok=True)
    gm = lambda v: f"{(math.exp(st.mean(map(math.log, v))) - 1) * 100:+.1f}%"
    with open(f"{O}/search.csv", "w") as h:
        w = csv.writer(h); w.writerow("circuit moves seed evaluations start_delay start_area best_delay best_area equivalent seconds path".split())
        for (b, S, s), j in D.items(): x = min(j["hist"][:4]); w.writerow([b, S, s, len(j["hist"]), x[0], x[1], *j["best"], j["cec"], j["seconds"], j["path"]])
    at = lambda b, S, s, k: min(D[b, S, s]["hist"][:k])[0]; P = [(b, s) for b in B for s in seeds if (b, "aig", s) in D and (b, "mixed", s) in D]
    K = [k for k in (10, 20, 40, 60, 100) if k <= max(len(j["hist"]) for j in D.values())]
    md = ["# Structure search: AIG moves only, or with other representations", "", f"{len(P)} pairs (circuit x seed). Best estimated delay after k evaluations against the best of the four known recipes:", "", "| k | AIG moves | mixed moves | mixed vs AIG | better/tie/worse (circuit means) |", "|---" * 5 + "|"]
    for k in K:
        v = [(at(b, "aig", s, k) / at(b, "aig", s, 4), at(b, "mixed", s, k) / at(b, "aig", s, 4)) for b, s in P]
        q = [math.exp(st.mean(math.log(at(b, "mixed", s, k) / at(b, "aig", s, k)) for c, s in P if c == b)) for b in B if any(c == b for c, _ in P)]
        md.append(f"| {k} | {gm([x[0] for x in v])} | {gm([x[1] for x in v])} | {gm([x[1] / x[0] for x in v])} | {sum(x < .99 for x in q)}/{sum(.99 <= x <= 1.01 for x in q)}/{sum(x > 1.01 for x in q)} |")
    md += ["", "| circuit | best recipe | AIG moves (mean, area) | mixed (mean, area) | difference |", "|---" * 5 + "|"]
    for b in B:
        x, y = ([D[b, S, s]["best"] for s in seeds if (b, S, s) in D] for S in ("aig", "mixed"))
        if x and y: md.append(f"| {b} | {min(min(j['hist'][:4])[0] for k, j in D.items() if k[0] == b):.0f} | {st.mean(v[0] for v in x):.0f} ({st.mean(v[1] for v in x):.0f}) | {st.mean(v[0] for v in y):.0f} ({st.mean(v[1] for v in y):.0f}) | {gm([st.mean(v[0] for v in y) / st.mean(v[0] for v in x)])} |")
    u = {}
    for (b, S, s), j in D.items():
        if S == "mixed":
            for m in j["path"].split(">")[1:]: u[m] = u.get(m, 0) + 1
    md += ["", "Moves on the winning paths of the mixed search: " + ", ".join(f"`{m}` {n}" for m, n in sorted(u.items(), key=lambda x: -x[1])) + ".", "",
           f"Equivalence of the winners: {sum(j['cec'] == 'ok' for j in D.values())} proved, {sum(j['cec'] == 'open' for j in D.values())} not finished, {sum(j['cec'] == 'BAD' for j in D.values())} failed."]
    open(f"{O}/search.md", "w").write("\n".join(md) + "\n"); print("\n".join(md))


if __name__ == "__main__":
    if sys.argv[1] == "table": table(); sys.exit()
    n, seeds, B = int(sys.argv[2]), sys.argv[3].split(","), sys.argv[4:] or g.HELD[:9] + ["bar"]
    with ThreadPoolExecutor(int(os.environ.get("JOBS", 6))) as ex:
        for f in [ex.submit(run, (b, S, s, n)) for s in seeds for b in B for S in os.environ.get('MOVES', 'aig mixed').split()]:
            try: b, S, s, j = f.result(); print(b, S, s, j["best"], "start", min(j["hist"][:4])[0], len(j["hist"]), j["cec"], j["seconds"], j["path"], flush=True)
            except Exception as e: print("FAILED", type(e).__name__, str(e)[-300:], flush=True)
