#!/bin/bash
# wait for runs5 (PigMap on ABC structure) -> build stage1 jobs -> 3-seed P&R -> report
cd "$(dirname "$0")/.."
until grep -q "^wrote" run5.log; do sleep 120; done
python3 scripts/s1_gen.py jobs > stage1_gen.log 2>&1
scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 bash /work/scripts/pr_seed.sh < /work/stage1/prjobs.lst" > stage1_pr.log 2>&1
python3 scripts/s1_gen.py report > stage1_report.log 2>&1
echo DONE >> stage1_report.log
