#!/bin/bash
# usage: s8_drive.sh <job list under stage8/> <log name>   tight-clock P&R, low priority, 6 h cap, 12 at a time
cd "$(dirname "$0")/.."
nice -n 19 scripts/podrun.sh env NUM_CORES=4 nice -n 19 bash -c "xargs -P ${PAR:-12} -L 1 timeout 21600 bash /work/scripts/pr_seed.sh < /work/stage8/$1" > $2.log 2>&1
echo DONE >> $2.log
