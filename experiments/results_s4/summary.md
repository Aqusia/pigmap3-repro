# Stage 3a: room in choosing cell sizes (PigMap no search on ABC structure, sized different ways)

Route delay (ps) = period − WNS, mean over 3 placement seeds. Bold = best in the row. "pick by seed 0" = the variant that is best on seed 0, scored by its seeds 2, 3 (no selection luck).

| bench | none | abc | abc_g200 | abc_g500 | abc_wide | abc_nodn | abc_n6 | or_rsz | pick by seed 0 | ABC dch+map + size |
|---|---|---|---|---|---|---|---|---|---|---|
| bar | 470.6 | 439.9 | 436.2 | **421.3** | 422.0 | 422.5 | 432.2 | 445.5 | 442.9 | 434.2 |
| sin | 2046.0 | 2016.3 | 2011.2 | 2014.0 | **2001.7** | 2013.3 | 2006.2 | 2031.5 | 2002.5 | 1986.6 |
| arbiter | 671.1 | 653.2 | 655.4 | 672.1 | **632.7** | 673.2 | 655.4 | 667.6 | 630.7 | 629.7 |
| voter | 826.9 | 779.2 | **760.6** | 765.0 | 779.6 | 769.8 | 790.7 | 850.2 | 768.2 | 749.9 |
| square | 1940.4 | 1928.2 | 1919.9 | 1980.3 | **1916.6** | 1926.8 | 1935.7 | 1950.8 | 1942.1 | 1645.3 |
| multiplier | 2696.9 | 2686.1 | **2678.7** | 2706.6 | 2693.6 | 2693.3 | 2683.0 | 2688.9 | 2682.3 | 2650.6 |
| log2 | **4595.8** | 4649.9 | 4629.4 | 4676.3 | 4606.3 | – | – | 4603.3 | 4614.8 | 4560.0 |
| mem_ctrl | 1689.3 | 1714.3 | **1581.0** | 1647.2 | 1690.5 | 1702.5 | 1657.7 | 1826.4 | 1583.7 | 1438.6 |

| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |
|---|---|---|---|---|
| abc_g200 vs abc (default sizing) | -1.5% | 3 / 5 / 0 | 8 | -0.6% |
| abc_g500 vs abc (default sizing) | -0.4% | 3 / 1 / 4 | 8 | +0.1% |
| abc_wide vs abc (default sizing) | -1.3% | 6 / 2 / 0 | 8 | -1.3% |
| abc_nodn vs abc (default sizing) | -0.4% | 3 / 3 / 1 | 7 | -0.4% |
| abc_n6 vs abc (default sizing) | -0.5% | 3 / 3 / 1 | 7 | -0.0% |
| or_rsz vs abc (default sizing) | +2.5% | 1 / 1 / 6 | 8 | +1.9% |
| best sizing per bench (3-seed oracle, slightly flattering) vs abc | -2.5% | 7 / 1 / 0 | 8 | -1.8% |
| pick by seed 0, scored on seeds 2,3 vs abc | -1.6% | 5 / 1 / 2 | 8 | -0.7% |
| pick by seed 0 vs ABC dch+map + size | +4.3% | 0 / 1 / 7 | 8 | +3.5% |
