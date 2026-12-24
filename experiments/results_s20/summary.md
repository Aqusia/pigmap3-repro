# PigMap3 against public code and ABC recipes, after routing

Route delay (ps) = clock − WNS after OpenROAD-flow-scripts, ASAP7, mean over 3 placement seeds.

| method | ctrl (63) | int2float (93) | router (100) | cavlc (176) | dec (78) | priority (220) | i2c (186) | adder (193) | max (1376) |
|---|---|---|---|---|---|---|---|---|---|
| ABC `map` | 112 | 140 | 363 | 182 | 121 | 1858 | 186 | 1992 | 1766 |
| ABC `dch; map` | 114 | 132 | 236 | 178 | 121 | 1610 | 172 | 1736 | 1179 |
| ABC, E-morphic's baseline (4 × `if -g; dch; map`) | 109 | 131 | 155 | 176 | 121 | 449 | 174 | 272 | 957 |
| ABC, fixed 8 steps, `dch; map` | 103 | 126 | 163 | 176 | 121 | 336 | 160 | 283 | 943 |
| LevelSyn `pfmap` (max wire) | 119 | 148 | 431 | 203 | 135 | 1898 | 190 | 3509 | 2965 |
| LevelSyn `pwmap` (total wire) | 171 | 203 | 721 | 248 | 124 | 2991 | 261 | 3661 | 3332 |
| PigMap3 released | 107 | 136 | 372 | 176 | 122 | 1817 | 172 | 1595 | 1744 |
| PigMap3 paper flow, no search | 112 | 147 | 366 | 181 | 117 | 1905 | 184 | 2006 | 1690 |
| PigMap3 paper flow, MCTS | 116 | 141 | 377 | 181 | 129 | 1879 | 183 | 1791 | 1690 |
| PigMap3 + single-cell moves | 110 | 147 | 374 | 181 | 122 | 1807 | 187 | 1409 | 1673 |
| 8 steps → PigMap3, no search | 103 | 127 | 188 | 179 | 117 | 363 | 161 | 290 | 870 |
| 8 steps → PigMap3, MCTS | 117 | 126 | 188 | 193 | 129 | 352 | 161 | 283 | 891 |
| 8 steps → PigMap3 + single-cell moves | 107 | 139 | 184 | 177 | 122 | 355 | 171 | 286 | 881 |
| CRISTAL | – | 128 | 189 | 174 | – | 608 | 169 | 419 | 952 |

Versus ABC `dch; map` (negative = faster / smaller, geometric mean, ±1% counts as a tie):

| method | mapped STA | sized STA | **route** | better/tie/worse | route area | circuits |
|---|---|---|---|---|---|---|
| ABC `map` | +11.3% | +13.5% | **+15.0%** | 1/1/7 | +5.5% | 9 |
| ABC, E-morphic's baseline (4 × `if -g; dch; map`) | -37.6% | -40.8% | **-34.6%** | 6/3/0 | +4.4% | 9 |
| ABC, fixed 8 steps, `dch; map` | -39.8% | -46.9% | **-37.3%** | 7/2/0 | -2.5% | 9 |
| LevelSyn `pfmap` (max wire) | +42.5% | +37.6% | **+37.8%** | 0/0/9 | +16.1% | 9 |
| LevelSyn `pwmap` (total wire) | +37.4% | +76.6% | **+76.8%** | 0/0/9 | +27.8% | 9 |
| PigMap3 released | -2.1% | +9.4% | **+9.8%** | 2/3/4 | +22.7% | 9 |
| PigMap3 paper flow, no search | +14.2% | +17.1% | **+14.9%** | 2/0/7 | +6.1% | 9 |
| PigMap3 paper flow, MCTS | +4.8% | +16.8% | **+14.8%** | 0/0/9 | +6.9% | 9 |
| PigMap3 + single-cell moves | -7.6% | +12.1% | **+10.4%** | 2/1/6 | +6.9% | 9 |
| 8 steps → PigMap3, no search | -37.3% | -42.1% | **-36.2%** | 8/1/0 | +1.5% | 9 |
| 8 steps → PigMap3, MCTS | -41.7% | -40.5% | **-34.4%** | 6/0/3 | +3.9% | 9 |
| 8 steps → PigMap3 + single-cell moves | -48.4% | -44.6% | **-35.0%** | 5/3/1 | +1.4% | 9 |
| CRISTAL | -36.3% | -39.6% | **-34.0%** | 7/0/0 | +5.1% | 7 |

Versus PigMap3 paper flow, MCTS (negative = faster / smaller, geometric mean, ±1% counts as a tie):

| method | mapped STA | sized STA | **route** | better/tie/worse | route area | circuits |
|---|---|---|---|---|---|---|
| PigMap3 released | -6.6% | -6.3% | **-4.3%** | 8/0/1 | +14.7% | 9 |
| PigMap3 paper flow, no search | +9.0% | +0.3% | **+0.1%** | 3/3/3 | -0.7% | 9 |
| PigMap3 + single-cell moves | -11.8% | -4.0% | **-3.8%** | 4/3/2 | -0.0% | 9 |

Versus ABC, fixed 8 steps, `dch; map` (negative = faster / smaller, geometric mean, ±1% counts as a tie):

| method | mapped STA | sized STA | **route** | better/tie/worse | route area | circuits |
|---|---|---|---|---|---|---|
| ABC, E-morphic's baseline (4 × `if -g; dch; map`) | +3.6% | +11.6% | **+4.4%** | 2/2/5 | +7.1% | 9 |
| 8 steps → PigMap3, no search | +4.0% | +9.0% | **+1.8%** | 2/2/5 | +4.1% | 9 |
| 8 steps → PigMap3, MCTS | -3.2% | +12.1% | **+4.7%** | 1/3/5 | +6.6% | 9 |
| 8 steps → PigMap3 + single-cell moves | -14.4% | +4.2% | **+3.8%** | 1/2/6 | +4.1% | 9 |
| CRISTAL | +21.3% | +30.6% | **+18.7%** | 1/1/5 | +9.9% | 7 |

P&R runs missing: 0 of 372; runs that met the clock: 63.
