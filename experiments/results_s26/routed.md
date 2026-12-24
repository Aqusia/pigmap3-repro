# Routed delay (ps), mean over P&R seeds 0, 2, 3 (searches: also over 3 search seeds)

| method | ctrl (53) | int2float (73) | router (98) | cavlc (84) | dec (75) | priority (101) | i2c (96) | adder (161) | max (190) | bar (134) | arbiter (145) | sin (1385) | voter (545) | square (439) | multiplier (484) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| best of 4 recipes | 77 | 103 | 131 | 149 | 100 | 209 | 128 | 250 | 558 | 221 | 241 | 1575 | 744 | 690 | 1582 |
| + better sizing | 75 | 102 | 131 | 146 | 101 | 200 | 123 | 233 | 539 | 213 | 230 | 1544 | 724 | 672 | 1553 |
| search | 81 | 102 | 122 | 145 | 100 | 137 | 128 | 250 | 518 | 223 | 247 | 1567 | 723 | 660 | – |
| search + better sizing | 78 | 99 | 125 | 144 | 101 | 138 | 122 | 241 | 531 | 227 | – | – | – | – | – |
| textbook + better sizing, no search | – | – | – | – | – | 146 | – | 254 | 312 | – | – | – | 702 | 643 | 778 |
| search from textbook + better sizing | – | – | – | – | – | 139 | – | 238 | 312 | – | – | – | – | – | – |

| A vs B | estimate | **routed** | median | better/tie/worse | area | circuits |
|---|---|---|---|---|---|---|
| + better sizing vs best of 4 recipes | -7.4% | **-2.7%** | -2.6% | 12/2/1 | +1.4% | 15 |
| search vs best of 4 recipes | -11.2% | **-4.2%** | -1.1% | 7/5/2 | +2.3% | 14 |
| search + better sizing vs best of 4 recipes | -17.3% | **-6.1%** | -4.1% | 7/0/3 | +2.0% | 10 |
| search + better sizing vs search | -4.2% | **-0.7%** | +0.1% | 4/2/4 | -0.6% | 10 |
| textbook + better sizing, no search vs best of 4 recipes | -39.2% | **-25.5%** | -18.6% | 5/0/1 | +23.0% | 6 |
| textbook + better sizing, no search vs search | -18.1% | **-9.4%** | -2.7% | 3/0/2 | +13.8% | 5 |
| search from textbook + better sizing vs search + better sizing | -19.8% | **-16.4%** | -1.1% | 2/1/0 | -0.1% | 3 |
| search from textbook + better sizing vs textbook + better sizing, no search | +0.7% | **-3.5%** | -4.3% | 2/1/0 | -15.2% | 3 |
| search from textbook + better sizing vs best of 4 recipes | -41.9% | **-29.2%** | -33.4% | 3/0/0 | +7.4% | 3 |

339 (circuit, method, seed) results; reached the clock: {'ctrl': 0, 'int2float': 0, 'router': 0, 'cavlc': 0, 'dec': 0, 'priority': 0, 'i2c': 0, 'adder': 0, 'max': 0, 'bar': 0, 'arbiter': 0, 'sin': 0, 'voter': 0, 'square': 0, 'multiplier': 0}.
