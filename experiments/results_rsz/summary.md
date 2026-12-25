# Reward-steered MCTS with the sizing-aware reward

Route delay (ps) = mean over 3 placement seeds; search methods = mean over 3 search seeds. est = the sizing-aware estimate (coord_rsz) of the chosen netlist, mean over seeds.

| bench | no search | MCTS released | MCTS steered, old reward | selector (by_rsz) | **MCTS steered, new reward** | est: selector | est: new reward |
|---|---|---|---|---|---|---|---|
| bar | 427.3 | 429.2 | 416.6 | 421.0 | **421.7** | 530.7 | 530.1 |
| sin | 2112.3 | 2241.9 | 2236.0 | 2190.9 | **2199.0** | 3388.6 | 3403.2 |
| arbiter | 656.1 | 660.7 | 671.1 | 665.5 | **660.7** | 885.2 | 847.1 |
| voter | 914.8 | 906.5 | 908.7 | 908.0 | **900.3** | 1408.9 | 1417.5 |
| square | 2170.5 | 2017.8 | 2020.4 | 2034.3 | **2023.3** | 2478.4 | 2471.7 |
| multiplier | 2651.4 | 2673.6 | 2653.3 | 2647.7 | **2650.4** | 3499.0 | 3473.1 |
| log2 | 4505.1 | 4495.4 | 4488.9 | 4482.3 | **4471.8** | 7591.0 | 7789.1 |
| mem_ctrl | 1942.7 | 2088.5 | 2025.5 | 2189.2 | **2222.3** | 3629.0 | 3618.5 |

| comparison (route) | geomean | better / tie / worse | benches |
|---|---|---|---|
| new reward vs old reward (steered MCTS) | +0.7% | 3 / 3 / 2 | 8 |
| new reward vs MCTS released | +0.1% | 5 / 2 / 1 | 8 |
| new reward vs selector (by_rsz) | -0.0% | 3 / 4 / 1 | 8 |
| new reward vs no search | +0.9% | 4 / 1 / 3 | 8 |
| old reward (steered MCTS) vs no search | +0.2% | 3 / 2 / 3 | 8 |
