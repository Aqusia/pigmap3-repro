# Picking the netlist with a better estimator

Route delay = mean over 3 placement seeds (ps). Per bench: mean over the 6 search runs (random s1–3, MCTS s1–3, no-wire reward). by_map = PigMap3's pick (smallest mapper STA); by_rsz = smallest Poracle+repair estimate among the same run's netlists; by_rsz+ = also allowed to pick the no-search netlists. No search: mapper's choice (smaller mapper STA of DP / DP+repair) vs coord_rsz's choice.

| bench | cands/run | by_map | by_rsz | by_rsz+ | no search (mapper pick) | no search (rsz pick) | same pick (map=rsz) |
|---|---|---|---|---|---|---|---|
| bar | 35 | 429.2 | 421.0 | 421.0 | 427.3 | 427.3 | 0/6 |
| sin | 81 | 2254.1 | 2190.9 | 2190.9 | 2112.3 | 2112.3 | 1/6 |
| arbiter | 33 | 665.5 | 665.5 | 656.1 | 656.1 | 656.1 | 6/6 |
| voter | 35 | 907.8 | 908.0 | 913.6 | 914.8 | 914.8 | 2/6 |
| square | 35 | 2034.3 | 2034.3 | 2034.3 | 2170.5 | 2170.5 | 6/6 |
| sqrt | (not scored) |||||||
| multiplier | 35 | 2662.6 | 2647.7 | 2647.7 | 2651.4 | 2651.4 | 1/6 |
| log2 | 36 | 4487.9 | 4482.3 | (routing) | 4505.1 | (routing) | 0/6 |
| mem_ctrl | 36 | 2109.5 | 2189.2 | 2189.2 | 1942.7 | 2031.6 | 0/6 |

| comparison | geomean | better / tie / worse | benches |
|---|---|---|---|
| by_rsz vs by_map | -0.2% | 3 / 4 / 1 | 8 |
| by_rsz+ vs by_map | -0.3% | 4 / 1 / 2 | 7 |
| by_rsz+ vs no search (mapper pick) | +1.1% | 2 / 3 / 2 | 7 |
| by_map vs no search (mapper pick) | +1.2% | 2 / 3 / 3 | 8 |
| no search: rsz pick vs mapper pick | +0.6% | 0 / 6 / 1 | 7 |

Mean of 2 placement seeds only (third still routing): mem_ctrl/c112
