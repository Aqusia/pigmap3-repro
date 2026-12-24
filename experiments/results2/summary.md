# Larger EPFL circuits: MCTS vs simpler search, no-wire vs wire-aware reward

Each search value = mean over seeds of the best delay among the first 40 evaluated netlists, measured by the reward's own STA (nw: ABC stime without wires; w: + 0.166 fF/µm × HPWL at Poracle coordinates). Delay in ps.

## No-wire reward (released)

| bench | DP | DP+repair | best pile | random | MCTS (orig) | MCTS (fixed, PUCT=1) |
|---|---|---|---|---|---|---|
| bar | 2054.8 | 1483.0 | 931.4 | 931.4 (3) | 931.4 (3) | 1082.6 (3) |
| sin | 4323.7 | 3137.3 | 2600.0 | 2543.8 (3) | 2503.6 (3) | 2559.4 (3) |
| arbiter | 625.9 | 739.6 | 739.6 | 711.8 (3) | 656.0 (3) | 706.4 (3) |
| voter | 980.6 | 912.0 | 885.9 | 902.3 (3) | 890.5 (3) | 897.5 (3) |
| square | 1996.5 | 1953.6 | 1876.8 | 1816.9 (3) | 1785.8 (3) | 1780.2 (3) |
| sqrt | 281870.0 | 144276.0 | 117437.0 | 120671.0 (3) | 117437.0 (3) | 123359.0 (3) |
| multiplier | 11592.9 | 4053.3 | 3544.2 | 3506.8 (3) | 3536.6 (3) | 3570.4 (3) |
| log2 | 16539.9 | 6361.2 | 5813.8 | 5605.0 (3) | 5608.0 (3) | 5653.3 (3) |
| mem_ctrl | 15560.1 | 4962.0 | 3601.1 | 3280.1 (3) | 3279.3 (3) | 3404.2 (3) |

| comparison | geomean | better / tie / worse |
|---|---|---|
| MCTS (orig) vs random | -1.6% | 5 / 3 / 1 |
| MCTS (fixed, PUCT=1) vs random | +2.3% | 3 / 0 / 6 |
| MCTS (orig) vs best pile | -3.6% | 5 / 3 / 1 |
| MCTS (orig) vs no search | -16.7% | 8 / 0 / 1 |
| random vs no search | -15.3% | 8 / 0 / 1 |
| best pile vs no search | -13.5% | 8 / 0 / 1 |

## Wire-aware reward

| bench | DP | DP+repair | best pile | random | MCTS (orig) | MCTS (fixed, PUCT=1) |
|---|---|---|---|---|---|---|
| bar | 2338.6 | 1704.5 | 1117.5 | 1115.7 (3) | 1115.7 (3) | 1234.3 (3) |
| sin | 4977.6 | 3791.6 | 3312.2 | 3291.7 (3) | 3290.8 (3) | 3307.3 (3) |
| arbiter | 1015.4 | 1202.3 | 1092.5 | 1070.9 (3) | 1015.4 (3) | 1015.4 (3) |
| voter | 1306.2 | 1249.2 | 1247.6 | 1252.3 (3) | 1254.0 (3) | 1253.3 (3) |
| square | 2754.3 | 2670.7 | 2594.7 | 2519.0 (3) | 2495.6 (3) | 2495.6 (3) |
| sqrt | 308432.0 | 170760.0 | 145606.0 | 149966.0 (3) | 145606.0 (3) | 153627.7 (3) |
| multiplier | 15365.5 | 5531.5 | 4681.3 | 4540.3 (3) | 4525.1 (3) | 4714.4 (3) |
| log2 | 19984.7 | 8723.1 | 7821.4 | 7657.1 (3) | 7635.8 (3) | 7752.3 (3) |
| mem_ctrl | 17137.4 | 5944.3 | 4803.1 | 4518.2 (3) | 4490.7 (3) | 4552.1 (3) |

| comparison | geomean | better / tie / worse |
|---|---|---|
| MCTS (orig) vs random | -1.1% | 4 / 5 / 0 |
| MCTS (fixed, PUCT=1) vs random | +1.4% | 2 / 2 / 5 |
| MCTS (orig) vs best pile | -2.6% | 6 / 2 / 1 |
| MCTS (orig) vs no search | -14.4% | 7 / 2 / 0 |
| random vs no search | -13.4% | 7 / 1 / 1 |
| best pile vs no search | -12.1% | 7 / 1 / 1 |

Negative % = the first method has the smaller delay. Tie = within ±0.5%. No search = the better of DP and DP+repair. (n) = number of seeds.
