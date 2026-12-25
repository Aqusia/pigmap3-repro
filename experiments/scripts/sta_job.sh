#!/bin/bash
# usage (inside ORFS container): sta_job.sh <bench>/<method>  — STA at every stage, results in postroute/<job>/sta_<stage>.txt
j=$1
cd /OpenROAD-flow-scripts/flow
export WORK_HOME=/work/postroute/work POS_DIR=/work/postroute/$j
for s in map coord_centroid coord_root place route; do
  [ -s /work/postroute/$j/sta_$s.txt ] && continue
  STAGE=$s OUT=/work/postroute/$j/sta_$s.txt make DESIGN_CONFIG=/work/postroute/$j/config.mk run \
    RUN_SCRIPT=/work/scripts/sta_stage.tcl RUN_LOG_NAME_STEM=sta_$s > /work/postroute/$j/sta_$s.log 2>&1
done
