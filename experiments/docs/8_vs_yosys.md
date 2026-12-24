# 跟 Yosys 從 RTL 合成比

[7_textbook_and_sizing.md](7_textbook_and_sizing.md) 的教科書架構，比的對象是 EPFL 給的 netlist。EPFL 的架構有些本來就慢，贏它不代表贏過一般合成工具。
這一份改成跟 **Yosys 從 RTL 合成**比。

## 結論

- **`multiplier` 快 51% 主要是因為 EPFL 的架構慢。** 跟 ORFS 直接合成 `a * b` 最好的設定比，教科書版只快約 6%，面積是 2.4 倍。
- **`max` 和 `priority` 的架構沒有額外好處。** 後段都用我們的流程時，Yosys 的架構跟教科書版一樣快（差 1% 以內），但 `max` 的 RTL 要直接寫成六組同時比較。比 ORFS 快的 7～20% 來自後段，不是架構。
- **`square`、`voter` 的教科書版確實比較好。** 比 ORFS 最好的設定快 21% 和 24%（面積 1.4 倍、2.7 倍）；後段相同時，也比 Yosys 的架構快 24% 和 15%，面積還比較小。
- **`adder` 看怎麼挑。** 照估計挑的跟 Yosys 架構一樣；用 route 後挑的 `sklansky`，比 ORFS 最好的設定快 20%，面積是 0.7 倍。
- **我們的 mapping 和調大小很花面積，不一定換到速度。** 同樣是 Yosys 的乘法器架構，接我們的流程是 883 ps、面積 4198；ORFS 自己做是 823～889 ps、面積 1963～2498。

## 比什麼

RTL 在 [rtl/](../rtl)，用一般寫法：`a + b`、`a * b`、`a * a`、迴圈累加、迴圈找最高位的 1。`max` 寫兩份：先兩兩比再比一輪，和六組同時比。

| 名稱 | 做法 |
|---|---|
| ORFS 預設 | ORFS 從 RTL 跑到底，Yosys 0.68，Kogge-Stone 加法器 |
| ORFS Booth | 同上，乘法器用 Booth |
| ORFS 自動換架構 | `SWAP_ARITH_OPERATORS`：在 floorplan 和 placement 時換加法器、乘法器架構 |
| Yosys 架構 + 我們的流程 | Yosys 產生 AIG（四種加法器；乘法另外試有無 Booth），接 4 種 mapping 和第 50 組調大小參數，取估計最快的 |

最後一種跟教科書版用完全一樣的後段，只差架構。所有做法的時脈、floorplan、P&R 設定都一樣。

## Route 後的延遲

單位 ps，P&R 種子 0、2、3 平均，括號是 cell 面積：

| 做法 | adder | max | priority | square | voter | multiplier |
|---|---:|---:|---:|---:|---:|---:|
| EPFL netlist，四種做法最好的 | 250 (184) | 558 (357) | 209 (62) | 690 (2170) | 744 (1688) | 1582 (2472) |
| **教科書，照估計挑** | 254 (334) | 312 (531) | 146 (47) | 643 (2617) | 702 (1162) | 778 (5071) |
| 教科書，Sklansky | 221 (185) | – | – | 640 (2396) | 699 (1286) | 763 (4861) |
| ORFS 預設 | 331 (216) | 701 (427) | 156 (55) | 876 (1733) | 927 (425) | 889 (1963) |
| ORFS Booth | – | – | – | 914 (1915) | – | 867 (2498) |
| ORFS 自動換架構 | 278 (267) | 821 (475) | 171 (55) | 817 (1807) | 950 (426) | 823 (2096) |
| Yosys 架構 + 我們的流程 | 254 (343) | 567 (488) | 144 (44) | 851 (5648) | 829 (1285) | 883 (4198) |
| ORFS 預設，六組同時比 | – | 389 (468) | – | – | – | – |
| ORFS 自動換架構，六組同時比 | – | 483 (755) | – | – | – | – |
| Yosys 架構 + 我們的流程，六組同時比 | – | 313 (517) | – | – | – | – |

- `max` 的 ORFS 自動換架構只有 2 個種子：種子 3 在 global routing 前失敗（DRT-0307，訊號線接到電源腳位）。
- 「教科書，Sklansky」的 `adder` 是看過 route 結果才挑的，見 [7_textbook_and_sizing.md](7_textbook_and_sizing.md)。

### 教科書版（照估計挑）快多少

| 電路 | vs EPFL 最好的做法 | vs ORFS 最好的設定（面積） | vs Yosys 架構 + 我們的流程（面積） |
|---|---:|---:|---:|
| adder | +2% | -9%（1.2 倍） | 0%（1.0 倍） |
| max | -44% | -20%（1.1 倍） | -1%（1.0 倍） |
| priority | -30% | -7%（0.9 倍） | +1%（1.1 倍） |
| square | -7% | -21%（1.4 倍） | -24%（0.5 倍） |
| voter | -6% | -24%（2.7 倍） | -15%（0.9 倍） |
| multiplier | -51% | -6%（2.4 倍） | -12%（1.2 倍） |

`square` 差這麼多，部分是因為 Yosys 把 `a * a` 當成一般乘法，沒有合併對稱的部分乘積：map 之前的 AIG 有約 34,000～41,000 個節點，EPFL 的只有 18,484 個。

### 加法器

`adder` 把 Yosys 的四種加法器都 route，各取估計最快的 mapping：

| Sklansky | Brent-Kung | Kogge-Stone | Han-Carlson |
|---:|---:|---:|---:|
| **239** (188) | 245 (233) | 254 (343) | 257 (231) |

Yosys 的加法器也是 Sklansky 最快，跟教科書版的結果一致。教科書的 Sklansky 是 221，但那是從 28 個版本裡看過 route 結果挑的，這裡只有 4 個，不能說架構本身比較好。

## 等價檢查

- ORFS 的做法檢查**最終 layout 的 netlist**，因為自動換架構會在 P&R 途中改電路。Yosys + 我們的流程檢查送去 route 的 netlist。
- `adder`、`max`、`priority` 共 31 份全部證明等價。
- `square`、`voter`、`multiplier` 共 27 份在時限內證不完，各用 262,144 組隨機輸入比對，沒有差異。**這不是證明。**
- 第一次檢查時 `priority` 被誤判成不等價：P&R 寫出的腳位順序不同，而檢查是照順序比。改成先照 RTL 固定順序後，全部證明等價。

## 限制

- 面積差很多，沒有比面積相同時誰快。
- 只比 Yosys。商用合成工具的算術架構通常更好，這裡沒有測。
- ORFS 用預設的合成指令，沒有另外調。我們這邊試過很多 mapping 和參數，調得比較多。
- `max` 的結果跟 RTL 怎麼寫關係很大，其他電路只寫了一種。

## 重跑

```bash
python3 experiments/scripts/s28_yosys.py gen; python3 experiments/scripts/s28_yosys.py est; python3 experiments/scripts/s28_yosys.py table
python3 experiments/scripts/s28_yosys.py jobs native        # 另外還有 ys、adders；route 後跑 check、report
```

表：[估計](../results_s28/yosys.md)、[route](../results_s28/routed.md)、[等價檢查](../results_s28/check.csv)。
