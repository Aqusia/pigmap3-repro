#!/bin/bash
# usage (inside ORFS container): est_all.sh <postroute dir name> [parallel]
pr=$1; P=${2:-8}
grep -v '^$' /work/$pr/jobs.lst | while read j; do
  grep -q "^EXIT 0" /work/$pr/$j/make.log 2>/dev/null && echo $j
done | xargs -P $P -I{} bash /work/scripts/est_job.sh $pr {}
echo ESTDONE
