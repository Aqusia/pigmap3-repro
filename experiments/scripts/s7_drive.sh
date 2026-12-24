#!/bin/bash
# ABC dch+map + sizing on every stage 6 structure -> 3-seed P&R (12 h cap) -> report
cd "$(dirname "$0")/.."
scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 timeout 43200 bash /work/scripts/pr_seed.sh < /work/stage7/prjobs.lst" > stage7_pr.log 2>&1
python3 scripts/s7_gen.py report > stage7_report.log 2>&1
echo DONE >> stage7_report.log
