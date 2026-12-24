# Stage 0: other mapping knobs, no search

Route delay (ps) = period − WNS after ORFS P&R, mean over 3 placement seeds. Bold = best in the row.

| bench | PigMap no search | PigMap best search | g100_dpr | g400_dpr | dpr_size | abc_map | abc_dch_map | abc_dch_nf | abc_dch_mapD | abc_dch_map_size |
|---|---|---|---|---|---|---|---|---|---|---|
| bar | 427.3 | 415.4 | 448.4 | 409.7 | 412.5 | 419.9 | 441.4 | 398.2 | **390.9** | 434.2 |
| sin | 2112.3 | 2112.3 | 2155.0 | 2098.2 | 2028.7 | 2148.3 | **1979.7** | 1991.3 | 2071.7 | 1986.6 |
| arbiter | 656.1 | 656.1 | 670.0 | 668.8 | 633.4 | 667.6 | 676.2 | 669.4 | 663.8 | **629.7** |
| voter | 914.8 | 897.3 | 898.1 | 881.0 | 847.8 | 918.0 | 799.3 | 794.2 | 815.1 | **749.9** |
| square | 2170.5 | 2000.5 | 2111.0 | 2367.5 | 1897.7 | 2098.4 | 1729.3 | 1648.8 | 1961.4 | **1645.3** |
| multiplier | 2651.4 | **2641.2** | 2685.7 | 2648.2 | 2653.2 | 2659.0 | 2662.6 | 2644.3 | 2720.5 | 2650.6 |
| log2 | 4505.1 | **4464.2** | 4498.7 | 4514.6 | 4526.8 | 4514.0 | 4560.7 | 4535.5 | 4521.1 | 4560.0 |
| mem_ctrl | 1942.7 | 1942.7 | 2060.8 | 1881.6 | 1952.6 | 1907.5 | 1713.3 | 1715.2 | 1913.2 | **1438.6** |

Versus PigMap no search (negative = faster). "best knob" picks the best knob per bench after routing (an oracle, like "PigMap best search").

| knob | geomean | faster / tie (±0.5%) / slower | benches | cell area vs no search (seed 0) |
|---|---|---|---|---|
| g100_dpr | +1.4% | 2 / 1 / 5 | 8 | +2% |
| g400_dpr | -0.1% | 4 / 2 / 2 | 8 | -5% |
| dpr_size | -3.8% | 5 / 2 / 1 | 8 | -2% |
| abc_map | -0.3% | 3 / 3 / 2 | 8 | -11% |
| abc_dch_map | -5.7% | 4 / 1 / 3 | 8 | -10% |
| abc_dch_nf | -7.8% | 5 / 1 / 2 | 8 | -16% |
| abc_dch_mapD | -3.7% | 5 / 1 / 2 | 8 | -23% |
| abc_dch_map_size | -10.1% | 5 / 1 / 2 | 8 | -12% |
| best knob | -11.5% | 6 / 2 / 0 | 8 | – |
| best ABC knob | -11.4% | 6 / 2 / 0 | 8 | – |
