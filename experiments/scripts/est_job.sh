#!/bin/bash
# usage (inside ORFS container): est_job.sh <postroute dir name> <bench>/<job>
#   extra estimator STAs -> /work/<pr>/<job>/sta_<stage>.txt
pr=$1; j=$2
cd /OpenROAD-flow-scripts/flow
export WORK_HOME=/work/$pr/work POS_DIR=/work/$pr/$j
for s in ${EST_STAGES:-fp gp rsz gp_orig coord_fp coord_rsz}; do
  [ -s /work/$pr/$j/sta_$s.txt ] && continue
  STAGE=$s OUT=/work/$pr/$j/sta_$s.txt make DESIGN_CONFIG=/work/$pr/$j/config.mk run \
    RUN_SCRIPT=/work/scripts/sta_est.tcl RUN_LOG_NAME_STEM=sta_$s > /work/$pr/$j/sta_$s.log 2>&1
done
