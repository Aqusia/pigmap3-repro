#!/bin/bash
# usage (inside ORFS container): seed_all.sh [parallel]  — runs /work/seedjobs.lst ("<pr> <job> <seed>")
P=${1:-28}
grep -v '^$' /work/seedjobs.lst | xargs -P $P -L 1 bash /work/scripts/pr_seed.sh
echo SEEDDONE
