#!/bin/bash
# usage (inside ORFS container): pr_all.sh [parallel]  — runs postroute/jobs.lst, skipping finished jobs
P=${1:-6}
grep -v '^$' /work/postroute/jobs.lst | while read j; do
  grep -q "^EXIT 0" /work/postroute/$j/make.log 2>/dev/null || echo $j
done | xargs -P $P -n 1 bash /work/scripts/pr_job.sh
echo ALLDONE
