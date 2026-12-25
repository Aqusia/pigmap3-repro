#!/bin/bash
# usage (inside ORFS container): pr_seed.sh <postroute dir> <bench>/<job> <seed>
#   same P&R as the job, but GPL_RANDOM_SEED=<seed>; results in work/.../<bench>/<job>_seed<seed>,
#   log in /work/<pr>/<job>/make_seed<seed>.log
pr=$1; j=$2; s=$3
cd /OpenROAD-flow-scripts/flow
export WORK_HOME=/work/$pr/work NUM_CORES=${NUM_CORES:-4}
log=/work/$pr/$j/make_seed$s.log
grep -q "^EXIT 0" $log 2>/dev/null && exit 0
start=$(date +%s)
# seed 0 = ORFS default (no GPL_RANDOM_SEED given), as in the original runs
seedarg="GPL_RANDOM_SEED=$s"; [ "$s" = 0 ] && seedarg=
make DESIGN_CONFIG=/work/$pr/$j/config.mk FLOW_VARIANT=${j#*/}_seed$s $seedarg LEC_CHECK=0 > $log 2>&1
echo "EXIT $? SECONDS $(( $(date +%s) - start ))" >> $log
