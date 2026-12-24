# Post-route check (ORFS, ASAP7)

Post-route delay = clock period − final WNS (ps). Clock period = 0.8 × the smallest mapper delay among the bench's netlists. random / MCTS = mean over 5 seeds of each run's best netlist.

| bench | period | no search (DP / DP+repair) | best pile | random | MCTS | MCTS vs random | MCTS vs pile | MCTS vs no search | ρ(mapper, post-route) |
|---|---|---|---|---|---|---|---|---|---|
| ctrl | 106.6 | 115.4 / 110.7 | 110.5 | 111.2 | 114.5 | +3.0% | +3.6% | +3.4% | -0.43 |
| int2float | 108.8 | 136.4 / 149.3 | 143.3 | 137.6 | 138.1 | +0.4% | -3.6% | +1.2% | +0.23 |
| router | 265.5 | 374.1 / 385.9 | 375.4 | 378.6 | 379.8 | +0.3% | +1.2% | -1.6% | -0.49 |
| cavlc | 212.9 | 190.9 / 203.0 | 192.8 | 195.9 | 194.9 | -0.5% | +1.1% | +2.1% | +0.17 |
| dec | 77.6 | 124.5 / 119.7 | 119.0 | 121.5 | 120.6 | -0.8% | +1.3% | +0.7% | +0.20 |
| priority | 1329.2 | 2009.3 / 1844.9 | 1836.5 | 1843.1 | 1843.2 | +0.0% | +0.4% | -0.1% | +0.49 |
| i2c | 186.5 | 165.0 / 185.9 | 177.9 | 172.8 | 176.9 | +2.4% | -0.6% | +7.2% | -0.48 |
| adder | 1125.9 | 1954.7 / 2016.9 | 1649.2 | 1595.4 | 1606.0 | +0.7% | -2.6% | -17.8% | +0.98 |
| max | 2494.6 | 2059.6 / 1886.5 | 2087.0 | 1908.9 | 1885.8 | -1.2% | -9.6% | -0.0% | +0.02 |

Geomean over benches (negative = first is better; W/T/L with ±0.5% tie band):

| comparison | geomean | better / tie / worse |
|---|---|---|
| mcts_vs_random | +0.5% | 3/3/3 |
| mcts_vs_pile | -1.1% | 4/1/4 |
| mcts_vs_nosearch | -0.8% | 2/2/5 |
| random_vs_nosearch | -1.2% | 2/2/5 |
| pile_vs_nosearch | +0.3% | 3/2/4 |
| area_mcts_vs_nosearch | +0.2% | 3/3/3 |
| area_mcts_vs_random | -0.1% | 2/5/2 |

No search = whichever of DP / DP+repair has the smaller mapper delay. ρ = Spearman rank correlation between mapper delay and post-route delay over the bench's 13 netlists.

## Do the estimates rank netlists like the real flow?

Per bench, over its distinct netlists (identical netlists counted once). Spearman ρ between each estimate and the ORFS place / route delay; `regret` = how much slower (post-route) the netlist the estimate picks is than the best post-route netlist.

| bench | n | ρ mapper→place | ρ coord_centroid→place | ρ coord_root→place | ρ mapper→route | ρ coord_centroid→route | ρ coord_root→route | ρ place→route | regret mapper | regret coord_centroid | regret coord_root | regret place |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ctrl | 6 | -0.43 | -0.37 | -0.09 | +0.09 | +0.14 | +0.20 | +0.83 | 8.0% | 7.8% | 4.2% | 0.0% |
| int2float | 10 | -0.23 | +0.63 | -0.03 | +0.12 | +0.16 | +0.16 | +0.45 | 0.0% | 4.6% | 5.3% | 0.2% |
| router | 5 | -0.71 | -0.82 | -0.82 | -0.71 | -0.67 | -0.67 | +0.30 | 3.2% | 1.8% | 1.8% | 0.0% |
| cavlc | 11 | -0.03 | +0.35 | +0.50 | +0.15 | +0.46 | +0.44 | +0.79 | 2.3% | 2.3% | 5.4% | 0.0% |
| dec | 9 | +0.10 | +0.16 | +0.13 | +0.39 | +0.43 | +0.41 | +0.80 | 0.5% | 0.5% | 0.5% | 0.0% |
| priority | 6 | +0.65 | -0.03 | +0.58 | +0.65 | +0.33 | +0.94 | +0.66 | 0.5% | 1.4% | 0.0% | 0.5% |
| i2c | 5 | +0.05 | +0.00 | +0.00 | +0.05 | +0.00 | +0.00 | +1.00 | 7.8% | 7.8% | 7.8% | 0.0% |
| adder | 11 | +0.93 | +0.95 | +0.92 | +0.97 | +0.94 | +0.92 | +0.97 | 0.0% | 0.7% | 0.7% | 0.0% |
| max | 12 | -0.01 | +0.43 | +0.31 | +0.02 | +0.51 | +0.26 | +0.94 | 3.7% | 3.6% | 3.7% | 0.0% |
| **mean** | | +0.04 | +0.14 | +0.17 | +0.19 | +0.26 | +0.30 | +0.75 | 2.9% | 3.4% | 3.3% | 0.1% |

mapper = ABC stime in the mapper (no wires). coord_centroid = cells at the mean of their fanin nodes' Poracle coordinates (phyLS rule); coord_root = cells at their own node's coordinate; both unlegalized, original cell sizes, wires from OpenROAD estimate_parasitics -placement. place = ORFS 3_place (after placement + repair_design).
