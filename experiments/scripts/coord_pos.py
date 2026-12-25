#!/usr/bin/env python3
"""Give every cell of a mapped netlist the coordinate PigMap3 would use for it.

The mapped Verilog does not say which AIG node each cell came from, so both the AIG and
the netlist are simulated on random patterns and each net is matched to the AIG node with
the same (or complemented) signature. Coordinates come from the Poracle AND2 placement
(bench/<b>.def): AND node k -> instance g<k>, inputs/outputs -> pins x<i>/y<j>.

Two rules are written (fractions of the AND2 die, so they can be rescaled to any die):
  centroid  cell at the mean position of its fanin nodes   (phyLS compute_gate_position)
  root      cell at the position of the node it implements
Inverters sit on their input node in both (phyLS uses the midpoint of the two ends).

Usage: coord_pos.py <bench> <netlist.v> <out_prefix>   -> <out_prefix>.centroid.pos / .root.pos
"""
import random, re, sys, os

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{W}/scripts")
from aig2and2v import read_aig  # noqa: E402

NBITS = 2048


def read_def(path):
    txt = open(path).read()
    die = re.search(r"DIEAREA \( (\d+) (\d+) \) \( (\d+) (\d+) \)", txt)
    W_, H_ = int(die.group(3)), int(die.group(4))
    comp = {m.group(1): (int(m.group(2)), int(m.group(3)))
            for m in re.finditer(r"- (g\d+) \S+ \+ PLACED \( (-?\d+) (-?\d+) \)", txt)}
    pins = {}
    for m in re.finditer(r"- (\w+) \+ NET[^;]*?PLACED \( (-?\d+) (-?\d+) \)", txt, re.S):
        pins[m.group(1)] = (int(m.group(2)), int(m.group(3)))
    return W_, H_, comp, pins


def read_genlib(path):
    gates = {}
    for m in re.finditer(r"GATE\s+(\S+)\s+\S+\s+(\w+)=([^;]+);", open(path).read()):
        f = m.group(3).replace("!", "~").replace("*", "&").replace("+", "|")
        gates[m.group(1)] = (m.group(2), f)
    gates["TIEHIx1_ASAP7_75t_R"] = ("H", "CONST1")
    gates["TIELOx1_ASAP7_75t_R"] = ("L", "CONST0")
    return gates


def main():
    bench, netv, out = sys.argv[1:4]
    I, outs, ands = read_aig(f"{W}/bench/{bench}.aig")
    Wd, Hd, comp, pins = read_def(f"{W}/bench/{bench}.def")
    gates = read_genlib(f"{W}/lib/asap7_ff.genlib")
    mask = (1 << NBITS) - 1
    rng = random.Random(7)
    val = [0] * (I + len(ands) + 1)
    for i in range(1, I + 1):
        val[i] = rng.getrandbits(NBITS)
    lit = lambda l: val[l >> 1] ^ (mask if l & 1 else 0)
    for k, (a, b) in enumerate(ands):
        val[I + k + 1] = lit(a) & lit(b)
    sig2var = {}
    for v in range(1, len(val)):
        sig2var.setdefault(val[v], v)
        sig2var.setdefault(val[v] ^ mask, v)

    def var_pos(v):
        if v <= I:
            return pins[f"x{v - 1}"]
        return comp[f"g{v - I - 1}"]

    # netlist
    txt = open(netv).read()
    cells = []
    for m in re.finditer(r"^\s*(\w+)\s+(\w+)\s*\((.*?)\);", txt, re.M | re.S):
        typ, name, body = m.groups()
        if typ in ("module", "input", "output", "wire") or typ not in gates:
            continue
        conn = dict(re.findall(r"\.(\w+)\s*\(\s*([\w\[\]]+)\s*\)", body))
        o, f = gates[typ]
        cells.append((name, typ, o, f, conn))
    net = {f"x{i}": val[i + 1] for i in range(I)}
    todo = cells[:]
    while todo:
        nxt = []
        for c in todo:
            name, typ, o, f, conn = c
            ins = {p: n for p, n in conn.items() if p != o}
            if all(n in net for n in ins.values()):
                if f == "CONST1":
                    net[conn[o]] = mask
                elif f == "CONST0":
                    net[conn[o]] = 0
                else:
                    net[conn[o]] = eval(f, {}, {p: net[n] for p, n in ins.items()}) & mask
            else:
                nxt.append(c)
        if len(nxt) == len(todo):
            raise SystemExit(f"cannot order {len(nxt)} cells")
        todo = nxt
    # check outputs equal the AIG
    for j, l in enumerate(outs):
        if net.get(f"y{j}") != lit(l):
            raise SystemExit(f"output y{j} differs from the AIG (wrong netlist?)")

    def net_pos(n):
        if n in pins and n.startswith("x"):
            return pins[n]
        v = sig2var.get(net[n])
        return var_pos(v) if v else None

    unmatched = sum(1 for c in cells if c[3] not in ("CONST0", "CONST1") and net_pos(c[4][c[2]]) is None)
    centre = (Wd / 2, Hd / 2)
    res = {"centroid": [], "root": []}
    for name, typ, o, f, conn in cells:
        own = net_pos(conn[o]) if f not in ("CONST0", "CONST1") else None
        fan = [p for p in (net_pos(n) for q, n in conn.items() if q != o) if p]
        if typ.startswith("INV") or typ.startswith("HB1"):
            cen = fan[0] if fan else own
        else:
            cen = (sum(p[0] for p in fan) / len(fan), sum(p[1] for p in fan) / len(fan)) if fan else own
        res["centroid"].append((name, cen or centre))
        res["root"].append((name, own or cen or centre))
    for rule, lst in res.items():
        with open(f"{out}.{rule}.pos", "w") as fh:
            for name, (x, y) in lst:
                fh.write(f"inst {name} {x / Wd:.5f} {y / Hd:.5f}\n")
            for p, (x, y) in pins.items():
                fh.write(f"pin {p} {x / Wd:.5f} {y / Hd:.5f}\n")
    print(f"{bench} {os.path.basename(os.path.dirname(netv))}: {len(cells)} cells, unmatched {unmatched}")


if __name__ == "__main__":
    main()
