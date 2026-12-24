# Does PigMap3's MCTS help? (same STA as the released reward)

Delay in ps (ABC stime, ASAP7 RVT FF). Search variants: mean ± stdev over seeds of the best delay within the first 40 evaluated netlists; `all` = over the whole run.

| bench | DP | DP+repair | best of 4 single piles (evals) | random@40 | mcts_orig@40 | mcts_fixed@40 | mcts_fixed_c1@40 | MCTS vs random | MCTS vs no search | MCTS vs 4 piles |
|---|---|---|---|---|---|---|---|---|---|---|
| adder | 2275.8 | 2315.5 | 1508.8 (32) | 1486.7 ± 23.1 | 1470.0 ± 42.1 | 1493.7 ± 29.6 | 1452.4 ± 14.3 | -1.1% | -35.4% | -2.6% |
| cavlc | 282.1 | 287.3 | 266.2 (32) | 274.0 ± 2.7 | 276.0 ± 4.8 | 276.0 ± 4.8 | 275.4 ± 6.5 | +0.7% | -2.2% | +3.7% |
| ctrl | 150.7 | 148.8 | 136.7 (32) | 134.5 ± 1.8 | 133.3 ± 0.1 | 133.3 ± 0.1 | 134.0 ± 1.5 | -0.9% | -10.4% | -2.5% |
| dec | 144.2 | 118.3 | 97.1 (32) | 98.0 ± 0.2 | 98.1 ± 0.0 | 98.1 ± 0.0 | 97.9 ± 0.4 | +0.1% | -17.1% | +1.1% |
| i2c | 278.9 | 447.1 | 233.2 (32) | 249.9 ± 9.4 | 237.4 ± 9.4 | 237.4 ± 9.4 | 233.2 ± 0.0 | -5.0% | -14.9% | +1.8% |
| int2float | 138.3 | 180.0 | 137.3 (32) | 137.0 ± 1.2 | 138.0 ± 0.8 | 138.0 ± 0.8 | 137.9 ± 1.0 | +0.7% | -0.3% | +0.5% |
| max | 3541.7 | 3368.6 | 3193.0 (32) | 3193.6 ± 5.3 | 3176.4 ± 32.5 | 3176.4 ± 32.5 | 3157.0 ± 47.3 | -0.5% | -5.7% | -0.5% |
| priority | 2185.5 | 1661.5 | 1661.5 (32) | 1661.5 ± 0.0 | 1661.5 ± 0.0 | 1661.5 ± 0.0 | 1661.5 ± 0.0 | +0.0% | +0.0% | +0.0% |
| router | 507.1 | 331.8 | 331.8 (32) | 331.8 ± 0.0 | 331.8 ± 0.0 | 331.8 ± 0.0 | 331.8 ± 0.0 | +0.0% | +0.0% | +0.0% |

Negative % = MCTS (mcts_orig) gives a smaller (better) delay. No search = the better of DP and DP+repair.
