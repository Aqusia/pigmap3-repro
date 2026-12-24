# PigMap on ABC's structure (+ pre-sizing)

Route delay (ps) = period − WNS, mean over 3 placement seeds. "PigMap" = no search on the original AIG. random / MCTS = mean over 3 search seeds; best search = best of those 6 (after routing). Bold = best in the row.

| bench | PigMap | PigMap + size | ABC dch+map | ABC dch+map + size | PigMap on ABC structure | + size | + size, random | + size, MCTS | + size, best search |
|---|---|---|---|---|---|---|---|---|---|
| bar | 427.3 | 412.5 | 441.4 | 434.2 | 470.6 | 439.9 | 408.4 | 410.1 | **392.2** |
| sin | 2112.3 | 2028.7 | 1979.7 | 1986.6 | 2046.0 | 2016.3 | 1977.9 | 2007.4 | **1975.3** |
| arbiter | 656.1 | 633.4 | 676.2 | **629.7** | 671.1 | 653.2 | 649.6 | 646.3 | 642.3 |
| voter | 914.8 | 847.8 | 799.3 | **749.9** | 826.9 | 779.2 | 789.4 | 784.5 | 780.8 |
| square | 2170.5 | 1897.7 | 1729.3 | **1645.3** | 1940.4 | 1928.2 | 1784.6 | 1764.9 | 1667.9 |
| multiplier | 2651.4 | 2653.2 | 2662.6 | **2650.6** | 2696.9 | 2686.1 | 2660.8 | 2657.7 | 2653.3 |
| log2 | 4505.1 | 4526.8 | 4560.7 | 4560.0 | 4595.8 | 4649.9 | 4502.3 | **4491.4** | **4491.4** |
| mem_ctrl | 1942.7 | 1952.6 | 1713.3 | **1438.6** | 1689.3 | 1714.3 | 1544.2 | 1590.6 | 1512.2 |

| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |
|---|---|---|---|---|
| new structure alone (no sizing) | -2.8% | 4 / 0 / 4 | 8 | -1.3% |
| new structure + sizing vs PigMap | -4.7% | 4 / 1 / 3 | 8 | -3.6% |
| PigMap on ABC structure + sizing vs ABC dch+map + sizing | +6.0% | 0 / 0 / 8 | 8 | +4.3% |
| same structure, PigMap's mapper vs ABC's (no sizing) | +3.1% | 2 / 0 / 6 | 8 | +3.8% |
| search (random) vs no search, both on new structure + sizing | -3.8% | 7 / 0 / 1 | 8 | -2.9% |
| search (MCTS) vs no search, both on new structure + sizing | -3.5% | 6 / 1 / 1 | 8 | -3.0% |
| MCTS vs random | +0.3% | 3 / 3 / 2 | 8 | -0.1% |
| best search (oracle) vs ABC dch+map + sizing | +0.0% | 3 / 1 / 4 | 8 | -0.7% |
