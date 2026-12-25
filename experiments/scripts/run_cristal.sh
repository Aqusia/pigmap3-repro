#!/bin/bash
# Run CRISTAL (github.com/chestercc1997/Cristal, built as in docs/5_paper_flow_and_public_code.md) on our circuits.
# usage (inside a container or shell with gawk, GNU parallel, bc): run_cristal.sh <CRISTAL dir> <dir with *.aig> <asap7_ff.genlib> <out dir>
# writes <out>/<circuit>.v (CRISTAL's choice network mapped with our library) and <out>/<circuit>.log
R=$(cd "$1" && pwd); B=$(cd "$2" && pwd); G=$(cd "$(dirname "$3")" && pwd)/$(basename "$3"); mkdir -p "$4"; O=$(cd "$4" && pwd)
D=$R/benchmarks/exp/benchmarks; cd "$R" || exit 1
for f in "$B"/*.aig; do
  n=$(basename "$f" .aig); s=$(date +%s)
  # CRISTAL's parser wants ports called pi<i> / po<i>: drop the symbol table, ABC then writes these names
  python3 - "$f" "$D/exp_aig/$n.aig" <<'P'
import sys
d = open(sys.argv[1], "rb").read(); h = d.index(b"\n"); m, i, l, o, a = map(int, d[4:h].split()[:5]); p = h + 1
for _ in range(o): p = d.index(b"\n", p) + 1
for _ in range(2 * a):
    while d[p] & 128: p += 1
    p += 1
open(sys.argv[2], "wb").write(d[:p])
P
  abc/abc -c "read $D/exp_aig/$n.aig; write_aiger -s $D/exp_aig/$n.aig" > /dev/null
  abc/abc -c "read $D/exp_aig/$n.aig; if -g -K 6 -C 8; if -g -K 6 -C 8; dch; st; write_aiger -s $D/exp_delay/$n.aig" > /dev/null   # its delayopt.sh
  rm -f abc/cec/a.aig abc/cec/b.aig
  timeout 1200 bash run_total_choice_mix.sh --case "$n.aig" > "$O/$n.log" 2>&1; rc=$?
  [ -s abc/cec/b.aig ] && abc/abc -c "read_genlib $G; &r abc/cec/b.aig; &put; map; topo; write_verilog $O/$n.v" > "$O/$n.map.log" 2>&1
  echo "$n exit=$rc seconds=$(( $(date +%s) - s )) $(grep -c 'Networks are equivalent' "$O/$n.log") $(ls -la "$O/$n.v" 2>/dev/null | awk '{print $5}')"
done
