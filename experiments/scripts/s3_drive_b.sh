#!/bin/bash
# Stage 2, second half (rerun after the topk step crashed on a failed log2 run): seeds 2, 3 of the top K, then report.
# Each P&R is capped at 12 h (one log2 run in the first half took 5.4 days).
cd "$(dirname "$0")/.."
python3 scripts/s3_gen.py topk >> stage3_gen.log 2>&1
scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 timeout 43200 bash /work/scripts/pr_seed.sh < /work/stage3/prjobs_b.lst" > stage3_pr_b.log 2>&1
python3 scripts/s3_gen.py report > stage3_report.log 2>&1
echo DONE >> stage3_report.log
