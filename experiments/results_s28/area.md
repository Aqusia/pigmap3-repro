# Same tool flow (ORFS) on both sides: textbook architecture against RTL

Mean over P&R seeds 0, 2, 3. FA = full-adder cells in the final netlist (seed 0). Fastest first.

## square

| netlist | delay (ps) | area | FA | delay vs rtl_area | area vs rtl_area |
|---|---:|---:|---:|---:|---:|
| f_sklansky_area | 608 | 1079 | 1831 | -23.5% | -41.4% |
| f_brentkung_area | 644 | 991 | 1832 | -19.0% | -46.2% |
| f_brentkung_spd | 661 | 1004 | 1832 | -16.9% | -45.5% |
| f_sklansky_spd | 666 | 988 | 1831 | -16.1% | -46.4% |
| e_sklansky_area | 700 | 2041 | 11 | -11.9% | +10.8% |
| e_brentkung_area | 722 | 1951 | 15 | -9.1% | +5.9% |
| e_brentkung_spd | 735 | 1796 | 15 | -7.5% | -2.5% |
| e_sklansky_spd | 739 | 1782 | 11 | -7.0% | -3.2% |
| rtl_area | 794 | 1842 | 3565 | +0.0% | +0.0% |
| swap | 817 | 1807 | 3566 | +2.9% | -1.9% |
| rtl | 876 | 1733 | 3565 | +10.3% | -5.9% |
| booth | 914 | 1915 | 1979 | +15.0% | +4.0% |

## voter

| netlist | delay (ps) | area | FA | delay vs rtl_area | area vs rtl_area |
|---|---:|---:|---:|---:|---:|
| f_sklansky_area | 727 | 412 | 983 | -19.3% | -2.5% |
| f_brentkung_spd | 733 | 412 | 983 | -18.6% | -2.7% |
| f_brentkung_area | 733 | 413 | 983 | -18.6% | -2.4% |
| f_sklansky_spd | 738 | 412 | 983 | -18.0% | -2.7% |
| e_sklansky_spd | 858 | 862 | 16 | -4.8% | +103.8% |
| e_brentkung_spd | 860 | 859 | 16 | -4.5% | +103.0% |
| e_sklansky_area | 866 | 922 | 16 | -3.9% | +117.8% |
| e_brentkung_area | 870 | 922 | 16 | -3.4% | +117.9% |
| rtl_area | 901 | 423 | 981 | +0.0% | +0.0% |
| rtl | 927 | 425 | 981 | +3.0% | +0.4% |
| swap | 950 | 426 | 985 | +5.5% | +0.7% |

## multiplier

| netlist | delay (ps) | area | FA | delay vs rtl_area | area vs rtl_area |
|---|---:|---:|---:|---:|---:|
| f_sklansky_area | 707 | 1904 | 3844 | -10.5% | -9.3% |
| f_brentkung_area | 739 | 1877 | 3845 | -6.5% | -10.6% |
| f_sklansky_spd | 779 | 1855 | 3844 | -1.5% | -11.6% |
| f_brentkung_spd | 780 | 1857 | 3845 | -1.3% | -11.5% |
| rtl_area | 790 | 2099 | 3837 | +0.0% | +0.0% |
| swap | 823 | 2096 | 3838 | +4.1% | -0.1% |
| e_sklansky_area | 843 | 3933 | 12 | +6.7% | +87.4% |
| e_brentkung_area | 863 | 3866 | 13 | +9.1% | +84.2% |
| booth | 867 | 2498 | 1979 | +9.7% | +19.0% |
| e_brentkung_spd | 886 | 3535 | 13 | +12.1% | +68.4% |
| rtl | 889 | 1963 | 3837 | +12.4% | -6.5% |
| e_sklansky_spd | 902 | 3508 | 12 | +14.1% | +67.1% |
