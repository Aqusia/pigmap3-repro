# Public code and netlists of the papers, routed in our flow: every circuit

Made by `s31_public_code.py` from the csv files in this folder. Delay in ps (mean ± standard deviation of P&R seeds 0, 2, 3) / cell area in um². Averages are geometric means of ratios; negative = faster or smaller. – = not available or not all seeds finished.

## 1. EPFL circuits

Clock periods (ps): ctrl 29, int2float 51.3, router 80.3, cavlc 70, dec 51, priority 144.5, i2c 77.8, adder 208.5, max 351.9, bar 206, sin 1172.3, arbiter 184.1, voter 549.6, square 490.6, multiplier 1201.3, mem_ctrl 660.8

| circuit | dch; map | fixed 8 steps | E-morphic's ABC baseline | ORFS script | map only |
|---|---:|---:|---:|---:|---:|
| ctrl | 85 ± 2 / 14 | 79 ± 1 / 14 | 83 ± 0 / 13 | 79 ± 4 / 14 | 83 ± 0 / 15 |
| int2float | 106 ± 1 / 19 | 104 ± 1 / 18 | 104 ± 3 / 20 | 106 ± 3 / 18 | 118 ± 2 / 22 |
| router | 228 ± 6 / 29 | 144 ± 1 / 21 | 153 ± 4 / 28 | 131 ± 1 / 24 | 348 ± 6 / 31 |
| cavlc | 152 ± 4 / 48 | 156 ± 1 / 51 | 151 ± 2 / 49 | 148 ± 6 / 53 | 158 ± 2 / 52 |
| dec | 97 ± 3 / 62 | 97 ± 3 / 62 | 97 ± 3 / 62 | 100 ± 2 / 63 | 97 ± 3 / 62 |
| priority | 1602 ± 6 / 84 | 293 ± 3 / 54 | 439 ± 1 / 69 | 208 ± 2 / 62 | 1760 ± 10 / 88 |
| i2c | 131 ± 5 / 106 | 128 ± 2 / 106 | 141 ± 2 / 100 | 132 ± 0 / 107 | 144 ± 2 / 122 |
| adder | 1575 ± 12 / 117 | 259 ± 7 / 146 | 261 ± 1 / 186 | 489 ± 1 / 163 | 1739 ± 4 / 125 |
| max | 995 ± 10 / 261 | 542 ± 4 / 368 | 550 ± 5 / 618 | 554 ± 6 / 381 | 1608 ± 23 / 250 |
| bar | 246 ± 7 / 271 | 231 ± 9 / 231 | 219 ± 3 / 228 | 254 ± 4 / 267 | 228 ± 4 / 233 |
| sin | 1806 ± 7 / 574 | 1625 ± 18 / 803 | 1762 ± 3 / 3037 | 1675 ± 4 / 909 | 2035 ± 7 / 500 |
| arbiter | 633 ± 6 / 657 | 241 ± 7 / 445 | 259 ± 7 / 552 | 274 ± 5 / 518 | 628 ± 8 / 684 |
| voter | 749 ± 5 / 1810 | 762 ± 5 / 1345 | 735 ± 8 / 1700 | 775 ± 1 / 1998 | 883 ± 7 / 1913 |
| square | 1644 ± 2 / 1316 | 684 ± 4 / 2185 | 681 ± 8 / 2519 | 934 ± 10 / 2707 | 1846 ± 10 / 1315 |
| multiplier | 2323 ± 8 / 2249 | 1573 ± 9 / 2449 | 1628 ± 7 / 4392 | 1907 ± 8 / 3330 | 2312 ± 5 / 2068 |
| mem_ctrl | 912 ± 9 / 2221 | 734 ± 32 / 2423 | 716 ± 11 / 2568 | 717 ± 6 / 2037 | 1078 ± 18 / 2466 |

| circuit | E-morphic | CRISTAL | PigMap2 + sizing | PigMap2 as published |
|---|---:|---:|---:|---:|
| ctrl | 83 ± 2 / 13 | – | 111 ± 0 / 17 | 108 ± 1 / 22 |
| int2float | 102 ± 4 / 21 | 103 ± 1 / 20 | 152 ± 0 / 25 | 153 ± 0 / 28 |
| router | 135 ± 0 / 22 | 181 ± 4 / 35 | 397 ± 3 / 33 | 395 ± 1 / 34 |
| cavlc | 145 ± 1 / 55 | 152 ± 0 / 58 | 200 ± 2 / 59 | 192 ± 1 / 72 |
| dec | 106 ± 3 / 65 | – | 109 ± 4 / 65 | 116 ± 0 / 87 |
| priority | 293 ± 1 / 56 | 543 ± 10 / 65 | 2121 ± 3 / 97 | 2114 ± 1 / 102 |
| i2c | 123 ± 2 / 104 | 141 ± 2 / 103 | 169 ± 1 / 142 | 168 ± 1 / 167 |
| adder | 527 ± 3 / 134 | 377 ± 6 / 135 | 1679 ± 1 / 116 | 1573 ± 3 / 136 |
| max | 564 ± 13 / 270 | 582 ± 4 / 344 | 2385 ± 8 / 279 | 2332 ± 22 / 312 |
| bar | 237 ± 8 / 224 | 228 ± 9 / 231 | 231 ± 3 / 356 | 227 ± 4 / 360 |
| sin | 1630 ± 3 / 943 | 1603 ± 10 / 980 | 1989 ± 4 / 424 | 1942 ± 6 / 465 |
| arbiter | 298 ± 3 / 452 | 286 ± 4 / 475 | 817 ± 6 / 817 | 788 ± 0 / 893 |
| voter | – | 764 ± 4 / 1355 | 784 ± 6 / 1209 | 794 ± 1 / 1475 |
| square | 807 ± 7 / 1970 | 757 ± 3 / 1850 | 2462 ± 2 / 1363 | 2446 ± 17 / 1547 |
| multiplier | 1710 ± 10 / 2796 | 1704 ± 26 / 2903 | 2609 ± 5 / 1601 | – |
| mem_ctrl | 750 ± 9 / 2232 | 754 ± 12 / 2632 | 1154 ± 1 / 3020 | – |

### Against `dch; map` and the fixed 8 steps

| delay | E-morphic vs dch; map | E-morphic vs fixed 8 steps | CRISTAL vs dch; map | CRISTAL vs fixed 8 steps | fixed 8 steps vs dch; map |
|---|---:|---:|---:|---:|---:|
| ctrl | −2.4% | +5.7% | – | – | −7.6% |
| int2float | −3.4% | −2.3% | −2.3% | −1.2% | −1.1% |
| router | −40.9% | −6.8% | −20.5% | +25.3% | −36.6% |
| cavlc | −4.4% | −7.0% | +0.1% | −2.6% | +2.7% |
| dec | +8.9% | +8.9% | – | – | +0.0% |
| priority | −81.7% | −0.1% | −66.1% | +85.3% | −81.7% |
| i2c | −6.1% | −3.6% | +7.2% | +10.0% | −2.6% |
| adder | −66.5% | +103.3% | −76.1% | +45.2% | −83.5% |
| max | −43.3% | +4.1% | −41.4% | +7.5% | −45.5% |
| bar | −3.4% | +2.9% | −7.1% | −1.0% | −6.2% |
| sin | −9.8% | +0.3% | −11.3% | −1.3% | −10.1% |
| arbiter | −52.9% | +23.7% | −54.9% | +18.4% | −61.9% |
| voter | – | – | +2.0% | +0.3% | +1.6% |
| square | −50.9% | +17.9% | −53.9% | +10.7% | −58.4% |
| multiplier | −26.4% | +8.7% | −26.6% | +8.3% | −32.3% |
| mem_ctrl | −17.8% | +2.1% | −17.4% | +2.7% | −19.5% |
| **average** | **−33.3%** | **+8.3%** | **−32.4%** | **+12.9%** | **−36.5%** |
| median | −17.8% | +2.9% | −18.9% | +7.9% | −14.8% |
| faster / within 1% / slower | 14 / 0 / 1 | 4 / 2 / 9 | 11 / 1 / 2 | 4 / 1 / 9 | 13 / 1 / 2 |
| area, average | +1.8% | −0.1% | +8.4% | +8.5% | −0.0% |

### E-morphic and CRISTAL against E-morphic's own ABC baseline

| delay | E-morphic vs E-morphic's ABC baseline | CRISTAL vs E-morphic's ABC baseline |
|---|---:|---:|
| ctrl | −0.5% | – |
| int2float | −1.5% | −0.4% |
| router | −12.2% | +18.1% |
| cavlc | −3.7% | +0.8% |
| dec | +8.9% | – |
| priority | −33.4% | +23.5% |
| i2c | −12.6% | −0.3% |
| adder | +102.4% | +44.5% |
| max | +2.6% | +5.9% |
| bar | +8.5% | +4.4% |
| sin | −7.5% | −9.0% |
| arbiter | +15.0% | +10.1% |
| voter | – | +4.0% |
| square | +18.4% | +11.2% |
| multiplier | +5.0% | +4.7% |
| mem_ctrl | +4.7% | +5.3% |
| **average** | **+3.4%** | **+8.1%** |
| median | +2.6% | +5.0% |
| faster / within 1% / slower | 6 / 1 / 8 | 1 / 3 / 10 |
| area, average | −21.0% | −17.5% |

### PigMap2

| delay | PigMap2 + sizing vs dch; map | PigMap2 + sizing vs fixed 8 steps | PigMap2 + sizing vs map only | PigMap2 as published vs dch; map | PigMap2 as published vs fixed 8 steps |
|---|---:|---:|---:|---:|---:|
| ctrl | +30.4% | +41.1% | +33.2% | +27.4% | +37.9% |
| int2float | +43.9% | +45.5% | +28.9% | +44.7% | +46.3% |
| router | +74.5% | +175.0% | +14.0% | +73.5% | +173.6% |
| cavlc | +31.7% | +28.2% | +26.4% | +26.5% | +23.1% |
| dec | +12.1% | +12.1% | +12.1% | +19.1% | +19.1% |
| priority | +32.4% | +624.4% | +20.5% | +32.0% | +622.1% |
| i2c | +28.6% | +32.0% | +17.4% | +27.6% | +31.0% |
| adder | +6.6% | +547.0% | −3.5% | −0.2% | +506.1% |
| max | +139.7% | +340.2% | +48.3% | +134.4% | +330.5% |
| bar | −5.9% | +0.3% | +1.5% | −7.7% | −1.7% |
| sin | +10.1% | +22.4% | −2.3% | +7.5% | +19.5% |
| arbiter | +29.1% | +238.9% | +30.1% | +24.4% | +226.6% |
| voter | +4.7% | +3.0% | −11.2% | +5.9% | +4.3% |
| square | +49.8% | +259.8% | +33.4% | +48.8% | +257.4% |
| multiplier | +12.3% | +65.8% | +12.9% | – | – |
| mem_ctrl | +26.5% | +57.2% | +7.1% | – | – |
| **average** | **+29.5%** | **+103.8%** | **+15.7%** | **+29.4%** | **+108.1%** |
| median | +28.8% | +51.4% | +15.7% | +27.0% | +42.1% |
| faster / within 1% / slower | 1 / 0 / 15 | 0 / 1 / 15 | 3 / 0 / 13 | 1 / 1 / 12 | 1 / 0 / 13 |
| area, average | +7.7% | +7.7% | +4.7% | +24.7% | +26.3% |

## 2. CPA-Remap

`cpa0` = as released, `cpa2` = looser setting (`dch; map`, a path may get 10% slower). The reference is the same routed netlist sent through P&R again without a change (`ctl`). Runs where CPA-Remap replaced no cell equal the reference and were not routed.

### Starting from `fixed 8 steps`

| circuit | routed again, no change | cells replaced, cpa0 | cpa0 | cells replaced, cpa2 | cpa2 |
|---|---:|---:|---:|---:|---:|
| ctrl | 78 | 0 | – | 17 | 78 (−0.2%) |
| int2float | 108 | 0 | – | 0 | – |
| router | 146 | 2 | 147 (+0.8%) | 2 | 148 (+1.3%) |
| cavlc | 153 | 2 | 152 (−0.9%) | 61 | 152 (−0.4%) |
| dec | – | 0 | – | 0 | – |
| priority | 297 | 0 | – | 79 | 301 (+1.5%) |
| i2c | 131 | 19 | 130 (−0.6%) | 113 | 135 (+3.1%) |
| adder | 271 | 37 | 265 (−2.3%) | 187 | 271 (−0.0%) |
| max | 542 | 24 | 541 (−0.3%) | 32 | 545 (+0.6%) |
| bar | 227 | 12 | 225 (−1.1%) | 28 | 223 (−1.7%) |
| sin | 1627 | 12 | 1624 (−0.2%) | 47 | 1595 (−1.9%) |
| arbiter | 241 | 4 | 240 (−0.2%) | 63 | 242 (+0.3%) |
| voter | – | 0 | – | 0 | – |
| square | 692 | 66 | 692 (−0.1%) | 161 | 698 (+0.8%) |
| multiplier | – | 33 | – | 92 | – |
| mem_ctrl | – | 4 | – | 96 | – |
| **average delay** | | | **−0.5%** (9 circuits) | | **+0.3%** (11 circuits) |
| average area | | | +0.5% | | +2.2% |

### Starting from `dch; map`

| circuit | routed again, no change | cells replaced, cpa0 | cpa0 | cells replaced, cpa2 | cpa2 |
|---|---:|---:|---:|---:|---:|
| ctrl | 86 | 0 | – | 6 | 86 (+0.5%) |
| int2float | 103 | 0 | – | 23 | 105 (+1.5%) |
| router | 228 | 0 | – | 0 | – |
| cavlc | 154 | 0 | – | 37 | 155 (+0.8%) |
| dec | – | 0 | – | 0 | – |
| priority | 1599 | 2 | 1607 (+0.5%) | 4 | 1604 (+0.3%) |
| i2c | 134 | 8 | 132 (−1.0%) | 158 | 134 (+0.4%) |
| adder | 1581 | 22 | 1589 (+0.5%) | 132 | 1595 (+0.9%) |
| max | 1032 | 20 | 1014 (−1.7%) | 276 | 1014 (−1.8%) |
| bar | 241 | 40 | 239 (−0.8%) | 156 | 243 (+0.9%) |
| sin | 1810 | 18 | 1808 (−0.1%) | 52 | 1797 (−0.7%) |
| arbiter | 648 | 5 | 643 (−0.7%) | 3707 | 620 (−4.2%) |
| voter | – | 0 | – | 0 | – |
| square | 1608 | 26 | 1604 (−0.3%) | 90 | 1606 (−0.1%) |
| multiplier | – | 8 | – | 16 | – |
| mem_ctrl | – | 33 | – | 260 | – |
| **average delay** | | | **−0.4%** (8 circuits) | | **−0.1%** (11 circuits) |
| average area | | | +0.2% | | +2.3% |

## 3. PigMap3's own designs (IWLS 2005)

Delay = period of the first clock − worst slack. Clock = the authors' period times the factor in brackets, tightened where every netlist met it.

| circuit | Yosys (authors) | PigMap3 (authors) | Yosys + sizing | PigMap3 + sizing | dch; map + sizing | fixed 8 steps |
|---|---:|---:|---:|---:|---:|---:|
| mem_ctrl (×1) | 602 ± 3 / 1003 | 563 ± 8 / 943 | 575 ± 2 / 1027 | 566 ± 8 / 949 | 514 ± 4 / 1019 | 501 ± 4 / 1041 |
| usb_funct (×1) | 404 ± 12 / 1468 | 210 ± 3 / 1230 | 369 ± 6 / 1486 | 191 ± 7 / 1239 | 212 ± 2 / 1368 | 166 ± 4 / 1349 |
| pci_bridge (×1) | 643 ± 6 / 2245 | 635 ± 9 / 2075 | 653 ± 10 / 2248 | 621 ± 3 / 2084 | 632 ± 4 / 2162 | 612 ± 4 / 2158 |
| systemcaes (×0.7) | 580 ± 11 / 946 | 505 ± 2 / 780 | 555 ± 3 / 950 | 494 ± 5 / 778 | 529 ± 5 / 936 | 507 ± 11 / 887 |
| aes_core (×0.7) | 420 ± 5 / 1367 | 397 ± 3 / 1132 | 407 ± 2 / 1362 | 398 ± 0 / 1132 | 406 ± 1 / 1326 | 410 ± 7 / 1374 |
| ac97_ctrl (×0.7) | 227 ± 8 / 1441 | 213 ± 4 / 1343 | 223 ± 5 / 1480 | 215 ± 7 / 1392 | 217 ± 4 / 1399 | 214 ± 4 / 1431 |
| des_perf (×0.5) | 284 ± 4 / 2191 | 286 ± 9 / 2132 | 271 ± 8 / 2200 | 302 ± 5 / 2214 | 282 ± 2 / 2940 | 281 ± 8 / 2979 |

| delay | PigMap3 (authors) vs Yosys (authors) | PigMap3 + sizing vs Yosys + sizing | fixed 8 steps vs Yosys + sizing | fixed 8 steps vs PigMap3 + sizing | dch; map + sizing vs PigMap3 + sizing |
|---|---:|---:|---:|---:|---:|
| mem_ctrl (×1) | −6.5% | −1.7% | −12.9% | −11.4% | −9.2% |
| usb_funct (×1) | −47.9% | −48.3% | −55.1% | −13.1% | +11.3% |
| pci_bridge (×1) | −1.2% | −4.8% | −6.2% | −1.4% | +1.8% |
| systemcaes (×0.7) | −13.0% | −11.0% | −8.7% | +2.6% | +7.0% |
| aes_core (×0.7) | −5.5% | −2.2% | +0.6% | +2.9% | +1.9% |
| ac97_ctrl (×0.7) | −6.4% | −3.9% | −3.9% | −0.1% | +1.3% |
| des_perf (×0.5) | +0.5% | +11.4% | +3.8% | −6.8% | −6.7% |
| **average** | **−13.2%** | **−10.8%** | **−14.4%** | **−4.1%** | **+0.8%** |
| median | −6.4% | −3.9% | −6.2% | −1.4% | +1.8% |
| faster / within 1% / slower | 6 / 1 / 0 | 6 / 0 / 1 | 5 / 1 / 1 | 4 / 1 / 2 | 2 / 0 / 5 |
| area, average | −10.8% | −10.5% | +1.2% | +13.1% | +12.7% |
| power, average | +0.3% | +0.7% | +5.3% | +4.6% | +4.4% |

### Worst slack and power

Worst slack in ps (negative = too slow) / power in mW.

| design | Yosys (authors) | PigMap3 (authors) | Yosys + sizing | PigMap3 + sizing | dch; map + sizing | fixed 8 steps |
|---|---:|---:|---:|---:|---:|---:|
| mem_ctrl (×1) | −502 / 35.3 | −463 / 36.3 | −475 / 35.9 | −466 / 37.0 | −414 / 37.4 | −401 / 38.8 |
| usb_funct (×1) | −304 / 28.0 | −110 / 26.6 | −269 / 28.0 | −91 / 26.5 | −112 / 27.2 | −66 / 26.4 |
| pci_bridge (×1) | −163 / 16.9 | −155 / 17.8 | −173 / 16.8 | −141 / 18.1 | −152 / 17.4 | −132 / 18.4 |
| systemcaes (×0.7) | −90 / 7.0 | −15 / 7.5 | −65 / 7.3 | −4 / 7.8 | −39 / 8.8 | −17 / 8.5 |
| aes_core (×0.7) | −28 / 15.1 | −5 / 13.9 | −15 / 15.3 | −6 / 14.3 | −14 / 14.7 | −18 / 14.9 |
| ac97_ctrl (×0.7) | −59 / 36.4 | −45 / 36.3 | −55 / 37.2 | −47 / 36.9 | −49 / 37.1 | −46 / 37.2 |
| des_perf (×0.5) | −19 / 46.1 | −21 / 46.3 | −6 / 47.2 | −37 / 47.7 | −17 / 54.9 | −16 / 53.7 |

### `wb_conmax`: how often the router finished

Three seeds at each of two clocks (×1, ×0.7). Violations left = after the last complete iteration when the run was stopped.

| netlist | core area (um²) | finished | violations left in the others |
|---|---:|---:|---|
| Yosys (authors) | 3863 | 6 / 6 | – |
| PigMap3 (authors) | 4074 | 0 / 6 | 913, 1,554, 1,721, 2,117, 2,479, 2,658 |
| Yosys + sizing | 4633 | 6 / 6 | – |
| PigMap3 + sizing | 4856 | 5 / 6 | 1 |
| dch; map + sizing | 3796 | 1 / 6 | 811, 859, 978, 1,102, 1,510 |
| fixed 8 steps | 3870 | 0 / 6 | 1,003, 1,334, 1,638, 1,768, 2,967, 3,029 |
