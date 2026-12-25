#!/bin/bash
# Stage 2 (move-space ceiling) on the workstation: random search with snapshots kept -> sample, size, route seed 0
# -> re-route the top K with seeds 2, 3 -> results_s3/summary.md
cd "$(dirname "$0")/.."
SEEDS=1,2,3,4,5,6 RUNS=runs6 KEEP_R=1 REWARDS=nw VARIANTS=random OUT_CSV=runs6_results.csv JOBS=16 \
  python3 scripts/run_exp2.py log2_dm multiplier_dm mem_ctrl_dm square_dm voter_dm sin_dm arbiter_dm bar_dm > run6.log 2>&1
python3 scripts/s3_gen.py jobs > stage3_gen.log 2>&1
pr() { scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 bash /work/scripts/pr_seed.sh < /work/stage3/$1"; }
pr prjobs_a.lst > stage3_pr_a.log 2>&1
python3 scripts/s3_gen.py topk >> stage3_gen.log 2>&1
pr prjobs_b.lst > stage3_pr_b.log 2>&1
python3 scripts/s3_gen.py report > stage3_report.log 2>&1
echo DONE >> stage3_report.log
