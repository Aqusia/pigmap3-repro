# 教科書架構、調大小的參數

前面都是拿原本的電路去改寫。這一份試兩個別的方向：

1. **整個電路換成教科書上的架構**，不從原本的 AIG 改。
2. **同一份 netlist，換 ABC 調 cell 大小的參數**。

## 結論

- **以下比的是 EPFL 給的 netlist，不是合成工具。** 跟 Yosys 從 RTL 合成比，這裡的 `multiplier` 只快約 2%，面積 2.4 倍；改用全加器 cell 才會又快又小，見 [8_vs_yosys.md](8_vs_yosys.md)。
- **算術電路換架構，比任何改寫或搜尋都有效。** Route 後 `multiplier` 快 51%（面積 2.1 倍）、`max` 快 44%（面積 1.5 倍）。`priority`、`adder`、`square`、`voter` 也快 6～30%。
- **不含線的估計會挑錯架構。** `adder` 照估計挑到 `koggestone`，route 後比原本慢 2%。改成 route 一次再挑，得到 `sklansky`，快 11%，面積差不多。
- **調大小的參數一直沒調好。** 換一組固定參數，15 個電路 route 後平均快 2.7%（12 快、2 持平、1 慢），面積 +1.4%。估計說的是 7.4%。[3_structure_sizing.md](3_structure_sizing.md) 試過另一組參數（`abc_wide`），換一批 netlist 就沒有效果；這一組是分三輪調，在 15 個電路上方向一致。
- **搜尋時改用新參數，沒有再變快**：route 後 −0.7%，在雜訊內。

## 1. 教科書架構

用 [s24_arith.py](../scripts/s24_arith.py) 直接產生 AIG，再 map、調大小：

| 電路 | 產生的架構 |
|---|---|
| `adder` | 平行前綴加法器：Sklansky、Kogge-Stone、Brent-Kung、Han-Carlson、Knowles |
| `max` | 四個數兩兩同時比較再選（onehot），或兩輪淘汰（tournament） |
| `priority` | 樹狀的優先編碼，或用前綴網路 |
| `square`、`multiplier`、`voter` | Dadda 壓縮樹，最後接一個平行前綴加法器 |

Route 後（ps，P&R 種子 0、2、3 平均；括號是面積）。教科書這一欄是**估計最快**的版本，沒有看 route 結果：

| 電路 | 四種已知做法最好的 | 搜尋 60 次 | 教科書，不搜尋 | 教科書 vs 已知做法 |
|---|---:|---:|---:|---:|
| max | 558 (357) | 518 (435) | **312** (531) | −44% |
| multiplier | 1582 (2472) | 沒跑 | **778** (5071) | −51% |
| priority | 209 (62) | **137** (53) | 146 (47) | −30% |
| square | 690 (2170) | 660 (2378) | **643** (2617) | −7% |
| voter | 744 (1688) | 723 (1282) | **702** (1162) | −6% |
| adder | 250 (184) | 250 (187) | 254 (334) | +2% |

- 六個電路平均 −25.5%，面積 +23%。教科書這欄用了第 3 節的新參數，前兩欄沒有；新參數本身只有約 3%。
- `priority` 是例外：搜尋從原本的電路就能找到更好的。
- 從教科書版本開始再搜尋（3 個小電路）：`adder` 238、`max` 312、`priority` 139。

### 估計挑架構準不準

把 `adder`、`max`、`priority` 的 72 個版本**全部** route（216 次）。相關是 Kendall tau，1 是排名完全一樣，0 是沒關係。
「route 一次再挑」用種子 0 挑，用種子 2、3 計分，所以沒有占到便宜。這張表每一欄都只算種子 2、3。

| 電路 | 版本數 | 估計與 route 後的相關 | 照估計挑 | route 一次再挑 | 四種已知做法 | 搜尋 |
|---|---:|---:|---:|---:|---:|---:|
| adder | 28 | +0.14 | 254 | **222** | 249 | 251 |
| max | 24 | +0.75 | **312** | 323 | 557 | 517 |
| priority | 20 | +0.74 | 144 | 144 | 209 | **137** |

`adder` 的估計幾乎沒有用。可能的原因是 Kogge-Stone 的線比 Sklansky 多很多，而估計不算線；這裡沒有另外量線長來確認。

### `sklansky` 在別的電路也比較好嗎

「不要選 `koggestone`」是看了 `adder` 才知道的，所以拿另外三個電路驗證（每種加法器取估計最快的 mapping）：

| 電路 | Sklansky | Brent-Kung | Han-Carlson | Kogge-Stone |
|---|---:|---:|---:|---:|
| square | 640 (2396) | 658 (2541) | **637** (2931) | 643 (2617) |
| voter | **699** (1286) | 710 (1199) | 702 (1162) | 709 (1217) |
| multiplier | **763** (4861) | 沒跑 | 沒跑 | 778 (5071) |

Sklansky 在三個電路都比 Kogge-Stone 快一點，但只有 0.5～1.9%，跟 P&R 種子的雜訊（約 1.5%）差不多。
**只能說選 Sklansky 不吃虧；大幅的差別只在 `adder` 上看到。**

## 2. 較大電路的搜尋

見 [6_other_representations.md](6_other_representations.md) 第 4 節：14 個電路平均快約 4%，中位數 1～3%。

報告 6 的表是 −4.5%，這裡的 [route 表](../results_s26/routed.md)是 −4.2%，兩個都對：netlist 完全相同，但這裡把其中 9 個小電路的時脈改了並重新 route
（例如 `max` 從 343 ps 調緊到 190 ps），另外 5 個電路的時脈不變。差 0.3% 在雜訊內。

## 3. 調大小的參數

前面全部用 `buffer -p; upsize; dnsize` 的預設值。[s25_sizing.py](../scripts/s25_sizing.py) 在 10 個小電路、20 份 netlist 上試 60 組隨機參數。14 組會失敗（都用到 `buffer -b`），剩 46 組。不含線的估計：

| | 延遲 | 面積 |
|---|---:|---:|
| 每份 netlist 各挑最好的一組 | −10.0% | +3.2% |
| 全部用同一組（第 50 組） | −7.6% | +3.2% |
| 第 50 組，用在沒參與挑選的 6 個電路（12 份 netlist） | −9.6%，12 份全部變快 | +6.8% |

同一份 mapping 只換第 50 組參數，route 後：**15 個電路平均 −2.7%，中位數 −2.6%，面積 +1.4%**。幅度小，但方向很一致。

固定 8 步的好處沒有因此消失：兩邊都用各自最好的參數，8 步還是比 `dch; map` 快 43.3%（原本 44.0%，10 個電路的估計）。

第 50 組：

```
topo; buffer -p -G 200; topo; upsize -W 5 -R 2 -J 200 -B 5; dnsize -I 5; upsize -W 5 -R 2 -J 200; dnsize -I 5; upsize -W 1 -R 10 -J 200; dnsize -I 5
```

## 4. 等價檢查

- 這裡送去 route 的 180 份 netlist，170 份證明等價。
- 其他 10 份是 `square`、`voter`、`multiplier` 的教科書版本，在時限內證不完。每份用 524,288 組隨機輸入跟原電路比對，沒有差異。**這不是證明。**
- 調大小的 60 份驗證結果全部證明跟調之前等價。

## 5. 限制

- 教科書架構只適用於知道功能的算術電路。`ctrl`、`cavlc` 這種控制邏輯用不上。
- 這其實是把 EPFL benchmark 裡慢的架構換掉。如果 RTL 寫 `a*b`，合成工具本來就會選架構，好處小很多，見 [8_vs_yosys.md](8_vs_yosys.md)。
- 延遲換面積的程度不同，`multiplier` 面積是 2.1 倍。這裡的 mapping 用不到全加器 cell，面積相同的比較見 [8_vs_yosys.md](8_vs_yosys.md)。
- 所有電路都沒有達到設定的時脈，比的是最長路徑的延遲。
- `multiplier` 沒有跑搜尋。

## 重跑

```bash
python3 experiments/scripts/s24_arith.py gen; SIZING=3 python3 experiments/scripts/s24_arith.py est     # 第 1 節
python3 experiments/scripts/s25_sizing.py run 60 ctrl router; python3 experiments/scripts/s25_sizing.py table
python3 experiments/scripts/s25_sizing.py heldout                                                      # 第 3 節
OUT=cmp22_z SIZING=3 MOVES=aig python3 experiments/scripts/s22_mixed_search.py run 60 1,2,3             # 新參數的搜尋
OUT=cmp22_zt SIZING=3 MOVES=aig TEXTBOOK=1 python3 experiments/scripts/s22_mixed_search.py run 60 1,2,3 adder max priority
python3 experiments/scripts/s26_route.py jobs adder max     # 較大的電路用 big、new；route 後跑 check、sim、report
python3 experiments/scripts/s27_variants.py jobs            # 全部版本；另外三個電路用 jobs2、sim2、report2
```

表：[教科書估計](../results_s24/arith-z.md)、[調大小](../results_s25/sizing.md)、[沒參與挑選的電路](../results_s25/heldout.md)、[route 比較](../results_s26/routed.md)、[72 個版本](../results_s27/variants.md)、[加法器架構](../results_s27/prefix.md)。
