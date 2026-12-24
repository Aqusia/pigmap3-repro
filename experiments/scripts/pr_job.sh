#!/bin/bash
# usage (inside ORFS container): pr_job.sh <bench>/<method>
j=$1
cd /OpenROAD-flow-scripts/flow
export WORK_HOME=/work/postroute/work NUM_CORES=${NUM_CORES:-1}
log=/work/postroute/$j/make.log
start=$(date +%s)
make DESIGN_CONFIG=/work/postroute/$j/config.mk > $log 2>&1
echo "EXIT $? SECONDS $(( $(date +%s) - start ))" >> $log
