# Textbook architectures against the ABC recipes and the search (sized STA, ps, no wires)

| circuit | best of 4 recipes (area) | search, 60 evaluations: best seed (area) | best textbook (area) | which |
|---|---|---|---|---|
| adder | 211 (110) | 181 (128) | 146 (211) | koggestone, `map` |
| max | 390 (234) | 348 (286) | 180 (371) | onehot3, `map` |
| priority | 161 (37) | 79 (29) | 97 (24) | tree, `f8` |
| square | 478 (1560) | 454 (1850) | 426 (1966) | koggestone, `dch` |
| multiplier | 1433 (1896) | – | 504 (3900) | koggestone, `dch` |
| voter | 629 (1174) | 573 (888) | 527 (845) | hancarlson, `f8` |
