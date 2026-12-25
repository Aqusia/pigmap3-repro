# Sizing parameters: 46 sets on the same mapped netlist (sized STA, no wires)

Best set for each netlist against the default script: delay -10.0%, area +3.2% (20 netlists).

Single sets over all netlists, five best and the default:

| set | delay | area | better/tie/worse | commands |
|---|---|---|---|---|
| 50 | -7.6% | +3.2% | 14/6/0 | `topo; buffer -p -G 200; topo; upsize -W 5 -R 2 -J 200 -B 5; dnsize -I 5; upsize -W 5 -R 2 -J 200; dnsize -I 5; upsize -W 1 -R 10 -J 200; dnsize -I 5` |
| 1 | -6.9% | +11.9% | 15/4/1 | `topo; buffer -N 4 -G 600; topo; upsize -W 10 -R 20 -J 50 -B 5; dnsize -I 20; upsize -W 10 -R 50 -J 50; dnsize -I 20; upsize -W 1 -R 50 -J 50; dnsize -I 5` |
| 16 | -6.6% | +3.2% | 15/4/1 | `topo; buffer -p -N 8; topo; upsize -W 1 -R 20 -J 200 -B 5; dnsize -I 5; upsize -W 5 -R 10 -J 200; dnsize -I 20; upsize -W 1 -R 5 -J 200 -B 5; dnsize -I 5` |
| 18 | -6.3% | +0.2% | 12/4/4 | `topo; buffer -N 16 -G 200; topo; upsize -W 10 -R 5 -J 200 -B 20; dnsize -I 5; upsize -W 5 -R 2 -J 200; dnsize -I 5; upsize -W 1 -R 5 -J 50 -B 20; dnsize -I 5` |
| 15 | -5.9% | +15.3% | 12/6/2 | `topo; buffer -N 4 -G 200; topo; upsize -W 1 -R 5 -J 200 -B 20; dnsize -I 20` |
| 0 | +0.0% | +0.0% | 0/20/0 | `topo; buffer -p; topo; upsize; dnsize` |

8 steps against `dch; map`: -44.0% with the default script, -43.3% when both get their best set (10 circuits).

| netlist | default (area) | best (area) | change |
|---|---|---|---|
| adder-f8-dch | 245 (83) | 208 (85) | -15.2% |
| adder-orig-dch | 1678 (77) | 1667 (77) | -0.7% |
| bar-f8-dch | 134 (193) | 131 (201) | -1.7% |
| bar-orig-dch | 148 (167) | 131 (163) | -11.6% |
| cavlc-f8-dch | 80 (31) | 67 (34) | -16.2% |
| cavlc-orig-dch | 83 (31) | 70 (33) | -16.0% |
| ctrl-f8-dch | 32 (7) | 32 (6) | -1.0% |
| ctrl-orig-dch | 43 (6) | 42 (6) | -3.4% |
| dec-f8-dch | 57 (25) | 47 (22) | -16.3% |
| dec-orig-dch | 57 (25) | 47 (22) | -16.3% |
| i2c-f8-dch | 89 (52) | 77 (55) | -13.6% |
| i2c-orig-dch | 83 (53) | 80 (58) | -3.4% |
| int2float-f8-dch | 58 (10) | 48 (12) | -18.2% |
| int2float-orig-dch | 61 (11) | 52 (12) | -15.2% |
| max-f8-dch | 390 (234) | 364 (239) | -6.6% |
| max-orig-dch | 851 (160) | 828 (160) | -2.6% |
| priority-f8-dch | 244 (33) | 237 (35) | -3.1% |
| priority-orig-dch | 1460 (51) | 1435 (51) | -1.7% |
| router-f8-dch | 98 (12) | 98 (11) | +0.0% |
| router-orig-dch | 241 (16) | 168 (17) | -30.4% |
