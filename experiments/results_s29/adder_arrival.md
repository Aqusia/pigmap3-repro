# Final adder mapped with and without the arrival times of its inputs, routed

Mean over P&R seeds 0, 2, 3, same tree and same adder structure in a row, area mode. Delay in ps (standard deviation), cell area below.

| circuit | adder structure | ORFS maps it (report 9) | emap, no arrival times | emap, arrival times | arrival vs none |
|---|---|---:|---:|---:|---:|
| voter | Sklansky | 707 (5), 406 | 684 (7), 409 | 672 (6), 407 | -1.7% |
| voter | by arrival, one level more | 679 (7), 409 | 670 (8), 409 | 682 (2), 407 | +1.8% |
| voter | by arrival, any depth | 682 (12), 409 | 677 (10), 408 | 668 (4), 407 | -1.4% |
| square | Sklansky | 622 (10), 1084 | 643 (5), 1031 | 631 (11), 1035 | -1.9% |
| square | by arrival, one level more | 610 (5), 1066 | 627 (2), 1035 | 617 (8), 1064 | -1.5% |
| square | by arrival, any depth | 692 (6), 1022 | 652 (2), 1040 | 663 (24), 1035 | +1.7% |
| multiplier | Sklansky | 710 (9), 1932 | 721 (2), 1922 | 748 (7), 1910 | +3.7% |
| multiplier | by arrival, one level more | 705 (7), 1929 | 732 (16), 1915 | 721 (10), 1928 | -1.5% |
| multiplier | by arrival, any depth | 796 (14), 1871 | 764 (9), 1917 | 785 (11), 1854 | +2.8% |

Arrival times against none, over all 27 pairs (same circuit, structure and seed): +0.3% on average (standard error 0.5%), faster in 15.
