#!/bin/bash
# stage 1 search picks re-sized with abc_wide -> 3-seed P&R (12 h cap each) -> report
cd "$(dirname "$0")/.."
JOBS=8 python3 scripts/s5_gen.py jobs > stage5_gen.log 2>&1
scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 timeout 43200 bash /work/scripts/pr_seed.sh < /work/stage5/prjobs.lst" > stage5_pr.log 2>&1
python3 scripts/s5_gen.py report > stage5_report.log 2>&1
echo DONE >> stage5_report.log
