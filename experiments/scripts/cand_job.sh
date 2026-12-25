#!/bin/bash
# usage (inside ORFS container): cand_job.sh <bench>/<cand>  — import netlist (ORFS synth step only),
#   then score it: map (mapper-equivalent STA, no wires) and coord_rsz (Poracle + repair_design + repair_timing)
j=$1; d=/work/cand/$j
cd /OpenROAD-flow-scripts/flow
export WORK_HOME=/work/cand/work NUM_CORES=${NUM_CORES:-4} POS_DIR=$d
[ -s $d/sta_coord_rsz.txt ] && exit 0
make DESIGN_CONFIG=$d/config.mk synth > $d/synth.log 2>&1 || { echo "SYNTHFAIL $j"; exit 1; }
STAGE=map OUT=$d/sta_map.txt make DESIGN_CONFIG=$d/config.mk run RUN_SCRIPT=/work/scripts/sta_stage.tcl \
  RUN_LOG_NAME_STEM=sta_map > $d/sta_map.log 2>&1
STAGE=coord_rsz OUT=$d/sta_coord_rsz.txt make DESIGN_CONFIG=$d/config.mk run RUN_SCRIPT=/work/scripts/sta_est.tcl \
  RUN_LOG_NAME_STEM=sta_coord_rsz > $d/sta_coord_rsz.log 2>&1
