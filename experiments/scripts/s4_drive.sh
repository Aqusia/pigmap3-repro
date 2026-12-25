#!/bin/bash
# Stage 3a on the workstation: sizing variants of PigMap no search on ABC structure -> 3-seed P&R -> results_s4/summary.md
cd "$(dirname "$0")/.."
JOBS=8 python3 scripts/s4_gen.py jobs > stage4_gen.log 2>&1
scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 timeout 43200 bash /work/scripts/pr_seed.sh < /work/stage4/prjobs.lst" > stage4_pr.log 2>&1
python3 scripts/s4_gen.py report > stage4_report.log 2>&1
echo DONE >> stage4_report.log
