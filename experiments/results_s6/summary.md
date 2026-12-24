# Room in choosing the structure: PigMap no search + ABC sizing on different ABC-made AIGs

Route delay (ps) = period − WNS, mean over 3 placement seeds (0, 2, 3). Every structure is mapped by PigMap without search (dp or dp_repair, lower mapper delay), then sized with ABC `buffer -p; upsize; dnsize`. Bold = best in the row.

Recipes (after `strash`, then `strash` again): **dmf** `dch -f; map`; **dma** `dch; map -a`; **dnf** `&get -n; &dch; &nf; &put`; **r2dm** `balance; rewrite; refactor; balance; rewrite; rewrite -z; balance; refactor -z; rewrite -z; balance; dch; map`; **dc2dm** `dc2; dch; map`; **dm2** `dch; map; strash; dch; map`; **amap** `dch; amap`; **syn4dm** `&get -n; &syn4; &put; dch; map`. **orig** = original AIG, **dm** = `dch; map` (stage 1).

| bench | orig | dm | dmf | dma | dnf | r2dm | dc2dm | dm2 | amap | syn4dm | pick: seed 0 | pick: mapper STA | pick: sized STA | ABC dch+map + size |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bar | 412.5 | 439.9 | 413.5 | 390.2 | **375.3** | 375.8 | 386.7 | 410.7 | 431.4 | 406.3 | 379.6 | 386.7 | **375.3** | 434.2 |
| sin | 2028.7 | 2016.3 | 1994.1 | **1979.6** | 2017.1 | 2003.2 | 1996.4 | 2016.6 | 1984.2 | 2016.2 | 1980.9 | 1984.2 | 1984.2 | 1986.6 |
| arbiter | 635.2 | 653.2 | 641.2 | 656.8 | 662.9 | 653.2 | 636.0 | 656.3 | 656.5 | **343.8** | 347.7 | **343.8** | **343.8** | 629.7 |
| voter | 847.8 | 779.2 | 769.8 | 762.5 | 775.6 | 776.4 | 758.5 | 786.3 | 751.2 | 780.0 | 755.9 | 751.2 | 751.2 | **749.9** |
| square | 1897.7 | 1928.2 | 1896.2 | 1883.8 | 1928.4 | 1730.9 | 1909.3 | 1415.2 | 1956.9 | 2070.9 | **1403.3** | 1415.2 | 1415.2 | 1645.3 |
| multiplier | 2653.2 | 2686.1 | 2709.7 | **2646.5** | 2674.6 | 2705.9 | 2704.5 | 2694.8 | 2654.0 | 2683.7 | 2659.0 | **2646.5** | 2654.0 | 2650.6 |
| log2 | 4526.8 | 4649.9 | 4629.9 | **4456.6** | – | 4640.3 | – | – | 4550.6 | 4800.2 | 4463.5 | 4550.6 | 4550.6 | 4560.0 |
| mem_ctrl | 1952.6 | 1714.3 | 1513.0 | 1613.9 | 1588.6 | 1608.8 | 1488.4 | 1518.5 | 1954.3 | 1380.6 | **1377.8** | 1608.8 | 1380.6 | 1438.6 |

| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |
|---|---|---|---|---|
| orig vs dm | +0.9% | 5 / 0 / 3 | 8 | -0.8% |
| dmf vs dm | -3.0% | 6 / 1 / 1 | 8 | -1.6% |
| dma vs dm | -3.6% | 7 / 0 / 1 | 8 | -3.3% |
| dnf vs dm | -3.2% | 2 / 4 / 1 | 7 | -2.5% |
| r2dm vs dm | -4.1% | 4 / 3 / 1 | 8 | -3.8% |
| dc2dm vs dm | -4.7% | 6 / 0 / 1 | 7 | -3.2% |
| dm2 vs dm | -6.7% | 3 / 3 / 1 | 7 | -5.8% |
| amap vs dm | +0.6% | 5 / 1 / 2 | 8 | -1.2% |
| syn4dm vs dm | -9.9% | 3 / 3 / 2 | 8 | -8.5% |
| best structure per bench (3-seed oracle, slightly flattering) vs dm | -16.5% | 8 / 0 / 0 | 8 | -16.0% |
| pick by seed 0, scored on seeds 2,3 vs dm | -16.2% | 8 / 0 / 0 | 8 | -15.7% |
| pick by PigMap mapper STA (no routing) vs dm | -14.3% | 8 / 0 / 0 | 8 | -15.4% |
| pick by sized STA (no routing) vs dm | -16.2% | 8 / 0 / 0 | 8 | -15.7% |
| pick by seed 0 vs ABC dch+map + size | -11.1% | 5 / 2 / 1 | 8 | -12.1% |
| best structure (oracle) vs ABC dch+map + size | -11.4% | 5 / 3 / 0 | 8 | -12.4% |
| dm (stage 1) vs ABC dch+map + size | +6.0% | 0 / 0 / 8 | 8 | +4.3% |

Spearman ρ between a pre-route score and route delay across the structures of one bench (mean over benches): PigMap mapper STA 0.49, sized STA 0.56.
