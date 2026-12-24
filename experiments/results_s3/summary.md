# Stage 2: ceiling of the pile-choice move space (PigMap on ABC structure + pre-sizing)

N = 30 states sampled per bench from all states random search visited (runs6, 6 seeds), each sized and routed with seed 0. The best by seed 0 is re-routed with seeds 2, 3; that mean is the ceiling (selection noise removed). no search / MCTS / ABC = 3-seed means from Stage 1 / Stage 0. Route delay in ps.

| bench | pool | sampled | no search | MCTS (mean of 3) | random state (mean of N) | best of N: seed 0 | best of N: seeds 2,3 (ceiling) | ABC dch+map + size | ρ mapper STA→route | ρ sized STA→route |
|---|---|---|---|---|---|---|---|---|---|---|
| bar | 104 | 30 | 439.9 | 410.1 | 432.0 | 384.9 | 426.1 | 434.2 | 0.56 | 0.06 |
| sin | 328 | 30 | 2016.3 | 2007.4 | 2003.1 | 1975.1 | 1981.5 | 1986.6 | 0.61 | -0.12 |
| arbiter | 97 | 30 | 653.2 | 646.3 | 664.8 | 605.7 | 605.4 | 629.7 | 0.77 | 0.77 |
| voter | 120 | 30 | 779.2 | 784.5 | 790.4 | 761.1 | 784.9 | 749.9 | -0.20 | -0.01 |
| square | 112 | 30 | 1928.2 | 1764.9 | 1744.6 | 1667.8 | 1696.8 | 1645.3 | 0.73 | 0.74 |
| multiplier | 128 | 30 | 2686.1 | 2657.7 | 2681.5 | 2651.5 | 2658.3 | 2650.6 | 0.52 | 0.61 |
| log2 | 139 | 29 | 4649.9 | 4491.4 | 4580.0 | 4444.8 | 4559.1 | 4560.0 | 0.82 | 0.21 |
| mem_ctrl | 125 | 30 | 1714.3 | 1590.6 | 1598.9 | 1349.8 | 1389.2 | 1438.6 | 0.56 | 0.59 |

| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |
|---|---|---|---|---|
| ceiling vs no search | -5.9% | 7 / 0 / 1 | 8 | -3.9% |
| MCTS vs no search (for reference) | -3.5% | 6 / 1 / 1 | 8 | -3.0% |
| ceiling vs MCTS = room left for a better search | -2.5% | 4 / 2 / 2 | 8 | -0.9% |
| a typical random state vs no search | -2.2% | 5 / 1 / 2 | 8 | -1.6% |
| ceiling vs ABC dch+map + size | -0.2% | 3 / 3 / 2 | 8 | +0.3% |
| how much seed-0 selection flatters the pick | -2.6% | 5 / 3 / 0 | 8 | -2.5% |

Mean Spearman ρ over benches (candidates ranked vs seed-0 route delay): mapper STA 0.54, STA after ABC sizing 0.36.
