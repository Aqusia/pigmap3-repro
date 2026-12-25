# Structure search: AIG moves only, or with other representations

38 pairs (circuit x seed). Best estimated delay after k evaluations against the best of the four known recipes:

| k | AIG moves | mixed moves | mixed vs AIG | better/tie/worse (circuit means) |
|---|---|---|---|---|
| 10 | -6.2% | -5.4% | +0.8% | 3/7/4 |
| 20 | -8.5% | -8.0% | +0.6% | 4/5/5 |
| 40 | -10.7% | -10.7% | +0.1% | 4/4/6 |
| 60 | -11.9% | -11.7% | +0.2% | 4/6/4 |

| circuit | best recipe | AIG moves (mean, area) | mixed (mean, area) | difference |
|---|---|---|---|---|
| bar | 129 | 121 (200) | 122 (191) | +0.7% |
| sin | 1575 | 1513 (605) | 1511 (619) | -0.2% |
| arbiter | 153 | 148 (301) | 131 (341) | -11.1% |
| voter | 629 | 585 (929) | 602 (1159) | +2.9% |
| square | 478 | 462 (1700) | 459 (1830) | -0.7% |
| adder | 211 | 191 (112) | 189 (122) | -1.2% |
| max | 390 | 360 (280) | 367 (311) | +2.0% |
| cavlc | 73 | 68 (35) | 68 (36) | +0.5% |
| ctrl | 32 | 27 (7) | 29 (7) | +7.6% |
| dec | 57 | 57 (25) | 57 (25) | +0.0% |
| i2c | 83 | 81 (53) | 75 (57) | -7.3% |
| int2float | 57 | 50 (11) | 47 (12) | -4.2% |
| priority | 161 | 83 (31) | 95 (37) | +14.0% |
| router | 89 | 77 (12) | 77 (12) | -0.3% |

Moves on the winning paths of the mixed search: `ifx` 13, `speed` 12, `ifg8` 11, `rwz` 10, `rfz` 10, `ifg` 10, `xmg` 9, `bal` 9, `esop` 8, `sop` 8, `mig` 7, `mix` 7, `rf` 6, `xag` 6, `dm` 6, `dchif` 6, `syn4` 5, `rw` 5, `dma` 4, `xagbal` 4, `rs` 3, `syn2` 2.

Equivalence of the winners: 76 proved, 0 not finished, 0 failed.
