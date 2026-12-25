# Structure choice, fair: ABC dch+map vs PigMap (no search), both + ABC sizing, on the same structures

Route delay (ps) = period − WNS, mean over 3 placement seeds. Each cell: ABC / PigMap on that structure. "pick" = the structure with the lowest sized STA (no routing), for each mapper.

| bench | orig | dm | dmf | dma | dnf | r2dm | dc2dm | dm2 | amap | syn4dm | ABC pick | PigMap pick | ABC best | PigMap best |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bar | 434 / 413 | 411 / 440 | 393 / 413 | 386 / 390 | 378 / 375 | 391 / 376 | 371 / 387 | 408 / 411 | 387 / 431 | 386 / 406 | 371 (dc2dm) | 375 (dnf) | 371 | 375 |
| sin | 1987 / 2029 | 1991 / 2016 | 1976 / 1994 | 1971 / 1980 | 1988 / 2017 | 1984 / 2003 | 1987 / 1996 | 2010 / 2017 | 1975 / 1984 | 1987 / 2016 | 1984 (r2dm) | 1984 (amap) | 1971 | 1980 |
| arbiter | 630 / 635 | 643 / 653 | 621 / 641 | 628 / 657 | 640 / 663 | 643 / 653 | 606 / 636 | 635 / 656 | 616 / 656 | 376 / 344 | 376 (syn4dm) | 344 (syn4dm) | 376 | 344 |
| voter | 750 / 848 | 737 / 779 | 732 / 770 | 736 / 763 | 728 / 776 | 738 / 776 | 732 / 759 | 721 / 786 | 743 / 751 | 731 / 780 | 732 (dmf) | 751 (amap) | 721 | 751 |
| square | 1645 / 1898 | 1374 / 1928 | 1384 / 1896 | 1763 / 1884 | 1604 / 1928 | 1435 / 1731 | 1389 / 1909 | 1368 / 1415 | 1754 / 1957 | 1871 / 2071 | 1368 (dm2) | 1415 (dm2) | 1368 | 1415 |
| multiplier | 2651 / 2653 | 2669 / 2686 | 2684 / 2710 | 2679 / 2646 | 2656 / 2675 | 2670 / 2706 | 2669 / 2704 | 2645 / 2695 | 2660 / 2654 | 2708 / 2684 | 2645 (dm2) | 2654 (amap) | 2645 | 2646 |
| log2 | 4560 / 4527 | 4590 / 4650 | 4584 / 4630 | 4582 / 4457 | 4484 / – | 4597 / 4640 | 4644 / – | 4614 / – | 4385 / 4551 | 4741 / 4800 | 4385 (amap) | 4551 (amap) | 4385 | 4457 |
| mem_ctrl | 1439 / 1953 | 1499 / 1714 | 1486 / 1513 | 1453 / 1614 | 1551 / 1589 | 1420 / 1609 | 1384 / 1488 | 1387 / 1518 | 1654 / 1954 | 1260 / 1381 | 1260 (syn4dm) | 1381 (syn4dm) | 1260 | 1381 |

| comparison | geomean | better / tie (±0.5%) / worse | benches | without mem_ctrl |
|---|---|---|---|---|
| ABC, pick structure by sized STA vs ABC on orig (= stage 0 ABC dch+map+size) | -12.4% | 6 / 2 / 0 | 8 | -12.4% |
| ABC, best structure (oracle) vs ABC on orig | -12.6% | 7 / 1 / 0 | 8 | -12.6% |
| PigMap, pick by sized STA vs ABC, pick by sized STA (both choose structures) | +1.4% | 1 / 2 / 5 | 8 | +0.3% |
| PigMap best vs ABC best (oracles) | +1.4% | 1 / 2 / 5 | 8 | +0.3% |
| PigMap vs ABC on the same structure (all bench × structure pairs) | +5.5% | 8 / 6 / 63 | 77 | +4.6% |
| PigMap vs ABC on orig | +7.0% | 2 / 1 / 5 | 8 | +3.5% |
| PigMap vs ABC on dm | +8.4% | 0 / 0 / 8 | 8 | +7.6% |
| PigMap vs ABC on dmf | +6.4% | 0 / 0 / 8 | 8 | +7.1% |
| PigMap vs ABC on dma | +2.9% | 2 / 1 / 5 | 8 | +1.8% |
| PigMap vs ABC on dnf | +4.7% | 1 / 0 / 6 | 7 | +5.1% |
| PigMap vs ABC on r2dm | +4.8% | 1 / 0 / 7 | 8 | +3.6% |
| PigMap vs ABC on dc2dm | +8.0% | 0 / 1 / 6 | 7 | +8.0% |
| PigMap vs ABC on dm2 | +4.0% | 0 / 1 / 6 | 7 | +3.1% |
| PigMap vs ABC on amap | +6.4% | 0 / 2 / 6 | 8 | +4.9% |
| PigMap vs ABC on syn4dm | +3.0% | 2 / 0 / 6 | 8 | +2.1% |
