# Extra pre-route estimators, to split "sizing" from "position" (run with ORFS `make run`).
# env: STAGE, OUT, POS_DIR (holds coord.centroid.pos; gp.pos is written/read there)
#   fp         2_1_floorplan.odb: ORFS floorplan repair_timing (unbuffer/sizeup/swap) done, no wires
#   gp         3_3_place_gp.odb: real global placement; timing-driven GP keeps its repair_design
#              resizing/buffering, so this already includes sizing. placement parasitics
#              (also dumps the GP positions to $POS_DIR/gp.pos for gp_orig)
#   rsz        3_4_place_resized.odb: + repair_design, placement parasitics
#   gp_orig    1_synth.odb (mapped sizes) at the real GP positions          -> position only
#   coord_fp   2_1_floorplan.odb sizes at Poracle (centroid) positions      -> sizing + Poracle
#   coord_rsz  1_synth.odb at Poracle positions, then repair_design + repair_timing (as ORFS does)
#   gp_fast    3_2_place_iop.odb (IOs placed) + port buffering + fresh timing-driven global_placement
#              (keeps its repair_design), no routability passes
source $::env(SCRIPTS_DIR)/load.tcl
set stage $::env(STAGE)
switch $stage {
  fp        { load_design 2_1_floorplan.odb }
  gp        { load_design 3_3_place_gp.odb }
  rsz       { load_design 3_4_place_resized.odb }
  gp_orig   { load_design 1_synth.odb }
  coord_fp  { load_design 2_1_floorplan.odb }
  coord_rsz { load_design 1_synth.odb }
  gp_fast   { load_design 3_2_place_iop.odb }
}
read_sdc $::env(SDC_FILE)
source $::env(PLATFORM_DIR)/setRC.tcl
set block [ord::get_db_block]
set missing 0

proc add_pin { block bt x y } {
  if { [llength [$bt getBPins]] > 0 } { return }
  set layer [[ord::get_db_tech] findLayer M4]
  set bp [odb::dbBPin_create $bt]
  odb::dbBox_create $bp $layer [expr {$x - 12}] [expr {$y - 42}] [expr {$x + 12}] [expr {$y + 42}]
  $bp setPlacementStatus PLACED
}

proc place_rest { block placed cx cy } {
  set n 0
  foreach inst [$block getInsts] {
    if { [[$inst getMaster] getType] ne "CORE" } { continue }
    if { ![dict exists $placed [$inst getName]] } {
      incr n
      $inst setLocation $cx $cy
      $inst setPlacementStatus PLACED
    }
  }
  return $n
}

if { $stage eq "gp" } {
  set fh [open $::env(POS_DIR)/gp.pos w]
  set d [$block getDieArea]; set c [$block getCoreArea]
  puts $fh "die [$d xMin] [$d yMin] [$d xMax] [$d yMax] [$c xMin] [$c yMin] [$c xMax] [$c yMax]"
  foreach inst [$block getInsts] {
    lassign [$inst getLocation] x y
    puts $fh "inst [$inst getName] $x $y"
  }
  foreach bt [$block getBTerms] {
    foreach bp [$bt getBPins] {
      set bb [$bp getBBox]
      puts $fh "pin [$bt getName] [expr {([$bb xMin] + [$bb xMax]) / 2}] [expr {([$bb yMin] + [$bb yMax]) / 2}]"
      break
    }
  }
  close $fh
}

if { $stage eq "gp_orig" } {
  set fh [open $::env(POS_DIR)/gp.pos r]
  gets $fh line
  lassign $line _ dx0 dy0 dx1 dy1 cx0 cy0 cx1 cy1
  set u [$block getDbUnitsPerMicron]
  initialize_floorplan -die_area [list [expr {double($dx0)/$u}] [expr {double($dy0)/$u}] [expr {double($dx1)/$u}] [expr {double($dy1)/$u}]] \
    -core_area [list [expr {double($cx0)/$u}] [expr {double($cy0)/$u}] [expr {double($cx1)/$u}] [expr {double($cy1)/$u}]] -site $::env(PLACE_SITE)
  set placed {}
  while { [gets $fh line] >= 0 } {
    lassign $line kind name x y
    if { $kind eq "inst" } {
      set inst [$block findInst $name]
      if { $inst eq "NULL" } { continue }
      $inst setLocation $x $y; $inst setPlacementStatus PLACED
      dict set placed $name 1
    } else {
      set bt [$block findBTerm $name]
      if { $bt ne "NULL" } { add_pin $block $bt $x $y }
    }
  }
  close $fh
  set missing [place_rest $block $placed [expr {($dx0 + $dx1) / 2}] [expr {($dy0 + $dy1) / 2}]]
}

if { $stage eq "coord_fp" || $stage eq "coord_rsz" } {
  if { $stage eq "coord_rsz" } {
    initialize_floorplan -utilization $::env(CORE_UTILIZATION) -aspect_ratio 1 \
      -core_space $::env(CORE_MARGIN) -site $::env(PLACE_SITE)
  }
  set die [$block getDieArea]
  set W [$die dx]; set H [$die dy]
  set fh [open $::env(POS_DIR)/coord.centroid.pos r]
  set placed {}
  while { [gets $fh line] >= 0 } {
    lassign $line kind name fx fy
    set x [expr {int($fx * $W)}]; set y [expr {int($fy * $H)}]
    if { $kind eq "inst" } {
      set inst [$block findInst $name]
      if { $inst eq "NULL" } { continue }
      $inst setLocation $x $y; $inst setPlacementStatus PLACED
      dict set placed $name 1
    } else {
      set bt [$block findBTerm $name]
      if { $bt ne "NULL" } { add_pin $block $bt $x $y }
    }
  }
  close $fh
  set missing [place_rest $block $placed [expr {$W / 2}] [expr {$H / 2}]]
}

if { $stage eq "coord_rsz" } {
  set_dont_use $::env(DONT_USE_CELLS)
  estimate_parasitics -placement
  repair_design
  repair_timing -setup -setup_margin 0 -repair_tns 100 -skip_last_gasp -sequence "unbuffer,sizeup,swap"
  # optional: keep the netlist that OpenROAD sized/buffered at the Poracle positions (stage 4 sizing variants)
  if { [info exists ::env(SIZED_V)] } { write_verilog $::env(SIZED_V) }
}

set t0 [clock milliseconds]
if { $stage eq "gp_fast" } {
  # fresh, cheaper global placement of the mapped netlist (IOs already placed by ORFS):
  # timing-driven (keeps its virtual repair_design resizing/buffering), no routability passes
  set_dont_use $::env(DONT_USE_CELLS)
  remove_buffers
  buffer_ports
  global_placement -density $::env(PLACE_DENSITY) -skip_io
  place_pins -hor_layers M4 -ver_layers M5
  global_placement -density $::env(PLACE_DENSITY) -pad_left 0 -pad_right 0 -timing_driven \
    -force_center_initial_place -min_phi_coef 0.95 -max_phi_coef 1.05
}
set secs [expr {([clock milliseconds] - $t0) / 1000.0}]

if { $stage ne "fp" } { estimate_parasitics -placement }
set f [open $::env(OUT) w]
puts $f "wns [sta::worst_slack -max]"
puts $f "cells [llength [get_cells *]]"
puts $f "unplaced $missing"
puts $f "secs $secs"
close $f
exit
