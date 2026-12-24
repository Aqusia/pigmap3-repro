#!/bin/bash
# usage (inside ORFS container): pr_all2.sh [parallel]  — runs postroute2/jobs.lst, skipping finished jobs
P=${1:-16}
grep -v '^$' /work/postroute2/jobs.lst | while read j; do
  grep -q "^EXIT 0" /work/postroute2/$j/make.log 2>/dev/null || echo $j
done | xargs -P $P -n 1 bash /work/scripts/pr_job2.sh
echo ALLDONE
