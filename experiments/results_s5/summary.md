# PigMap on ABC structure: default ABC sizing vs abc_wide sizing

Route delay (ps) = period − WNS, mean over 3 placement seeds (0, 2, 3). random / MCTS = mean over 3 search seeds (the same picks in both halves). Left 4 columns: default sizing `buffer -p; upsize; dnsize`; right 4: abc_wide `upsize -W 10 -R 30`. Bold = best in the row.

| bench | no search (default) | random (default) | MCTS (default) | ABC dch+map (default) | no search (wide) | random (wide) | MCTS (wide) | ABC dch+map (wide) |
|---|---|---|---|---|---|---|---|---|
| bar | 439.9 | 408.4 | 410.1 | 434.2 | 422.0 | 408.5 | **407.5** | 436.4 |
| sin | 2016.3 | 1977.9 | 2007.4 | 1986.6 | 2001.7 | **1975.2** | 2009.9 | 1979.4 |
| arbiter | 653.2 | 649.6 | 646.3 | 629.7 | 632.7 | 660.0 | 654.5 | **624.9** |
| voter | 779.2 | 789.4 | 784.5 | 749.9 | 779.6 | 792.3 | 797.7 | **731.4** |
| square | 1928.2 | 1784.6 | 1764.9 | 1645.3 | 1916.6 | 1790.6 | 1769.1 | **1643.3** |
| multiplier | 2686.1 | 2660.8 | 2657.7 | **2650.6** | 2693.6 | 2666.4 | 2662.4 | 2662.5 |
| log2 | 4649.9 | 4502.3 | **4491.4** | 4560.0 | 4606.3 | 4503.4 | 4508.1 | 4554.6 |
| mem_ctrl | 1714.3 | 1544.2 | 1590.6 | **1438.6** | 1690.5 | 1569.8 | 1563.6 | 1494.9 |

| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |
|---|---|---|---|---|
| abc_wide vs default, no search | -1.3% | 6 / 2 / 0 | 8 | -1.3% |
| abc_wide vs default, random search | +0.5% | 0 / 6 / 2 | 8 | +0.3% |
| abc_wide vs default, MCTS | +0.2% | 2 / 4 / 2 | 8 | +0.5% |
| abc_wide vs default, ABC dch+map | +0.1% | 2 / 4 / 2 | 8 | -0.4% |
| random vs no search (abc_wide) | -2.0% | 6 / 0 / 2 | 8 | -1.3% |
| MCTS vs no search (abc_wide) | -2.0% | 5 / 1 / 2 | 8 | -1.2% |
| MCTS vs random (abc_wide) | -0.0% | 2 / 4 / 2 | 8 | +0.0% |
| MCTS + abc_wide vs MCTS + default (= stage 1 result) | +0.2% | 2 / 4 / 2 | 8 | +0.5% |
| MCTS + abc_wide vs ABC dch+map + default sizing | +2.5% | 2 / 1 / 5 | 8 | +1.6% |
| MCTS + abc_wide vs ABC dch+map + abc_wide | +2.4% | 2 / 1 / 5 | 8 | +2.1% |
| random + abc_wide vs ABC dch+map + abc_wide | +2.4% | 2 / 2 / 4 | 8 | +2.1% |
