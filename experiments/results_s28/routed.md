# Routed delay in ps (cell area), mean over P&R seeds 0, 2, 3; same clock, floorplan and router

| flow | adder (161) | max (190) | priority (101) | square (439) | voter (545) | multiplier (484) |
|---|---|---|---|---|---|---|
| EPFL netlist, best of 4 recipes | 250 (184) | 558 (357) | 209 (62) | 690 (2170) | 744 (1688) | 1582 (2472) |
| textbook, lowest estimate | 254 (334) | 312 (531) | 146 (47) | 643 (2617) | 702 (1162) | 778 (5071) |
| textbook, Sklansky inside | 221 (185) | – | – | 640 (2396) | 699 (1286) | 763 (4861) |
| ORFS from RTL, default | 331 (216) | 701 (427) | 156 (55) | 876 (1733) | 927 (425) | 889 (1963) |
| ORFS from RTL, Booth | – | – | – | 914 (1915) | – | 867 (2498) |
| ORFS from RTL, operator swapping | 278 (267) | 821 (475) [2] | 171 (55) | 817 (1807) | 950 (426) | 823 (2096) |
| ORFS from RTL, area mode | 237 (327) | 585 (484) | 615 (59) | 794 (1842) | 901 (423) | 790 (2099) |
| Yosys architecture, our mapping and sizing | 254 (343) | 567 (488) | 144 (44) | 851 (5648) | 829 (1285) | 883 (4198) |
| ORFS default, all pairs compared at once in RTL | – | 389 (468) | – | – | – | – |
| ORFS swapping, all pairs in RTL | – | 483 (755) | – | – | – | – |
| ORFS area mode, all pairs in RTL | – | 341 (630) | – | – | – | – |
| Yosys + ours, all pairs in RTL | – | 313 (517) | – | – | – | – |

Adder, every Yosys choice through our mapping and sizing: brentkung 245 (233), koggestone 254 (343), hancarlson 257 (231), sklansky 239 (188).
