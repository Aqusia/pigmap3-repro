# Yosys architectures through our mapping and sizing (estimate, ps, no wires; area in brackets)

| RTL | best Yosys choice | best textbook (s24) | best of 4 recipes, better sizing | Yosys, all adder choices (best mapping each) |
|---|---|---|---|---|
| adder | 163 (220) koggestone, `dch` | 146 (211) | 173 | brentkung 170, koggestone 163, hancarlson 165, sklansky 170 |
| max | 381 (340) koggestone, `dch` | 180 (371) | 364 | brentkung 386, koggestone 381, hancarlson 385, sklansky 405 |
| max_onehot | 195 (354) brentkung, `f8` | 180 (371) | 364 | brentkung 195, koggestone 202, hancarlson 206, sklansky 195 |
| priority | 94 (24) brentkung, `emo2` | 97 (24) | 141 | brentkung 94 |
| square | 589 (4334) koggestone-booth, `emo2` | 426 (1966) | 457 | brentkung 626, koggestone 590, hancarlson 592, sklansky 592, brentkung-booth 608, koggestone-booth 589, hancarlson-booth 596, sklansky-booth 600 |
| multiplier | 577 (3390) hancarlson, `dch` | 504 (3900) | 1316 | brentkung 614, koggestone 581, hancarlson 577, sklansky 583, brentkung-booth 593, koggestone-booth 588, hancarlson-booth 601, sklansky-booth 591 |
| voter | 671 (961) koggestone, `f8` | 527 (845) | 564 | brentkung 681, koggestone 671, hancarlson 673, sklansky 676 |
