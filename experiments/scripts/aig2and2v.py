#!/usr/bin/env python3
"""Write an AIG as a netlist of AND2 cells, for the Poracle placement step.

Naming follows what phyLS's DEF reader (read_def_file_openroad) expects:
inputs x<i>, outputs y<j>, the k-th AND node is instance g<k>.
Edge complements are ignored: the netlist only has to carry the AIG's
connectivity so that placement gives every AND node a coordinate.

Usage: aig2and2v.py in.aig out.v [cell]
"""
import sys


def read_uint(data, pos):
    x, shift = 0, 0
    while True:
        b = data[pos]
        pos += 1
        x |= (b & 0x7F) << shift
        if b & 0x80 == 0:
            return x, pos
        shift += 7


def read_aig(path):
    data = open(path, "rb").read()
    nl = data.index(b"\n")
    hdr = data[:nl].split()
    if hdr[0] != b"aig":
        raise SystemExit("only binary AIGER is supported")
    M, I, L, O, A = map(int, hdr[1:6])
    if L:
        raise SystemExit("latches are not supported")
    pos = nl + 1
    outs = []
    for _ in range(O):
        e = data.index(b"\n", pos)
        outs.append(int(data[pos:e]))
        pos = e + 1
    ands = []
    for k in range(A):
        lhs = 2 * (I + L + k + 1)
        d0, pos = read_uint(data, pos)
        d1, pos = read_uint(data, pos)
        r0 = lhs - d0
        r1 = r0 - d1
        ands.append((r0, r1))
    return I, outs, ands


def main():
    src, dst = sys.argv[1], sys.argv[2]
    cell = sys.argv[3] if len(sys.argv) > 3 else "AND2x2_ASAP7_75t_R"
    I, outs, ands = read_aig(src)

    def net(lit):
        var = lit >> 1
        if var == 0:
            return None  # constant
        if var <= I:
            return f"x{var - 1}"
        return f"n{var - I - 1}"

    lines = []
    ports = [f"x{i}" for i in range(I)] + [f"y{j}" for j in range(len(outs))]
    lines.append(f"module top ({', '.join(ports)});")
    lines.append("  input " + ", ".join(f"x{i}" for i in range(I)) + ";")
    lines.append("  output " + ", ".join(f"y{j}" for j in range(len(outs))) + ";")
    if ands:
        lines.append("  wire " + ", ".join(f"n{k}" for k in range(len(ands))) + ";")
    for k, (a, b) in enumerate(ands):
        na, nb = net(a), net(b)
        na = na or "1'b0"
        nb = nb or "1'b0"
        lines.append(f"  {cell} g{k} (.A({na}), .B({nb}), .Y(n{k}));")
    for j, lit in enumerate(outs):
        n = net(lit) or ("1'b1" if lit & 1 else "1'b0")
        lines.append(f"  assign y{j} = {n};")
    lines.append("endmodule")
    open(dst, "w").write("\n".join(lines) + "\n")
    print(f"{src}: {I} PIs, {len(outs)} POs, {len(ands)} ANDs")


if __name__ == "__main__":
    main()
