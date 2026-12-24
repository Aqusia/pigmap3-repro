#!/bin/sh
# Map one circuit and check the result. Usage: scripts/run_imap.sh <in.aig> <in.def> <out dir> [imap options]
#   scripts/run_imap.sh examples/ctrl.aig examples/ctrl.def runs/ctrl
#   scripts/run_imap.sh examples/ctrl.aig examples/ctrl.def runs/ctrl_rel --flow released
set -e
cd "$(dirname "$0")/.."
AIG=$1; DEF=$2; OUT=$3; shift 3
L=${LIBDIR:-lib_asap7}; ABC=${ABC:-build/lib/abc/abc}
for f in build/bin/phyLS "$ABC" $L/asap7_ff.genlib $L/asap7_ff_wire.lib "$AIG" "$DEF"; do
  [ -e "$f" ] || { echo "missing: $f"; exit 1; }
done
mkdir -p "$OUT"; rm -f "$OUT/best.v"
build/bin/phyLS -c "read_genlib $L/asap7_ff.genlib; read_aiger $AIG; imap -l $L/asap7_ff_wire.lib -d $DEF -r $OUT/best.v -t $OUT $*" > "$OUT/imap.log" 2>&1 \
  || { echo "imap failed, see $OUT/imap.log"; exit 1; }
grep -E "^PAPER|CPU time" "$OUT/imap.log" || true
if grep -q "^\[e\]" "$OUT/imap.log" || [ ! -s "$OUT/best.v" ]; then echo "imap wrote no netlist, see $OUT/imap.log"; exit 1; fi
"$ABC" -c "read_genlib $L/asap7_ff.genlib; read -m $OUT/best.v; strash; write_aiger $OUT/best.aig; cec -n $OUT/best.aig $AIG" > "$OUT/cec.log" 2>&1
grep -i "networks are" "$OUT/cec.log" || { echo "equivalence check failed, see $OUT/cec.log"; exit 1; }
! grep -qi "not equivalent" "$OUT/cec.log"
