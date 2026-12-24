# Searching ABC recipes: random vs greedy vs MCTS (estimated delay = STA after sizing, no wires)

| bench | original | random mean (best–worst) | greedy mean (best–worst) | mcts mean (best–worst) |
|---|---|---|---|---|
| bar | 137 | 124 (124–126) | 121 (119–124) | 124 (124–125) |
| sin | 1838 | 1601 (1585–1622) | 1536 (1486–1588) | 1598 (1584–1622) |
| arbiter | 457 | 154 (150–157) | 150 (140–156) | 146 (141–152) |
| voter | 630 | 601 (595–607) | 592 (583–600) | 590 (583–594) |
| square | 1308 | 564 (553–571) | 476 (475–476) | 493 (490–496) |
| multiplier | 2201 | 1543 (1522–1563) | 1375 (1340–1415) | 1470 (1446–1482) |
| log2 | 3254 | 2994 (2975–3015) | 2978 (2970–2984) | 2982 (2975–2987) |
| mem_ctrl | 811 | 510 (470–540) | 447 (438–455) | 501 (474–534) |

| evaluations | random vs original | greedy vs original | mcts vs original | greedy vs random | MCTS vs random | MCTS vs greedy |
|---|---|---|---|---|---|---|
| 10 | -21.2% | -19.8% | -23.8% | +1.7% (5 / 1 / 2) | -3.4% (4 / 1 / 3) | -5.0% (2 / 2 / 4) |
| 25 | -26.9% | -32.0% | -29.4% | -7.0% (7 / 0 / 1) | -3.4% (4 / 1 / 3) | +3.9% (0 / 2 / 6) |
| 50 | -30.2% | -35.4% | -32.9% | -7.4% (8 / 0 / 0) | -3.8% (6 / 2 / 0) | +3.9% (1 / 1 / 6) |
| 100 | -32.3% | -36.6% | -34.5% | -6.4% (8 / 0 / 0) | -3.4% (5 / 3 / 0) | +3.3% (1 / 2 / 5) |

Steps in the 72 winning recipes: ifg 71, ifx 45, rfz 39, rwz 34, dchif 27, rs 26, b 22, dmf 22, syn4 16, nf 15, dc2 14, amap 14, dm 12, dma 11, syn2 9

Distinct structures out of 101, mean: random 91, greedy 99, mcts 98
