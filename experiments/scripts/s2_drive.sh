#!/bin/bash
# Stage 1b on the workstation: route stage2/prjobs.lst (3 seeds), then write results_s2/summary.md
cd "$(dirname "$0")/.."
scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 bash /work/scripts/pr_seed.sh < /work/stage2/prjobs.lst" > stage2_pr.log 2>&1
python3 scripts/s2_gen.py report > stage2_report.log 2>&1
echo DONE >> stage2_report.log
