#!/usr/bin/env python3
"""Add a wire_load model to a liberty file.

ABC's STA (and the placement-aware version the PigMap3 authors added to it) only
counts wires when the library has a wire_load group. ASAP7 has none. The default,
0.16579 fF/um, is the signal-wire capacitance OpenROAD-flow-scripts uses for ASAP7;
it is written per DEF database unit (1/1000 um), the unit of the coordinates.

Usage: add_wire_load.py in.lib out.lib [fF_per_um] [dbu_per_um]
"""
import re
import sys

src, dst = sys.argv[1:3]
cap = float(sys.argv[3]) if len(sys.argv) > 3 else 0.16579
dbu = float(sys.argv[4]) if len(sys.argv) > 4 else 1000.0
text = open(src).read()
if re.search(r"^\s*wire_load\s*\(", text, re.M):
    sys.exit(f"{src} already has a wire_load group")
m = re.search(r"^\s*library\s*\([^)]*\)\s*\{[^\n]*\n", text, re.M)
if not m:
    sys.exit(f"{src}: no library group")
group = f"""  default_wire_load : "place" ;
  wire_load ("place") {{
    capacitance : {cap / dbu:.8f} ;
    resistance : 0 ;
    slope : 0 ;
    fanout_length (1, 0) ;
  }}
"""
open(dst, "w").write(text[: m.end()] + group + text[m.end():])
