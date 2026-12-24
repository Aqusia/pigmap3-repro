# Multi-seed P&R (3 placement seeds per distinct netlist)

## 1. How noisy is one P&R run?

Per bench: CV = stdev/mean of the 3 routed delays of one netlist (median over netlists); ρ seed-vs-seed = mean Spearman between the netlist rankings of two seeds; spread = max/min − 1 of the 3-seed mean delay across the bench's netlists.

| set | bench | netlists | median CV | max CV | ρ seed-vs-seed | spread of means |
|---|---|---|---|---|---|---|
| small | ctrl | 6 | 2.3% | 3.9% | -0.03 | 4.8% |
| small | int2float | 10 | 1.3% | 7.4% | +0.35 | 8.1% |
| small | router | 5 | 0.5% | 1.2% | +0.87 | 2.1% |
| small | cavlc | 11 | 2.3% | 3.8% | +0.19 | 7.8% |
| small | dec | 9 | 1.6% | 2.9% | +0.09 | 4.9% |
| small | priority | 6 | 0.2% | 0.7% | +0.66 | 10.1% |
| small | i2c | 5 | 1.1% | 2.7% | +0.73 | 10.2% |
| small | adder | 11 | 0.6% | 1.5% | +0.95 | 29.2% |
| small | max | 12 | 2.6% | 4.8% | +0.59 | 11.8% |
| large | bar | 8 | 4.6% | 10.2% | +0.31 | 13.1% |
| large | sin | 15 | 0.5% | 1.2% | +0.92 | 12.1% |
| large | arbiter | 8 | 1.3% | 2.3% | +0.94 | 18.4% |
| large | voter | 16 | 1.1% | 2.0% | +0.22 | 7.9% |
| large | square | 13 | 0.6% | 1.8% | +0.84 | 13.5% |
| large | sqrt | 6 | 0.4% | 0.8% | +0.89 | 23.2% |
| large | multiplier | 18 | 0.4% | 0.8% | +0.59 | 2.5% |
| large | mem_ctrl | 12 | 2.4% | 7.9% | +0.29 | 10.2% |
| large | log2 | 13 | 0.5% | 0.8% | +0.38 | 14.4% |

Over all netlists: median CV 0.8%, 90th percentile 2.9%; mean seed-vs-seed ρ +0.54.

## 2. Method comparisons, per seed and 3-seed mean

Geomean over benches of (first / second − 1); negative = first is better. Each single seed is what a one-run comparison would have reported. W/T/L on the 3-seed mean, ±0.5% tie band.

| set | comparison | default seed | seed 2 | seed 3 | **3-seed mean** | W/T/L (mean) | benches |
|---|---|---|---|---|---|---|---|
| small | MCTS vs random | +0.5% | -0.2% | +0.9% | **+0.4%** | 1/5/3 | 9 |
| small | MCTS vs best pile | -1.1% | -1.8% | -0.4% | **-1.1%** | 4/1/4 | 9 |
| small | MCTS vs no search | -0.8% | -1.1% | -0.2% | **-0.7%** | 3/1/5 | 9 |
| small | random vs no search | -1.2% | -0.9% | -1.0% | **-1.1%** | 3/1/5 | 9 |
| small | best pile vs no search | +0.3% | +0.7% | +0.3% | **+0.4%** | 3/1/5 | 9 |
| large | [nw] MCTS vs random | -1.5% | -1.0% | -1.1% | **-1.2%** | 6/2/1 | 9 |
| large | [nw] MCTS(reward-steered) vs random | -0.5% | -0.9% | -1.9% | **-1.1%** | 5/3/1 | 9 |
| large | [nw] MCTS vs best pile | -1.6% | -2.8% | -0.8% | **-1.8%** | 3/4/2 | 9 |
| large | [nw] MCTS vs no search | +1.6% | +0.5% | +2.0% | **+1.4%** | 2/2/5 | 9 |
| large | [nw] random vs no search | +3.1% | +1.5% | +3.2% | **+2.6%** | 2/2/5 | 9 |
| large | [nw] best pile vs no search | +3.3% | +3.3% | +2.9% | **+3.2%** | 1/2/6 | 9 |
| large | [w] MCTS vs random | -1.6% | -1.3% | -1.8% | **-1.6%** | 4/4/1 | 9 |
| large | [w] MCTS(reward-steered) vs random | +0.2% | +0.1% | -0.6% | **-0.1%** | 3/0/6 | 9 |
| large | [w] MCTS vs best pile | -2.8% | -3.6% | -3.2% | **-3.2%** | 4/2/3 | 9 |
| large | [w] MCTS vs no search | +1.3% | +0.2% | +1.3% | **+0.9%** | 4/0/5 | 9 |
| large | [w] random vs no search | +3.0% | +1.5% | +3.1% | **+2.5%** | 4/1/4 | 9 |
| large | [w] best pile vs no search | +4.2% | +3.9% | +4.6% | **+4.2%** | 2/2/5 | 9 |
| large | wire vs no-wire reward (random) | -0.2% | -0.0% | -0.1% | **-0.1%** | 4/4/1 | 9 |
| large | wire vs no-wire reward (mcts) | -0.3% | -0.3% | -0.7% | **-0.5%** | 2/7/0 | 9 |

## 3. Estimators against the 3-seed mean (less noisy target)

| estimator | ρ vs single run (default seed) | ρ vs 3-seed mean |
|---|---|---|
| `map` | +0.18 | +0.16 |
| `abc_buf` | +0.33 | +0.32 |
| `abc_size` | +0.25 | +0.29 |
| `fp` | +0.21 | +0.17 |
| `coord_centroid` | +0.36 | +0.37 |
| `coord_fp` | +0.36 | +0.36 |
| `coord_rsz` | +0.49 | +0.54 |
| `gp_orig` | +0.22 | +0.21 |
| `gp_fast` | +0.41 | +0.49 |
| `gp` | +0.79 | +0.67 |
| `rsz` | +0.79 | +0.67 |
| `place` | +0.76 | +0.62 |
| one routed run (default seed) → mean of seeds 2, 3 | – | +0.59 |
