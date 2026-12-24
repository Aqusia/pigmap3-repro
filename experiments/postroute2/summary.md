# Larger EPFL circuits: post-route check (ORFS, ASAP7)

Post-route delay = clock period − final WNS (ps). Period = 0.8 × the smallest no-wire mapper delay of the bench. Search methods = mean over 3 seeds of each run's best netlist. nw = released reward (no wires), w = wire-aware reward (HPWL at Poracle coordinates × 0.166 fF/µm).

## Reward: nw

| bench | period | no search | best pile | random | MCTS (orig) | MCTS (fixed, PUCT=1) |
|---|---|---|---|---|---|---|
| bar | 745.1 | 443.5 | 412.2 | 412.2 | 412.2 | 429.5 |
| sin | 1983.0 | 2103.5 | 2231.8 | 2276.0 | 2238.3 | 2246.1 |
| arbiter | 500.7 | 651.1 | 671.2 | 669.5 | 656.8 | 667.7 |
| voter | 704.7 | 898.3 | 902.9 | 931.3 | 909.4 | 906.4 |
| square | 1399.9 | 2163.4 | 2066.6 | 2063.3 | 2013.1 | 2029.5 |
| sqrt | 93949.6 | 73278.1 | 77044.7 | 79756.3 | 77044.7 | 81755.0 |
| multiplier | 2668.4 | 2646.8 | 2644.8 | 2644.4 | 2672.7 | 2645.9 |
| log2 | 4453.1 | 4520.4 | 5118.7 | 4495.5 | 4481.8 | 4496.5 |
| mem_ctrl | 2617.1 | 1776.7 | 2046.1 | 2122.1 | 2077.1 | 2005.3 |

| comparison | geomean | better / tie / worse |
|---|---|---|
| MCTS (orig) vs random | -1.5% | 6 / 2 / 1 |
| MCTS (fixed, PUCT=1) vs random | -0.5% | 4 / 3 / 2 |
| MCTS (orig) vs best pile | -1.6% | 3 / 3 / 3 |
| MCTS (orig) vs no search | +1.6% | 3 / 0 / 6 |
| random vs no search | +3.1% | 3 / 1 / 5 |
| best pile vs no search | +3.3% | 2 / 1 / 6 |

## Reward: w

| bench | period | no search | best pile | random | MCTS (orig) | MCTS (fixed, PUCT=1) |
|---|---|---|---|---|---|---|
| bar | 745.1 | 443.5 | 412.2 | 410.2 | 408.3 | 445.6 |
| sin | 1983.0 | 2103.5 | 2209.5 | 2201.8 | 2199.2 | 2244.9 |
| arbiter | 500.7 | 651.1 | 756.2 | 733.7 | 656.8 | 656.8 |
| voter | 704.7 | 898.3 | 910.7 | 899.5 | 907.2 | 903.4 |
| square | 1399.9 | 2163.4 | 2066.6 | 2063.3 | 2013.1 | 2013.7 |
| sqrt | 93949.6 | 73278.1 | 77044.7 | 79756.3 | 77044.7 | 81755.0 |
| multiplier | 2668.4 | 2646.8 | 2665.0 | 2647.7 | 2665.1 | 2655.7 |
| log2 | 4453.1 | 4520.4 | 5118.7 | 4453.6 | 4490.8 | 4697.7 |
| mem_ctrl | 2617.1 | 1776.7 | 1961.8 | 2070.8 | 2077.1 | 1996.9 |

| comparison | geomean | better / tie / worse |
|---|---|---|
| MCTS (orig) vs random | -1.6% | 3 / 3 / 3 |
| MCTS (fixed, PUCT=1) vs random | +0.2% | 3 / 2 / 4 |
| MCTS (orig) vs best pile | -2.8% | 4 / 4 / 1 |
| MCTS (orig) vs no search | +1.3% | 3 / 0 / 6 |
| random vs no search | +3.0% | 3 / 2 / 4 |
| best pile vs no search | +4.2% | 2 / 0 / 7 |

## Wire-aware reward vs released reward (same method, post-route)

| method | geomean (w vs nw) | better / tie / worse |
|---|---|---|
| best pile | +0.9% | 2 / 4 / 3 |
| random | -0.2% | 4 / 4 / 1 |
| MCTS (orig) | -0.3% | 2 / 7 / 0 |
| MCTS (fixed, PUCT=1) | +0.6% | 2 / 5 / 2 |

## Do the estimates rank netlists like the real flow?

Per bench over its distinct netlists. Spearman ρ of each estimate vs route delay; regret = how much slower after route the netlist the estimate picks is than the best one.

| bench | n | ρ map | ρ coord_centroid | ρ coord_root | ρ place | regret map | regret coord_centroid | regret coord_root | regret place |
|---|---|---|---|---|---|---|---|---|---|
| bar | 8 | +0.74 | +0.76 | +0.64 | +0.98 | 1.5% | 0.0% | 1.5% | 0.0% |
| sin | 16 | -0.76 | -0.22 | -0.82 | +0.96 | 7.0% | 3.3% | 13.8% | 1.8% |
| arbiter | 8 | +0.83 | +0.83 | +0.29 | +1.00 | 0.0% | 0.0% | 0.9% | 0.0% |
| voter | 16 | +0.17 | +0.58 | +0.16 | +0.77 | 0.5% | 1.3% | 2.9% | 1.6% |
| square | 13 | +0.80 | +0.84 | +0.78 | +0.92 | 1.2% | 1.2% | 1.7% | 0.2% |
| sqrt | 6 | +0.43 | +0.94 | +0.43 | +1.00 | 5.1% | 5.1% | 5.1% | 0.0% |
| multiplier | 18 | -0.11 | -0.12 | +0.10 | +0.16 | 1.0% | 1.0% | 1.0% | 0.1% |
| log2 | 13 | +0.02 | +0.29 | +0.02 | +0.29 | 2.0% | 0.9% | 15.7% | 2.2% |
| mem_ctrl | 12 | -0.58 | +0.13 | +0.06 | +0.89 | 17.6% | 13.3% | 13.3% | 0.0% |
| **mean** | | +0.17 | +0.45 | +0.18 | +0.77 | 4.0% | 2.9% | 6.2% | 0.6% |

map = OpenROAD STA of the mapped netlist with no wires (= mapper's no-wire STA). coord_* = cells at Poracle coordinates (centroid of fanin nodes / own node), original sizes, estimate_parasitics -placement. place = ORFS 3_place (after placement + repair_design).

Missing: log2/dp, mem_ctrl/dp
