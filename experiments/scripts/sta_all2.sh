#!/bin/bash
# usage (inside ORFS container): sta_all2.sh [parallel] — stage STA for every finished P&R job
P=${1:-4}
grep -v '^$' /work/postroute2/jobs.lst | while read j; do
  grep -q "^EXIT 0" /work/postroute2/$j/make.log 2>/dev/null && [ ! -s /work/postroute2/$j/sta_route.txt ] && echo $j
done | xargs -P $P -n 1 bash /work/scripts/sta_job2.sh
echo STADONE
