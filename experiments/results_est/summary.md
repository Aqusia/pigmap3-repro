# Which pre-route estimator predicts post-route timing?

Spearman ρ between each estimate and the routed delay (period − WNS), per bench over its distinct netlists, then averaged. Regret = post-route slowdown of the netlist the estimate would pick vs the best routed one. small = 9 EPFL circuits (117 netlists → 5–12 distinct per bench), large = 9 larger EPFL circuits (6–18 distinct per bench).

| estimator | what | ρ small | ρ large | ρ all | regret small | regret large | benches |
|---|---|---|---|---|---|---|---|
| `map` | mapped netlist, mapped sizes, no wires (= mapper STA) | +0.19 | +0.17 | +0.18 | 3.2% | 4.0% | 18 |
| `abc_buf` | ABC: + fanout buffering, no wires | +0.24 | +0.41 | +0.32 | 4.0% | 1.7% | 17 |
| `abc_size` | ABC: + buffering + gate sizing, no wires | +0.33 | +0.16 | +0.25 | 2.9% | 5.7% | 17 |
| `fp` | ORFS floorplan repair_timing (unbuffer/sizeup/swap), no wires | +0.21 | +0.21 | +0.21 | 4.1% | 3.4% | 18 |
| `coord_centroid` | Poracle positions, mapped sizes, HPWL-type RC | +0.26 | +0.45 | +0.35 | 3.7% | 2.9% | 18 |
| `coord_fp` | Poracle positions, floorplan sizes | +0.24 | +0.46 | +0.35 | 4.0% | 2.9% | 18 |
| `coord_rsz` | Poracle positions + OpenROAD repair_design + repair_timing | +0.40 | +0.55 | +0.47 | 2.9% | 0.9% | 17 |
| `gp_orig` | real ORFS global-placement positions, mapped sizes | +0.19 | +0.24 | +0.21 | 3.8% | 3.6% | 18 |
| `gp_fast` | fresh GP of the mapped netlist: port buffers + timing-driven GP (keeps repair_design), no routability | +0.32 | +0.50 | +0.41 | 3.0% | 1.2% | 18 |
| `gp` | the flow's own global placement incl. its timing-driven resizing/buffering | +0.79 | +0.79 | +0.79 | 0.1% | 0.3% | 18 |
| `rsz` | + repair_design (3_4_place_resized) | +0.79 | +0.79 | +0.79 | 0.1% | 0.3% | 18 |
| `place` | + detailed placement (3_place) | +0.75 | +0.77 | +0.76 | 0.1% | 0.6% | 18 |

## Per bench ρ

| set | bench | n | map | abc_buf | abc_size | fp | coord_centroid | coord_fp | coord_rsz | gp_orig | gp_fast | gp | rsz | place |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small | ctrl | 6 | +0.09 | -0.66 | +0.06 | +0.09 | +0.14 | +0.03 | +0.09 | +0.03 | -0.31 | +0.83 | +0.83 | +0.83 |
| small | int2float | 10 | +0.12 | -0.18 | +0.73 | +0.14 | +0.16 | +0.16 | +0.16 | +0.08 | +0.64 | +0.71 | +0.71 | +0.45 |
| small | router | 5 | -0.71 | -0.71 | -0.53 | -0.53 | -0.67 | -0.56 | -0.56 | -0.60 | -0.50 | +0.70 | +0.70 | +0.30 |
| small | cavlc | 11 | +0.15 | +0.72 | +0.50 | +0.20 | +0.46 | +0.47 | +0.48 | +0.34 | +0.28 | +0.75 | +0.75 | +0.79 |
| small | dec | 9 | +0.39 | +0.60 | +0.37 | +0.29 | +0.43 | +0.47 | -0.10 | -0.22 | +0.17 | +0.68 | +0.68 | +0.80 |
| small | priority | 6 | +0.65 | +0.65 | +0.65 | +0.85 | +0.33 | +0.33 | +0.99 | +0.49 | +0.89 | +0.43 | +0.43 | +0.66 |
| small | i2c | 5 | +0.05 | +0.67 | -0.22 | +0.05 | +0.00 | +0.00 | +0.90 | +0.10 | +0.70 | +1.00 | +1.00 | +1.00 |
| small | adder | 11 | +0.97 | +0.97 | +0.90 | +0.95 | +0.94 | +0.92 | +0.92 | +0.96 | +0.94 | +0.98 | +0.98 | +0.97 |
| small | max | 12 | +0.02 | +0.11 | +0.54 | -0.17 | +0.51 | +0.35 | +0.72 | +0.50 | +0.12 | +0.99 | +0.99 | +0.94 |
| large | bar | 8 | +0.74 | +0.43 | -0.14 | +0.81 | +0.76 | +0.76 | +0.79 | +0.81 | +0.02 | +1.00 | +1.00 | +0.98 |
| large | sin | 16 | -0.76 | -0.15 | -0.78 | -0.69 | -0.22 | -0.17 | -0.24 | -0.58 | +0.98 | +0.97 | +0.97 | +0.96 |
| large | arbiter | 8 | +0.83 | +0.59 | +0.97 | +0.83 | +0.83 | +0.81 | +0.81 | +0.31 | +0.90 | +1.00 | +1.00 | +1.00 |
| large | voter | 16 | +0.17 | +0.00 | -0.00 | +0.18 | +0.58 | +0.55 | +0.50 | +0.29 | +0.51 | +0.74 | +0.74 | +0.77 |
| large | square | 13 | +0.80 | +0.79 | +0.77 | +0.85 | +0.84 | +0.84 | +0.80 | +0.63 | +0.85 | +0.93 | +0.93 | +0.92 |
| large | sqrt | 6 | +0.43 | – | – | +0.43 | +0.94 | +0.94 | – | +0.43 | +0.94 | +1.00 | +1.00 | +1.00 |
| large | multiplier | 18 | -0.11 | +0.07 | +0.37 | -0.04 | -0.12 | -0.11 | +0.49 | +0.45 | -0.25 | +0.13 | +0.13 | +0.16 |
| large | mem_ctrl | 12 | -0.58 | +0.83 | -0.13 | -0.56 | +0.13 | +0.20 | +0.53 | -0.26 | +0.73 | +0.94 | +0.94 | +0.89 |
| large | log2 | 13 | +0.02 | +0.70 | +0.19 | +0.09 | +0.29 | +0.31 | +0.76 | +0.10 | -0.15 | +0.41 | +0.41 | +0.29 |
