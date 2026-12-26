# Trees of full-adder cells, routed

Mean over P&R seeds 0, 2, 3; all of ORFS on every row, clock as in s28. spd / area: ABC_AREA=0 / 1. Cells of seed 0. Fastest first.

## voter

| variant | what | delay (ps) | sd | area | FA | inverters | buffers | delay vs s28 best | area |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| p_cap1_area | m tree, adder by arrival, one level more than Sklansky | 679 | 7 | 409 | 983 | 1995 | 1185 | -6.6% | -0.9% |
| p_fit_area | m tree, adder by arrival, any depth | 682 | 12 | 409 | 983 | 1995 | 1194 | -6.1% | -0.8% |
| m_bk_area | m_sk with Brent-Kung | 702 | 6 | 407 | 983 | 1995 | 1155 | -3.4% | -1.3% |
| m_sk_area | order of arrival (delay tables), polarity for time | 707 | 5 | 406 | 983 | 1994 | 1149 | -2.6% | -1.6% |
| m_sk_spd | order of arrival (delay tables), polarity for time | 712 | 3 | 408 | 983 | 1992 | 1151 | -2.0% | -1.0% |
| m_bk_spd | m_sk with Brent-Kung | 714 | 6 | 408 | 983 | 1990 | 1184 | -1.7% | -1.2% |
| f_sklansky_area | s28: Dadda tree, an inverter after every output | 727 | 3 | 412 | 983 | 2040 | 1167 | +0.0% | +0.0% |
| f_brentkung_spd | s28, Brent-Kung adder | 733 | 5 | 412 | 983 | 2036 | 1171 | +0.9% | -0.2% |
| f_brentkung_area | s28, Brent-Kung adder | 733 | 6 | 413 | 983 | 2042 | 1173 | +0.9% | +0.1% |
| f_sklansky_spd | s28: Dadda tree, an inverter after every output | 738 | 7 | 412 | 983 | 2036 | 1197 | +1.6% | -0.2% |
| t_sk_area | order of arrival (fixed delays), inverters removed | 746 | 6 | 362 | 983 | 52 | 1592 | +2.6% | -12.3% |
| p_fit_spd | m tree, adder by arrival, any depth | 746 | 6 | 408 | 983 | 1990 | 1177 | +2.7% | -1.1% |
| p_cap1_spd | m tree, adder by arrival, one level more than Sklansky | 749 | 3 | 405 | 983 | 1990 | 1138 | +3.0% | -1.7% |
| t_bk_area | t_sk with Brent-Kung | 749 | 8 | 362 | 983 | 53 | 1645 | +3.1% | -12.1% |
| t_bk_spd | t_sk with Brent-Kung | 760 | 10 | 362 | 983 | 49 | 1581 | +4.6% | -12.2% |
| t_sk_spd | order of arrival (fixed delays), inverters removed | 766 | 9 | 359 | 983 | 49 | 1637 | +5.4% | -13.1% |
| d_sk_area | same tree, inverters removed | 788 | 10 | 360 | 983 | 144 | 1456 | +8.5% | -12.6% |
| d_sk_spd | same tree, inverters removed | 812 | 4 | 359 | 983 | 138 | 1495 | +11.7% | -12.9% |
| rtl_area | ORFS from RTL, best setting | 901 | 14 | 423 | 981 | 2189 | 1062 | +23.9% | +2.6% |
| x_area | EPFL netlist, full adders found automatically | 948 | 18 | 932 | 565 | 2109 | 2949 | +30.4% | +125.9% |
| x0_area | EPFL netlist, no full adders given | 988 | 2 | 1540 | 0 | 4059 | 4958 | +36.0% | +273.4% |

## square

| variant | what | delay (ps) | sd | area | FA | inverters | buffers | delay vs s28 best | area |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| f_sklansky_area | s28: Dadda tree, an inverter after every output | 608 | 4 | 1079 | 1831 | 4202 | 1488 | +0.0% | +0.0% |
| p_cap1_area | m tree, adder by arrival, one level more than Sklansky | 610 | 5 | 1066 | 1831 | 4003 | 1338 | +0.4% | -1.3% |
| m_sk_area | order of arrival (delay tables), polarity for time | 622 | 10 | 1084 | 1833 | 4090 | 1553 | +2.3% | +0.4% |
| n_sk_area | m_sk, inverters removed where there is slack | 629 | 2 | 1082 | 1833 | 2449 | 2170 | +3.4% | +0.2% |
| m_bk_area | m_sk with Brent-Kung | 642 | 6 | 988 | 1835 | 3987 | 1219 | +5.7% | -8.4% |
| f_brentkung_area | s28, Brent-Kung adder | 644 | 12 | 991 | 1832 | 4122 | 1112 | +5.9% | -8.2% |
| t_sk_area | order of arrival (fixed delays), inverters removed | 645 | 6 | 1039 | 1832 | 1034 | 2288 | +6.2% | -3.8% |
| d_sk_area | same tree, inverters removed | 657 | 7 | 1028 | 1832 | 1129 | 2385 | +8.1% | -4.8% |
| f_brentkung_spd | s28, Brent-Kung adder | 661 | 9 | 1004 | 1832 | 4071 | 1261 | +8.7% | -7.0% |
| p_cap1_spd | m tree, adder by arrival, one level more than Sklansky | 662 | 4 | 1002 | 1831 | 3933 | 1330 | +8.9% | -7.2% |
| f_sklansky_spd | s28: Dadda tree, an inverter after every output | 666 | 9 | 988 | 1831 | 4072 | 1076 | +9.6% | -8.4% |
| p_fit_spd | m tree, adder by arrival, any depth | 669 | 5 | 996 | 1833 | 3940 | 1216 | +10.0% | -7.8% |
| t_bk_area | t_sk with Brent-Kung | 672 | 4 | 946 | 1838 | 953 | 2053 | +10.5% | -12.4% |
| m_bk_spd | m_sk with Brent-Kung | 676 | 13 | 1019 | 1835 | 3926 | 1427 | +11.2% | -5.6% |
| n_sk_spd | m_sk, inverters removed where there is slack | 680 | 7 | 986 | 1833 | 2317 | 1829 | +11.9% | -8.7% |
| m_sk_spd | order of arrival (delay tables), polarity for time | 686 | 2 | 984 | 1833 | 3933 | 1204 | +12.9% | -8.8% |
| p_fit_area | m tree, adder by arrival, any depth | 692 | 6 | 1022 | 1833 | 3960 | 1365 | +13.9% | -5.3% |
| t_bk_spd | t_sk with Brent-Kung | 693 | 6 | 956 | 1838 | 894 | 2104 | +14.0% | -11.5% |
| t_sk_spd | order of arrival (fixed delays), inverters removed | 700 | 5 | 951 | 1832 | 903 | 2171 | +15.1% | -11.9% |
| d_sk_spd | same tree, inverters removed | 722 | 9 | 932 | 1832 | 992 | 2018 | +18.8% | -13.7% |
| rtl_area | ORFS from RTL, best setting | 794 | 7 | 1842 | 3565 | 8335 | 1933 | +30.7% | +70.7% |
| x0_area | EPFL netlist, no full adders given | 1962 | 9 | 1455 | 314 | 3134 | 3176 | +222.8% | +34.8% |
| x_area | EPFL netlist, full adders found automatically | 3963 | 15 | 1117 | 1263 | 1266 | 2342 | +551.9% | +3.5% |

## multiplier

| variant | what | delay (ps) | sd | area | FA | inverters | buffers | delay vs s28 best | area |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| p_cap1_area | m tree, adder by arrival, one level more than Sklansky | 705 | 7 | 1929 | 3844 | 8062 | 2185 | -0.3% | +1.3% |
| f_sklansky_area | s28: Dadda tree, an inverter after every output | 707 | 10 | 1904 | 3844 | 8207 | 1947 | +0.0% | +0.0% |
| m_sk_area | order of arrival (delay tables), polarity for time | 710 | 9 | 1932 | 3845 | 8064 | 2225 | +0.4% | +1.5% |
| p_cap2_area | m tree, adder by arrival, two levels more | 714 | 10 | 1933 | 3845 | 8050 | 2158 | +0.9% | +1.5% |
| f_brentkung_area | s28, Brent-Kung adder | 739 | 11 | 1877 | 3845 | 8189 | 1895 | +4.6% | -1.4% |
| n_sk_area | m_sk, inverters removed where there is slack | 739 | 5 | 1859 | 3846 | 4492 | 2928 | +4.6% | -2.3% |
| t_sk_area | order of arrival (fixed delays), inverters removed | 756 | 8 | 1810 | 3847 | 1097 | 4313 | +6.9% | -5.0% |
| m_bk_area | m_sk with Brent-Kung | 757 | 5 | 1874 | 3849 | 8047 | 2004 | +7.0% | -1.6% |
| m_bk_spd | m_sk with Brent-Kung | 769 | 12 | 1866 | 3849 | 7951 | 1903 | +8.7% | -2.0% |
| p_cap1_spd | m tree, adder by arrival, one level more than Sklansky | 773 | 10 | 1863 | 3844 | 7960 | 1925 | +9.4% | -2.1% |
| m_sk_spd | order of arrival (delay tables), polarity for time | 774 | 12 | 1887 | 3845 | 7953 | 2058 | +9.4% | -0.9% |
| f_sklansky_spd | s28: Dadda tree, an inverter after every output | 779 | 13 | 1855 | 3844 | 8101 | 1818 | +10.1% | -2.5% |
| p_fit_spd | m tree, adder by arrival, any depth | 779 | 7 | 1862 | 3844 | 7953 | 1826 | +10.2% | -2.2% |
| f_brentkung_spd | s28, Brent-Kung adder | 780 | 9 | 1857 | 3845 | 8085 | 2035 | +10.3% | -2.4% |
| p_cap2_spd | m tree, adder by arrival, two levels more | 783 | 20 | 1870 | 3845 | 7949 | 1846 | +10.8% | -1.8% |
| t_bk_area | t_sk with Brent-Kung | 785 | 4 | 1723 | 3862 | 1045 | 3860 | +11.0% | -9.5% |
| rtl_area | ORFS from RTL, best setting | 790 | 10 | 2099 | 3837 | 8807 | 1977 | +11.8% | +10.2% |
| d_sk_area | same tree, inverters removed | 794 | 24 | 1783 | 3845 | 1275 | 4086 | +12.3% | -6.4% |
| n_sk_spd | m_sk, inverters removed where there is slack | 796 | 3 | 1808 | 3846 | 4389 | 3109 | +12.5% | -5.1% |
| p_fit_area | m tree, adder by arrival, any depth | 796 | 14 | 1871 | 3844 | 7995 | 1955 | +12.5% | -1.7% |
| t_sk_spd | order of arrival (fixed delays), inverters removed | 801 | 5 | 1764 | 3847 | 1002 | 3848 | +13.2% | -7.4% |
| t_bk_spd | t_sk with Brent-Kung | 801 | 6 | 1732 | 3862 | 999 | 3906 | +13.3% | -9.0% |
| d_sk_spd | same tree, inverters removed | 813 | 6 | 1732 | 3845 | 1159 | 3603 | +14.9% | -9.0% |
| x0_area | EPFL netlist, no full adders given | 3804 | 9 | 1444 | 689 | 2777 | 2521 | +437.9% | -24.1% |
| x_area | EPFL netlist, full adders found automatically | 3856 | 6 | 1768 | 1429 | 1438 | 2548 | +445.3% | -7.1% |
