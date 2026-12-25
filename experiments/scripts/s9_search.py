#!/usr/bin/env python3
"""Search over ABC restructuring sequences. State = AIG, action = one function-preserving ABC script,
cost = STA delay after `dch; map` + ABC sizing (no routing). Same number of evaluations for every policy:
  random  restart from the original AIG, 6 random actions in a row, evaluate every step
  greedy  pick one of the 5 best states so far, apply a random untried action
  mcts    UCT tree, expand one untried action per iteration, back up the cost (normalised, max)
Usage: s9_search.py <bench> <policy> <seed> <budget>  -> $S9_OUT/<bench>/<policy>_s<seed>.json   (default runs9b)
"""
import hashlib, json, math, os, random, re, shutil, subprocess, sys, tempfile
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from s0_gen import ABC, GENLIB, LIB, SIZE
ACT = {"b": "balance", "rwz": "rewrite; rewrite -z; balance", "rfz": "refactor; refactor -z; balance",
       "rs": "resub -K 8 -N 2; balance", "dc2": "dc2", "syn2": "&get -n; &syn2; &put", "syn4": "&get -n; &syn4; &put",
       "ifg": "if -g -K 6; strash", "ifx": "if -x -K 6; strash", "dchif": "dch; if -K 6; strash",
       "dm": "dch; map; strash", "dmf": "dch -f; map; strash", "dma": "dch; map -a; strash",
       "amap": "dch; amap; strash", "nf": "&get -n; &dch; &nf; &put; strash"}


def run(script, t=3600):
    try:
        r = subprocess.run([ABC, "-c", script], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, timeout=t)
        return re.sub(r"\x1b\[[0-9;]*m", "", r.stdout)
    except subprocess.TimeoutExpired:
        return ""


OUT = os.environ.get("S9_OUT", "runs9b")   # runs9 = first version: file hash included ABC's timestamp comment


def content_hash(f):
    """md5 of the AIG itself (header, outputs, AND gates), without symbols and the timestamp comment ABC adds"""
    data = open(f, "rb").read(); p = data.index(b"\n") + 1; _, i, l, o, a = [int(x) for x in data[:p].split()[1:6]]
    for _ in range(l + o): p = data.index(b"\n", p) + 1
    for _ in range(2 * a):
        while data[p] & 0x80: p += 1
        p += 1
    return hashlib.md5(data[:p]).hexdigest()[:16]


class Pool:
    def __init__(s, b):
        s.d = f"{W}/{OUT}/{b}/pool"; os.makedirs(s.d, exist_ok=True)
        s.root = s.put(f"read_aiger {W}/bench/{b}.aig; strash")

    def put(s, script):
        tmp = tempfile.mktemp(suffix=".aig", dir=s.d)
        run(f"read_genlib {GENLIB}; {script}; write_aiger {tmp}")
        if not os.path.exists(tmp) or os.path.getsize(tmp) < 20:
            return None
        h = content_hash(tmp)
        os.replace(tmp, f"{s.d}/{h}.aig"); return h

    def cached(s, name, fn):
        f = f"{s.d}/{name}.json"
        if os.path.exists(f):
            try: return json.load(open(f))
            except ValueError: pass
        r = fn(); t = tempfile.mktemp(dir=s.d); json.dump(r, open(t, "w")); os.replace(t, f); return r

    def step(s, h, a):
        return s.cached(f"{h}.{a}", lambda: s.put(f"read_aiger {s.d}/{h}.aig; strash; {ACT[a]}; strash"))

    def cost(s, h):
        def ev():
            m = tempfile.mktemp(suffix=".v", dir=s.d)
            run(f"read_genlib {GENLIB}; read_aiger {s.d}/{h}.aig; strash; dch; map; topo; write_verilog {m}")
            o = run(f"read_lib -w {LIB}; read -m {m}; {SIZE}; topo; stime")
            if os.path.exists(m): os.remove(m)
            d = re.findall(r"Delay\s*=\s*([\d.]+)", o); ar = re.findall(r"Area\s*=\s*([\d.]+)", o)
            return [float(d[-1]), float(ar[-1]) if ar else None] if d else None
        return s.cached(f"{h}.cost", ev)


def main(b, pol, seed, budget):
    P = Pool(b); R = random.Random(f"{b}{pol}{seed}"); A = list(ACT); c0 = P.cost(P.root)[0]
    hist = [(P.root, [], c0)]; best = {P.root: c0}; path = {P.root: []}; tried = {}
    def ev(h, a):
        tried.setdefault(h, set()).add(a); n = P.step(h, a); c = P.cost(n) if n else None
        c = c[0] if c else None
        p = path[h] + [a]; hist.append((n, p, c))
        if c is not None and n not in best:
            best[n] = c; path[n] = p; return n, c
        return (n, c) if c is not None else (None, None)
    if pol == "random":
        h = P.root; k = 0
        while len(hist) <= budget:
            n, c = ev(h, R.choice(A)); k += 1
            h = n if n and k % 6 else P.root
    elif pol == "greedy":
        while len(hist) <= budget:
            top = [h for h in sorted(best, key=best.get) if len(tried.get(h, ())) < len(A)][:5]
            h = R.choice(top); ev(h, R.choice([a for a in A if a not in tried.get(h, ())]))
    else:
        N = {P.root: 0}; Q = {P.root: 0.0}; kids = {P.root: []}
        while len(hist) <= budget:
            h = P.root; tr = [h]
            while len(tried.get(h, ())) >= len(A) or (kids[h] and len(tried.get(h, ())) > 2 * math.sqrt(N[h] + 1)):
                ks = [k for k in kids[h] if k not in tr]
                if not ks: break
                h = max(ks, key=lambda k: Q[k] + 0.3 * math.sqrt(math.log(N[h] + 1) / (N[k] + 1e-9))); tr.append(h)
            un = [a for a in A if a not in tried.get(h, ())]
            if not un:
                for x in tr: N[x] += 1
                if sum(N[x] for x in tr) > 50 * budget: break
                continue
            n, c = ev(h, R.choice(un)); r = 0.0 if c is None else max(0.0, 1 - c / c0) * 2
            if n and n not in N:
                N[n] = 0; Q[n] = 0.0; kids[n] = []; kids[h].append(n); tr.append(n)
            for x in tr: N[x] += 1; Q[x] = max(Q[x], r)
    ok = [x for x in hist if x[2] is not None]; bst = min(ok, key=lambda x: x[2])
    json.dump({"start": c0, "best": bst[2], "aig": bst[0], "path": bst[1], "distinct": len(best), "hist": hist},
              open(f"{W}/{OUT}/{b}/{pol}_s{seed}.json", "w"))
    print(b, pol, seed, f"start={c0:.1f} best={bst[2]:.1f} ({(bst[2]/c0-1)*100:+.1f}%) evals={len(hist)-1} distinct={len(best)} path={'>'.join(bst[1])}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
