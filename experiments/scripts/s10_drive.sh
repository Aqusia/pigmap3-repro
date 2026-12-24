#!/bin/bash
# searched structures: ABC netlists -> P&R (a); PigMap on them -> P&R (b); path cec; report.  Low priority, 6 h cap per P&R.
cd "$(dirname "$0")/.."; export JOBS=12; P="nice -n 19 python3 scripts/s10_gen.py"
pr() { nice -n 19 scripts/podrun.sh env NUM_CORES=4 nice -n 19 bash -c "xargs -P $2 -L 1 timeout 21600 bash /work/scripts/pr_seed.sh < /work/stage10/$1" > $3 2>&1; }
$P abc > s10_abc.log 2>&1
$P cec > s10_cec.log 2>&1 &
pr prjobs_a.lst 14 s10_pr_a.log &
$P struct > s10_struct.log 2>&1
nice -n 19 scripts/podrun.sh nice -n 19 bash -c 'xargs -P 16 -I{} sh -c "env NAME={} WORK=/work /OpenROAD-flow-scripts/tools/install/OpenROAD/bin/openroad -exit -no_init /work/scripts/place_and2.tcl > /work/bench/{}.place.log 2>&1; echo {} \$?" < /work/bench/s10_places.lst' > s10_place.log 2>&1
$P pm1 > s10_pm1.log 2>&1
$P pm2 > s10_pm2.log 2>&1
pr prjobs_b.lst 14 s10_pr_b.log &
wait
$P report > s10_report.log 2>&1
echo DONE >> s10_report.log
