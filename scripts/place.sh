#!/bin/sh
# Placement oracle (Poracle): every AIG node becomes an AND2 cell, OpenROAD places them,
# the DEF gives each node its coordinate.
# Usage: scripts/place.sh <in.aig> <out dir>     needs docker (or CONTAINER=podman)
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
NAME=$(basename "$1" .aig); mkdir -p "$2/bench"; OUT=$(cd "$2" && pwd)
python3 "$HERE/aig2and2v.py" "$1" "$OUT/bench/$NAME.and2.v"
${CONTAINER:-docker} run --rm --platform linux/amd64 -v "$OUT":/work -v "$HERE":/scripts:ro \
  ${ORFS_IMAGE:-docker.io/openroad/orfs:26Q4-615-g8ba54e723} env NAME="$NAME" WORK=/work \
  /OpenROAD-flow-scripts/tools/install/OpenROAD/bin/openroad -exit -no_init /scripts/place_and2.tcl
echo "$OUT/bench/$NAME.def"
