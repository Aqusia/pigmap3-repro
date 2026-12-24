#!/bin/bash
# usage (inside ORFS container): cand_all.sh [parallel] — score every candidate in /work/cand/jobs.lst
P=${1:-24}
grep -v '^$' /work/cand/jobs.lst | xargs -P $P -n 1 bash /work/scripts/cand_job.sh
echo CANDDONE
