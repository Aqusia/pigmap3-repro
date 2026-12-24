# Poracle step: global placement of the AND2-per-AIG-node netlist (OpenROAD, ASAP7).
# Usage (inside ORFS image): openroad -exit -no_init place_and2.tcl  with env NAME, WORK
set P /OpenROAD-flow-scripts/flow/platforms/asap7
set name $::env(NAME)
set work $::env(WORK)

read_lef $P/lef/asap7_tech_1x_201209.lef
read_lef $P/lef/asap7sc7p5t_28_R_1x_220121a.lef
read_verilog $work/bench/$name.and2.v
link_design top

initialize_floorplan -utilization 40 -aspect_ratio 1 -core_space 1 -site asap7sc7p5t
source $P/openRoad/make_tracks.tcl
place_pins -hor_layers M4 -ver_layers M5
global_placement -density 0.6
write_def $work/bench/$name.def
