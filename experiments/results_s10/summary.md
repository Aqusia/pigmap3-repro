# Searched structures after routing

Route delay (ps) / std-cell area, mean over P&R seeds 0, 2, 3 (and over 3 search seeds).

| bench | clock | ABC orig | ABC pick of 10 | ABC if -g | ABC fixed 8 steps | ABC random | ABC greedy | ABC mcts | PigMap no search | PigMap random | PigMap MCTS | ABC best STA of 9 | PigMap best STA of 7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| bar | 206 | 246 / 271 | 228 / 208 | 230 / 207 | 231 / 231 | 227 / 210 | 227 / 223 | 230 / 210 | 250 / 317 | 257 / 269 | 257 / 319 | 221 / 254 | 250 / 317 |
| sin | 1172 | 1806 / 574 | 1779 / 783 | 1632 / 821 | 1625 / 803 | 1633 / 852 | 1588 / 868 | 1607 / 938 | 1582 / 937 | 1643 / 636 | 1638 / 647 | 1574 / 788 | 1626 / 649 |
| arbiter | 184 | 633 / 657 | 297 / 430 | 276 / 473 | 241 / 445 | 279 / 492 | 265 / 479 | 256 / 516 | 253 / 753 | 239 / 460 | 237 / 464 | 248 / 531 | 253 / 753 |
| voter | 550 | 749 / 1810 | 716 / 1578 | 739 / 1471 | 762 / 1345 | 724 / 1297 | 723 / 1486 | 721 / 1435 | 723 / 1166 | 728 / 1309 | 723 / 1164 | 715 / 1232 | 719 / 1163 |
| square | 491 | 1644 / 1316 | 1241 / 1284 | 1039 / 1556 | 684 / 2185 | 819 / 1909 | 697 / 2216 | 697 / 2355 | 696 / 2137 | 693 / 2155 | 698 / 2111 | 687 / 2265 | 699 / 2139 |
| multiplier | 1201 | 2323 / 2249 | 2005 / 2691 | 1814 / 2787 | 1573 / 2449 | 1733 / 2649 | 1598 / 2127 | 1682 / 2220 | 1604 / 2422 | 1645 / 2324 | 1630 / 2282 | 1542 / 2170 | 1604 / 2422 |
| log2 | 2804 | 3593 / 2810 | 3351 / 2550 | 3249 / 3356 | 3156 / 3006 | 3349 / 2646 | 3343 / 2586 | 3367 / 2630 | 3343 / 2888 | 3459 / 2409 | 3464 / 2522 | 3360 / 2585 | 3343 / 2888 |
| mem_ctrl | 661 | 912 / 2221 | 720 / 1814 | 760 / 2443 | 734 / 2423 | 717 / 1799 | 735 / 1856 | 732 / 1948 | 714 / 2147 | 742 / 2289 | 742 / 2289 | 740 / 1769 | 714 / 2147 |

| comparison | delay | better/tie/worse | benches | without mem_ctrl | area |
|---|---|---|---|---|---|
| ABC pick of 10 vs ABC orig | -18.4% | 8 / 0 / 0 | 8 | -18.0% | -8% |
| ABC if -g vs ABC orig | -22.1% | 8 / 0 / 0 | 8 | -22.9% | +3% |
| ABC fixed 8 steps vs ABC orig | -28.9% | 7 / 0 / 1 | 8 | -30.2% | +3% |
| ABC greedy vs ABC orig | -28.1% | 8 / 0 / 0 | 8 | -29.2% | -1% |
| ABC random vs ABC fixed 8 steps | +5.0% | 3 / 0 / 5 | 8 | +6.1% | -5% |
| ABC greedy vs ABC fixed 8 steps | +1.2% | 3 / 1 / 4 | 8 | +1.3% | -4% |
| ABC random vs ABC pick of 10 | -8.5% | 5 / 2 / 1 | 8 | -9.6% | +6% |
| ABC greedy vs ABC pick of 10 | -11.9% | 5 / 1 / 2 | 8 | -13.7% | +7% |
| ABC mcts vs ABC pick of 10 | -11.4% | 4 / 1 / 3 | 8 | -13.1% | +10% |
| ABC best STA of 9 vs ABC pick of 10 | -13.5% | 5 / 2 / 1 | 8 | -15.6% | +7% |
| ABC best STA of 9 vs ABC orig | -29.4% | 8 / 0 / 0 | 8 | -30.8% | -2% |
| ABC greedy vs ABC random | -3.7% | 4 / 3 / 1 | 8 | -4.5% | +2% |
| ABC mcts vs ABC random | -3.1% | 4 / 1 / 3 | 8 | -3.8% | +4% |
| ABC mcts vs ABC greedy | +0.6% | 1 / 3 / 4 | 8 | +0.7% | +3% |
| PigMap random vs PigMap no search | +1.3% | 1 / 1 / 6 | 8 | +1.0% | -13% |
| PigMap MCTS vs PigMap no search | +1.1% | 1 / 2 / 5 | 8 | +0.7% | -12% |
| PigMap MCTS vs PigMap random | -0.2% | 3 / 4 / 1 | 8 | -0.2% | +1% |
| PigMap no search vs ABC best STA of 9 | +2.1% | 1 / 2 / 5 | 8 | +3.0% | +14% |
| PigMap MCTS vs ABC best STA of 9 | +3.3% | 1 / 1 / 6 | 8 | +3.7% | +1% |
| PigMap best STA of 7 vs ABC best STA of 9 | +2.5% | 1 / 1 / 6 | 8 | +3.4% | +9% |
