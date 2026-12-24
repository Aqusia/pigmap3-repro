#!/bin/bash
# recipe search: 8 benches x 3 policies x 3 seeds, 100 evaluations each
cd "$(dirname "$0")/.."
for b in log2 mem_ctrl multiplier square voter sin arbiter bar; do for p in random greedy mcts; do for s in 1 2 3; do echo $b $p $s 100; done; done; done > s9_jobs.lst
nice -n 19 xargs -P 16 -L 1 python3 scripts/s9_search.py < s9_jobs.lst > stage9b_search.log 2>&1
echo DONE >> stage9b_search.log
