#!/bin/bash
# usage (inside ORFS container): sta_all.sh [parallel] — stage STA for every finished P&R job
P=${1:-4}
grep -v '^$' /work/postroute/jobs.lst | while read j; do
  grep -q "^EXIT 0" /work/postroute/$j/make.log 2>/dev/null && [ ! -s /work/postroute/$j/sta_route.txt ] && echo $j
done | xargs -P $P -n 1 bash /work/scripts/sta_job.sh
echo STADONE
