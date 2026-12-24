#!/bin/bash
# structure ceiling: ABC structures -> Poracle placement -> PigMap dp/dp_repair -> ABC sizing -> 3-seed P&R -> report
cd "$(dirname "$0")/.."
JOBS=16 python3 scripts/s6_gen.py struct > stage6_struct.log 2>&1
scripts/podrun.sh bash -c 'xargs -P 32 -I{} sh -c "env NAME={} WORK=/work /OpenROAD-flow-scripts/tools/install/OpenROAD/bin/openroad -exit -no_init /work/scripts/place_and2.tcl > /work/bench/{}.place.log 2>&1; echo {} \$?" < /work/bench/s6_places.lst' > stage6_place.log 2>&1
JOBS=16 python3 scripts/s6_gen.py map > stage6_map.log 2>&1
JOBS=8 python3 scripts/s6_gen.py jobs > stage6_gen.log 2>&1
scripts/podrun.sh env NUM_CORES=4 bash -c "xargs -P 30 -L 1 timeout 43200 bash /work/scripts/pr_seed.sh < /work/stage6/prjobs.lst" > stage6_pr.log 2>&1
python3 scripts/s6_gen.py report > stage6_report.log 2>&1
echo DONE >> stage6_report.log
