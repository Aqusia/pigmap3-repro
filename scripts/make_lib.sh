#!/bin/sh
# Build the library files imap needs in lib_asap7/ from the ASAP7 RVT FF liberty files of
# OpenROAD-flow-scripts (flow/platforms/asap7/lib/NLDM, gunzip the .gz ones first).
# Usage: scripts/make_lib.sh <dir with asap7sc7p5t_{SIMPLE,INVBUF,AO,OA}_RVT_FF_nldm_*.lib>
set -e
SRC=$(cd "$1" && pwd)
cd "$(dirname "$0")/.."
OUT=lib_asap7; mkdir -p $OUT
ABC=${ABC:-build/lib/abc/abc}
python3 scripts/merge_lib.py $OUT/asap7_ff.lib "$SRC"/asap7sc7p5t_SIMPLE_RVT_FF_nldm_*.lib \
  "$SRC"/asap7sc7p5t_INVBUF_RVT_FF_nldm_*.lib "$SRC"/asap7sc7p5t_AO_RVT_FF_nldm_*.lib \
  "$SRC"/asap7sc7p5t_OA_RVT_FF_nldm_*.lib
python3 scripts/add_wire_load.py $OUT/asap7_ff.lib $OUT/asap7_ff_wire.lib   # wires for the STA
"$ABC" -c "read_lib $OUT/asap7_ff.lib; dump_genlib -M 1 $OUT/asap7_ff.genlib" > /dev/null
sed -i.bak '/^\.end/d' $OUT/asap7_ff.genlib && rm -f $OUT/asap7_ff.genlib.bak   # phyLS cannot parse .end
ls -la $OUT
