# Routed delay (ps), mean over P&R seeds 0, 2, 3

| method | ctrl (53) | int2float (71) | router (97) | cavlc (90) | dec (81) | priority (101) | i2c (96) | adder (193) | max (343) | bar (138) | arbiter (145) | sin (1385) | voter (545) | square (439) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 8 steps, ABC `map` | 76 | 110 | 169 | 149 | 99 | 322 | 133 | 273 | 561 | 221 | – | – | – | – |
| 8 steps, `emap` | 80 | 104 | 173 | 153 | 100 | 342 | 132 | 270 | 558 | 218 | – | – | – | – |
| 8 steps, `dch; map` | 77 | 105 | 140 | 152 | 99 | 301 | 127 | 271 | 556 | 227 | 241 | 1575 | 759 | 690 |
| E-morphic baseline | 83 | 108 | 152 | 155 | 99 | 401 | 135 | 253 | 538 | 218 | – | – | – | – |
| ORFS script | 75 | 103 | 130 | 142 | 100 | 209 | 130 | 501 | 551 | 254 | 275 | 1675 | 772 | 947 |
| best of 4 recipes by estimate | 77 | 103 | 130 | 155 | 99 | 209 | 130 | 253 | 556 | 218 | 241 | 1575 | 744 | 690 |
| search, AIG moves (3 seeds) | 81 | 101 | 122 | 144 | 99 | 137 | 129 | 251 | 516 | 225 | 247 | 1567 | 723 | 660 |
| search, mixed moves (3 seeds) | 75 | 98 | 122 | 148 | 99 | 152 | 122 | 248 | 532 | 223 | 251 | 1560 | 740 | 654 |

| A vs B | estimate | **routed** | median | better/tie/worse | area | circuits |
|---|---|---|---|---|---|---|
| 8 steps, `emap` vs 8 steps, ABC `map` | +4.0% | **+0.7%** | +0.3% | 3/2/5 | -0.0% | 10 |
| 8 steps, `emap` vs 8 steps, `dch; map` | +11.7% | **+4.0%** | +0.8% | 1/4/5 | +2.4% | 10 |
| search, AIG moves (3 seeds) vs best of 4 recipes by estimate | -11.2% | **-4.5%** | -1.8% | 8/3/3 | +2.5% | 14 |
| search, mixed moves (3 seeds) vs best of 4 recipes by estimate | -11.1% | **-4.5%** | -3.4% | 9/3/2 | +8.6% | 14 |
| search, mixed moves (3 seeds) vs search, AIG moves (3 seeds) | +0.0% | **-0.0%** | -0.2% | 5/4/5 | +6.0% | 14 |
| best of 4 recipes by estimate vs 8 steps, `dch; map` | -6.3% | **-3.7%** | +0.0% | 6/6/2 | +3.4% | 14 |

444 (circuit, method, seed) results; reached the clock: {'ctrl': 0, 'int2float': 0, 'router': 0, 'cavlc': 0, 'dec': 0, 'priority': 0, 'i2c': 0, 'adder': 0, 'max': 0, 'bar': 0, 'arbiter': 0, 'sin': 0, 'voter': 0, 'square': 0}.
