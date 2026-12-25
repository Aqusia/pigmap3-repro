# 跟 Yosys 從 RTL 合成比

[7_textbook_and_sizing.md](7_textbook_and_sizing.md) 的教科書架構，比的對象是 EPFL 給的 netlist。EPFL 的架構有些本來就慢，贏它不代表贏過一般合成工具。
這一份改成跟 **Yosys 從 RTL 合成**比。

## 結論

- **教科書架構用上全加器 cell 之後，`square`、`voter`、`multiplier` 比 ORFS 最好的設定又快又小**：分別快 23%、19%、11%，面積小 41%、3%、9%。
- **沒用全加器時不是這樣。** 之前的教科書版面積是 ORFS 的 1.4～2.7 倍，`multiplier` 只快 2%。原因是我們的 mapping 只認得單輸出的 cell，用不到 ASAP7 的全加器（兩個輸出）。
- **`multiplier` 比 EPFL 快 51% 主要是因為 EPFL 的架構慢**，不要拿這個數字代表贏過合成工具。
- **`max` 和 `priority` 的架構沒有額外好處。** 後段都用我們的流程時，Yosys 的架構跟教科書版一樣快（差 1% 以內），但 `max` 的 RTL 要直接寫成六組同時比較。
- **`adder` 看怎麼挑。** 照估計挑的版本比 ORFS 最好的設定慢 7%；用 route 後挑的 `sklansky` 快 7%，面積小 43%。

## 比什麼

RTL 在 [rtl/](../rtl)，用一般寫法：`a + b`、`a * b`、`a * a`、迴圈累加、迴圈找最高位的 1。`max` 寫兩份：先兩兩比再比一輪，和六組同時比。

| 名稱 | 做法 |
|---|---|
| ORFS 預設 | ORFS 從 RTL 跑到底，Yosys 0.68，Kogge-Stone 加法器 |
| ORFS Booth | 同上，乘法器用 Booth |
| ORFS 省面積 | `ABC_AREA=1`：合成時以面積為主，不足的速度留給 P&R 補 |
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
| ORFS 省面積 | 237 (327) | 585 (484) | 615 (59) | 794 (1842) | 901 (423) | 790 (2099) |
| **教科書 + 全加器，ORFS 省面積** | – | – | – | **608** (1079) | 727 (412) | **707** (1904) |
| Yosys 架構 + 我們的流程 | 254 (343) | 567 (488) | 144 (44) | 851 (5648) | 829 (1285) | 883 (4198) |
| ORFS 預設，六組同時比 | – | 389 (468) | – | – | – | – |
| ORFS 自動換架構，六組同時比 | – | 483 (755) | – | – | – | – |
| ORFS 省面積，六組同時比 | – | 341 (630) | – | – | – | – |
| Yosys 架構 + 我們的流程，六組同時比 | – | 313 (517) | – | – | – | – |

- `max` 的 ORFS 自動換架構只有 2 個種子：種子 3 在 global routing 前失敗（DRT-0307，訊號線接到電源腳位）。
- 「教科書，Sklansky」的 `adder` 是看過 route 結果才挑的，見 [7_textbook_and_sizing.md](7_textbook_and_sizing.md)。

- ORFS 省面積通常也比較快：先做小，P&R 再把慢的地方放大。例外是 `priority`，變成 615 ps，沒有查原因。

### 教科書版（照估計挑，沒用全加器）快多少

| 電路 | vs EPFL 最好的做法 | vs ORFS 最好的設定（面積） | vs Yosys 架構 + 我們的流程（面積） |
|---|---:|---:|---:|
| adder | +2% | +7%（1.0 倍） | 0%（1.0 倍） |
| max | −44% | −8%（0.8 倍） | −1%（1.0 倍） |
| priority | −30% | −7%（0.9 倍） | +1%（1.1 倍） |
| square | −7% | −19%（1.4 倍） | −24%（0.5 倍） |
| voter | −6% | −22%（2.7 倍） | −15%（0.9 倍） |
| multiplier | −51% | −2%（2.4 倍） | −12%（1.2 倍） |
| **平均** | −25.5%（+23%） | **−9.0%**（+38%） | −9.0%（−10%） |

這份報告的第一版寫平均比 ORFS 快 14.8%、`multiplier` 快 6%。那時沒有試 ORFS 的省面積設定，對手不夠強，所以更正。

`square` 差這麼多，部分是因為 Yosys 把 `a * a` 當成一般乘法，沒有合併對稱的部分乘積：map 之前的 AIG 有約 34,000～41,000 個節點，EPFL 的只有 18,484 個。

## 面積相同時誰快

上表的教科書版走我們自己的 mapping，ORFS 走它自己的，面積差很多，不好比。這裡**兩邊都走完整的 ORFS**，只差輸入：
一邊是 `a * b` 這種 RTL，一邊是把教科書架構寫成 Verilog。每個架構跑一般和省面積兩種設定，P&R 種子 0、2、3。

| 電路 | ORFS 從 RTL，最好的設定 | 教科書，只給邏輯閘 | 教科書，指定全加器 cell |
|---|---:|---:|---:|
| square | 794 (1842) | 700 (2041) | **608 (1079)** |
| voter | 901 (423) | 858 (862) | **727 (412)** |
| multiplier | 790 (2099) | 843 (3933) | **707 (1904)** |

每格是該類最快的一個，括號是面積。全部 12 種都在 [area.md](../results_s28/area.md)。

- **關鍵是全加器。** ORFS 會把 `a * b` 裡的加法直接換成 ASAP7 的全加器 cell，最後用了約 1,000～3,800 個。
  教科書版如果只給邏輯閘，工具只認回十幾個，其他都用小 cell 拼，`voter` 和 `multiplier` 的面積就變成約 2 倍。
- **用上全加器後，教科書的 12 個結果全部比 ORFS 最好的設定快，面積也都比較小**（快 1～23%）。所以不是剛好挑到一個好的。
- `square` 省最多，因為教科書版合併了對稱的部分乘積，全加器只要 1,831 個，ORFS 要 3,565 個。
- `multiplier` 兩邊的全加器數量幾乎一樣（3,844 和 3,837），所以快的 11% 應該來自接法和最後的加法器。
- **三個電路平均快 18.0%、面積小 19.7%。** 六個電路合起來（另外三個用照估計挑的版本）平均快 10.8%、面積小 14.8%。

這也說明我們前面所有實驗的一個弱點：ABC 的 `map` 和 PigMap3 都只用單輸出的 cell，在加法很多的電路上會吃虧。

### 加法器

`adder` 把 Yosys 的四種加法器都 route，各取估計最快的 mapping：

| Sklansky | Brent-Kung | Kogge-Stone | Han-Carlson |
|---:|---:|---:|---:|
| **239** (188) | 245 (233) | 254 (343) | 257 (231) |

Yosys 的加法器也是 Sklansky 最快，跟教科書版的結果一致。教科書的 Sklansky 是 221，但那是從 28 個版本裡看過 route 結果挑的，這裡只有 4 個，不能說架構本身比較好。

## 等價檢查

- ORFS 的做法檢查**最終 layout 的 netlist**，因為自動換架構會在 P&R 途中改電路。「面積相同時誰快」那一節也是檢查最終 netlist。Yosys + 我們的流程檢查送去 route 的 netlist。
- `adder`、`max`、`priority` 共 43 份全部證明等價。
- `square`、`voter`、`multiplier` 共 108 份在時限內證不完，各用 262,144 組隨機輸入比對，沒有差異。**這不是證明。**
- 第一次檢查時 `priority` 被誤判成不等價：P&R 寫出的腳位順序不同，而檢查是照順序比。改成先照 RTL 固定順序後，全部證明等價。

## 限制

- 面積相同的比較只做了 `square`、`voter`、`multiplier`。
- 全加器版的架構是我們直接指定 cell，不是 mapper 自己找到的。ORFS 那邊只試了它內建的選項。
- 只比 Yosys。商用合成工具的算術架構通常更好，這裡沒有測。
- ORFS 用預設的合成指令，沒有另外調。我們這邊試過很多 mapping 和參數，調得比較多。
- `max` 的結果跟 RTL 怎麼寫關係很大，其他電路只寫了一種。

## 重跑

```bash
python3 experiments/scripts/s28_yosys.py gen; python3 experiments/scripts/s28_yosys.py est; python3 experiments/scripts/s28_yosys.py table
python3 experiments/scripts/s28_yosys.py jobs native        # 另外還有 ys、adders；route 後跑 check、report
python3 experiments/scripts/s28_yosys.py area; python3 experiments/scripts/s28_yosys.py fa      # 面積相同的比較；route 後跑 area_report
```

表：[估計](../results_s28/yosys.md)、[route](../results_s28/routed.md)、[面積相同的比較](../results_s28/area.md)、[等價檢查](../results_s28/check.csv)。
