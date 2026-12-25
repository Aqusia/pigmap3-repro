# Stage 1b: is search's gain from the new structure or from pre-sizing?

Route delay (ps) = period − WNS, mean over 3 placement seeds. random / MCTS = mean over 3 search seeds.

| bench | original, not sized: no search | original, not sized: random | original, not sized: MCTS | original, sized: no search | original, sized: random | original, sized: MCTS | ABC structure, not sized: no search | ABC structure, not sized: random | ABC structure, not sized: MCTS | ABC structure, sized: no search | ABC structure, sized: random | ABC structure, sized: MCTS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bar | 427.3 | 429.2 | 429.2 | 412.5 | 388.6 | 388.6 | 470.6 | 441.9 | 422.5 | 439.9 | 408.4 | 410.1 |
| sin | 2112.3 | 2266.2 | 2241.9 | 2028.7 | 2045.1 | 2050.2 | 2046.0 | 2091.4 | 2138.7 | 2016.3 | 1977.9 | 2007.4 |
| arbiter | 656.1 | 671.8 | 660.7 | 635.2 | 631.4 | 640.1 | 671.1 | 679.6 | 672.3 | 653.2 | 649.6 | 646.3 |
| voter | 914.8 | 928.9 | 906.5 | 847.8 | 855.6 | 850.6 | 826.9 | 918.8 | 930.5 | 779.2 | 789.4 | 784.5 |
| square | 2170.5 | 2050.8 | 2017.8 | 1897.7 | 1851.8 | 1821.8 | 1940.4 | 1795.8 | 1789.4 | 1928.2 | 1784.6 | 1764.9 |
| multiplier | 2651.4 | 2651.5 | 2673.6 | 2653.2 | 2666.3 | 2657.0 | 2696.9 | 2850.2 | 2772.4 | 2686.1 | 2660.8 | 2657.7 |
| log2 | 4505.1 | 4480.3 | 4495.4 | 4526.8 | 4502.9 | 4525.5 | 4595.8 | 4515.5 | 4526.7 | 4649.9 | 4502.3 | 4491.4 |
| mem_ctrl | 1942.7 | 2130.4 | 2088.5 | 1952.6 | 1853.4 | 1845.8 | 1689.3 | 1639.0 | 1627.2 | 1714.3 | 1544.2 | 1590.6 |

Search vs no search in each cell (negative = search is faster).

| cell | random vs no search | MCTS vs no search | MCTS vs random | random, w/o mem_ctrl | MCTS, w/o mem_ctrl |
|---|---|---|---|---|---|
| original, not sized | +1.8% (2 / 2 / 4, n=8) | +0.8% (2 / 2 / 4, n=8) | -1.0% (5 / 2 / 1, n=8) | +0.7% (2 / 2 / 3, n=7) | -0.1% (2 / 2 / 3, n=7) |
| original, sized | -1.6% (5 / 1 / 2, n=8) | -1.7% (3 / 3 / 2, n=8) | -0.1% (2 / 4 / 2, n=8) | -1.0% (4 / 1 / 2, n=7) | -1.1% (2 / 3 / 2, n=7) |
| ABC structure, not sized | +0.1% (4 / 0 / 4, n=8) | -0.6% (4 / 1 / 3, n=8) | -0.7% (4 / 2 / 2, n=8) | +0.5% (3 / 0 / 4, n=7) | -0.2% (3 / 1 / 3, n=7) |
| ABC structure, sized | -3.8% (7 / 0 / 1, n=8) | -3.5% (6 / 1 / 1, n=8) | +0.3% (3 / 3 / 2, n=8) | -2.9% (6 / 0 / 1, n=7) | -3.0% (5 / 1 / 1, n=7) |
