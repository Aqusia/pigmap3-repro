# STA of one netlist at one stage (run with ORFS `make run`). env: STAGE, OUT
#   map             1_synth.odb, no wires (what the mapper's own STA sees)
#   coord_centroid  1_synth.odb + floorplan; cells put at the Poracle coordinates PigMap3 would
#   coord_root      use (no legalization, no resizing), wires from estimate_parasitics -placement
#   place           3_place.odb (ORFS placement + repair_design) + placement parasitics
#   route           6_final.odb + extracted SPEF
source $::env(SCRIPTS_DIR)/load.tcl
set stage $::env(STAGE)
switch -glob $stage {
  map     { load_design 1_synth.odb }
  coord_* { load_design 1_synth.odb }
  place   { load_design 3_place.odb }
  route   { load_design 6_final.odb }
}
read_sdc $::env(SDC_FILE)
source $::env(PLATFORM_DIR)/setRC.tcl
set missing 0
if { [string match coord_* $stage] } {
  initialize_floorplan -utilization $::env(CORE_UTILIZATION) -aspect_ratio 1 \
    -core_space $::env(CORE_MARGIN) -site $::env(PLACE_SITE)
  set block [ord::get_db_block]
  set die [$block getDieArea]
  set W [$die dx]; set H [$die dy]
  set layer [[ord::get_db_tech] findLayer M4]
  set rule [string range $stage 6 end]
  set fh [open $::env(POS_DIR)/coord.$rule.pos r]
  set placed {}
  while { [gets $fh line] >= 0 } {
    lassign $line kind name fx fy
    set x [expr {int($fx * $W)}]; set y [expr {int($fy * $H)}]
    if { $kind eq "inst" } {
      set inst [$block findInst $name]
      if { $inst eq "NULL" } { incr missing; continue }
      $inst setLocation $x $y
      $inst setPlacementStatus PLACED
      dict set placed $name 1
    } else {
      set bt [$block findBTerm $name]
      if { $bt eq "NULL" } { continue }
      set bp [odb::dbBPin_create $bt]
      odb::dbBox_create $bp $layer [expr {$x - 12}] [expr {$y - 42}] [expr {$x + 12}] [expr {$y + 42}]
      $bp setPlacementStatus PLACED
    }
  }
  close $fh
  foreach inst [$block getInsts] {
    if { ![dict exists $placed [$inst getName]] } {
      incr missing
      $inst setLocation [expr {$W / 2}] [expr {$H / 2}]
      $inst setPlacementStatus PLACED
    }
  }
}
if { $stage eq "route" } {
  read_spef $::env(RESULTS_DIR)/6_final.spef
} elseif { $stage ne "map" } {
  estimate_parasitics -placement
}
set f [open $::env(OUT) w]
puts $f "wns [sta::worst_slack -max]"
puts $f "cells [llength [get_cells *]]"
puts $f "unplaced $missing"
close $f
exit
