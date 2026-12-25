#!/bin/bash
# usage (inside ORFS container): pr_job2.sh <bench>/<job>   — P&R one postroute2 netlist
j=$1
cd /OpenROAD-flow-scripts/flow
export WORK_HOME=/work/postroute2/work NUM_CORES=${NUM_CORES:-4}
log=/work/postroute2/$j/make.log
start=$(date +%s)
make DESIGN_CONFIG=/work/postroute2/$j/config.mk > $log 2>&1
echo "EXIT $? SECONDS $(( $(date +%s) - start ))" >> $log
