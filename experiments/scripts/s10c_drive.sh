#!/bin/bash
# fixed recipes (no search) -> same tight-clock P&R as stage 10
cd "$(dirname "$0")/.."
JOBS=12 nice -n 19 python3 scripts/s10_gen.py fixed > s10_fixed.log 2>&1
nice -n 19 scripts/podrun.sh env NUM_CORES=4 nice -n 19 bash -c "xargs -P 4 -L 1 timeout 21600 bash /work/scripts/pr_seed.sh < /work/stage10/prjobs_c.lst" > s10_pr_c.log 2>&1
echo DONE >> s10_pr_c.log
