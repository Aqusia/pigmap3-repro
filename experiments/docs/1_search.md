# MCTS 比隨機選堆、比不搜尋好嗎？

全部用公開版流程（`--flow released`）加上下面的實驗開關。照論文改過的流程不在這份實驗裡。

## 結論

| 比較 | 9 個電路 geomean | 較好 / 持平 / 較差 |
|---|---|---|
| MCTS（原版）vs 隨機選堆 | **−0.7%** | 4 / 3 / 2 |
| MCTS（修好 reward、PUCT=1）vs 隨機選堆 | −1.1% | 3 / 4 / 2 |
| MCTS 修好 reward（PUCT=50）vs 原版 | +0.2% | 0 / 8 / 1 |
| MCTS（原版）vs 4 堆各跑一次（共 32 次評估） | **+0.1%** | 3 / 3 / 3 |
| MCTS（原版）vs 不搜尋（DP、DP+repair 取好的） | **−10.3%** | 6 / 3 / 0 |
| 隨機選堆 vs 不搜尋 | −9.7% | 7 / 2 / 0 |
| 4 堆各跑一次 vs 不搜尋 | −10.4% | 7 / 2 / 0 |

（delay 越小越好，負值代表前者較好。持平 = 差距在 ±0.5% 內。）

- **「從 4 堆整批拼片」這個做法有用**：比不搜尋平均好約 10%。
- **但 MCTS 本身沒有額外貢獻**：跟隨機選堆、或「4 堆各固定跑一次」差不多。
- **修好 reward 的 bug 也沒差**：PUCT=50 時探索項主導選擇，reward 幾乎不影響結果。
- **route 完後，約 10% 的好處幾乎消失**（只剩 adder），MCTS 仍然 ≈ 隨機選堆；用 Poracle 座標估的線延遲也預測不了 route 後的排名（下節）。
- **大電路 + 考慮線的 reward**（見「大電路」一節）：
  - route 完後，搜尋反而比不搜尋差 1～4%。
  - MCTS 只比隨機選堆好約 1.5%，而且這不是 reward 帶來的。
  - 把線加進 reward 幾乎沒影響。

詳細表格見 [results/summary.md](../results/summary.md)，原始數字見 `results/summary.csv`、`results/results.csv`。

## Post-route 檢查（ORFS，ASAP7）

每個電路取 13 份 netlist：DP、DP+repair、4 堆中最好的一堆、random 5 個種子、MCTS（原版）5 個種子的最佳 netlist。
全部用 ORFS 跑完 place & route。時脈用 virtual clock，週期 = 該電路 mapper delay 最小值 × 0.8。
post-route delay = 週期 − 最終 WNS。完整表格見 [postroute/summary.md](../postroute/summary.md)。

| 比較（route 完的 delay） | 9 個電路 geomean | 較好 / 持平 / 較差 |
|---|---|---|
| MCTS vs 隨機選堆 | +0.5% | 3 / 3 / 3 |
| MCTS vs 4 堆中最好的一堆 | −1.1% | 4 / 1 / 4 |
| MCTS vs 不搜尋 | −0.8% | 2 / 2 / 5 |
| 隨機選堆 vs 不搜尋 | −1.2% | 2 / 2 / 5 |

- mapper 階段約 10% 的好處，route 完後幾乎不見了，只有 adder 還留著（−17.8%）。
- MCTS 跟隨機選堆仍然沒差。

### 座標估計準不準

問題：PigMap3 用 mapping 前那一次 AND2 placement 的座標估線延遲。這個估計能不能預測真正 place / route 後的結果？

做法：把每份 netlist 的每個 cell 放回 Poracle 座標（`scripts/coord_pos.py`，
用隨機模擬把 mapped net 對回 AIG node，117 份全部對上），再用 OpenROAD `estimate_parasitics -placement` 算線的 RC
（`scripts/sta_stage.tcl`）。兩種放法：

- `coord_centroid`：cell 放在 fanin node 座標的平均（phyLS 的 `compute_gate_position`）。
- `coord_root`：cell 放在自己輸出那個 node 的座標。

每個電路在不重複的 netlist 間算 Spearman ρ（9 個電路平均）：

| 估計方式 | ρ → ORFS place 後 | ρ → route 後 | 照它挑 netlist，route 後比最好的慢 |
|---|---|---|---|
| mapper STA（沒有線） | +0.04 | +0.19 | 2.9% |
| 座標估計（centroid，phyLS 的規則） | +0.14 | +0.26 | 3.4% |
| 座標估計（root） | +0.17 | +0.30 | 3.3% |
| ORFS place 後的 STA | — | **+0.75** | **0.1%** |

- 座標估計只比完全不算線好一點點，跟 route 後的排名仍然幾乎無關。
- 真的做完 placement（含 repair_design）後的 STA 就準很多。
- 所以落差不在「有沒有算線」，而在「預先放好的座標 + 原始 cell 大小」跟「真正 placement + 修 timing」之間。

### Post-route 的限制

- 每個電路只有 5～12 份不重複的 netlist（很多種子收斂到同一份），所以 ρ 雜訊很大。
- cavlc、i2c、max 的 13 份 netlist 在 route 後全部達到時脈（WNS ≥ 0）。repair_timing 達標就停手，
  所以這三個電路 route 後的差異有一部分是這個效應造成的。
- dec 有 8 個輸入、256 個輸出，pin 太多，CORE_UTILIZATION 降到 20 才放得下；其他電路用 40。
- ORFS 會換 cell 大小、插 buffer，這本來就是真實流程的一部分，但也會把 mapping 的差異抹平。

重跑：

```bash
python3 scripts/pr_gen.py                      # 產生 postroute/<bench>/<method>/ 和 jobs.lst
for j in $(cat postroute/jobs.lst); do python3 scripts/coord_pos.py ${j%/*} postroute/$j/netlist.v postroute/$j/coord; done
docker run --rm --platform linux/amd64 -v "$PWD":/work openroad/orfs:26Q4-615-g8ba54e723 bash /work/scripts/pr_all.sh 6
docker run --rm --platform linux/amd64 -v "$PWD":/work openroad/orfs:26Q4-615-g8ba54e723 bash /work/scripts/sta_all.sh 4
python3 scripts/pr_collect.py                  # postroute/summary.md, summary.csv
```

## 大電路 + 考慮線的 reward（工作站）

9 個較大的 EPFL 電路（bar 3.3k ～ mem_ctrl 47k 個 AND），每種搜尋 3 個種子。每個方法各用兩種 reward 跑一次：

- `nw`：公開版 reward，ABC STA 不算線。
- `w`：考慮線的 reward，即打開公開版註解掉的 `stime_of_res`。每條線的負載加上 0.166 fF/µm × driver 到 fanout 的 HPWL（取最大的一條），座標用 Poracle。0.166 fF/µm 是 ORFS ASAP7 的 signal wire 值。

另外多比一個 `MCTS (fixed, PUCT=1)`：公開版的 reward 永遠是 INT_MIN，所以只有這個版本的搜尋樹真的會被 reward 引導。

### mapper 階段（用各自的 reward 量，前 40 次評估）

| 比較 | nw | w |
|---|---|---|
| MCTS（原版）vs 隨機選堆 | −1.6%（5/3/1） | −1.1%（4/5/0） |
| MCTS（reward 引導）vs 隨機選堆 | +2.3%（3/0/6） | +1.4%（2/2/5） |
| MCTS（原版）vs 4 堆中最好的一堆 | −3.6% | −2.6% |
| MCTS（原版）vs 不搜尋 | −16.7% | −14.4% |
| 隨機選堆 vs 不搜尋 | −15.3% | −13.4% |

### route 完（ORFS，110 份不重複 netlist）

| 比較（route 完的 delay） | nw | w |
|---|---|---|
| MCTS（原版）vs 隨機選堆 | −1.5%（6/2/1） | −1.6%（3/3/3） |
| MCTS（reward 引導）vs 隨機選堆 | −0.5% | +0.2% |
| MCTS（原版）vs 不搜尋 | **+1.6%**（3/0/6） | **+1.3%**（3/0/6） |
| 隨機選堆 vs 不搜尋 | +3.1% | +3.0% |
| 4 堆中最好的一堆 vs 不搜尋 | +3.3% | +4.2% |

考慮線的 reward 和公開版相比（同一方法，route 完）：MCTS −0.3%、隨機 −0.2%、最好的一堆 +0.9%，都幾乎沒差。

座標估計準不準（Spearman ρ 對 route，9 個電路平均）：

| 估計方式 | ρ | 照它挑，route 後比最好的慢 |
|---|---|---|
| 不算線 | +0.17 | 4.0% |
| 座標估計（centroid） | **+0.45** | 2.9% |
| 座標估計（root） | +0.18 | 6.2% |
| ORFS place 後 | +0.77 | 0.6% |

解讀：

- mapper 階段搜尋比不搜尋好約 15%，route 完反而平均差 1～4%，9 個電路裡有 6 個是不搜尋最好。
- MCTS 比隨機選堆好約 1.5%，而且 mapper 階段和 route 後都一樣。但讓 reward 真正引導的版本反而沒比隨機好，所以這 1.5% 不是靠 reward 學到的，比較可能來自搜尋樹本身的展開方式。
- 把線加進 reward 對 route 後的結果幾乎沒影響。
- 大電路上，centroid 座標估計的排名比不算線準（ρ 0.45 vs 0.17）。小電路上兩者差不多（0.26 vs 0.19）。但仍遠不如真正做完 placement（0.77）。

限制：

- bar、sqrt、mem_ctrl 的 netlist 全部達到時脈，multiplier 是 18 份中 14 份達到。達標後 repair_timing 就停手，所以這幾個電路量到的是「placement + repair_design 後」的 delay，沒有做 timing 修補。
- log2/dp 和 mem_ctrl/dp 沒跑完 route（netlist 比 DP+repair 慢 2～3 倍，不影響「不搜尋」的比較）。
- 為了讓考慮線的 STA 正確，對公開版 phyLS 又改了兩處，見下節最後兩條。

工作站上的重跑方式：工作目錄是 `experiments/`，phyLS 要用 `gcc-toolset-14` 編譯，cmake 加 `-DREADLINE_FOUND=FALSE`。ORFS 用 rootless podman 跑（`scripts/podrun.sh`）。

```bash
REWARDS=nw,w JOBS=24 python3 scripts/run_exp2.py      # log2 每個 run 要 ~8 GB，請另外用 JOBS=8 跑
python3 scripts/analyze2.py                            # results2/summary.md
python3 scripts/pr_gen2.py                             # postroute2/<bench>/<job>/，相同 netlist 只跑一次
for j in $(cat postroute2/jobs.lst); do python3 scripts/coord_pos.py ${j%/*} postroute2/$j/netlist.v postroute2/$j/coord; done
scripts/podrun.sh env NUM_CORES=4 bash /work/scripts/pr_all2.sh 24
scripts/podrun.sh bash /work/scripts/sta_all2.sh 12
python3 scripts/pr_collect2.py                         # postroute2/summary.md
```

## 量的是什麼

- 每個被評估的狀態都是一份完整 netlist（MCTS 已選定的片 + 其餘由 mapper 的 DP 補）。
- delay 用 ABC `stime`（ASAP7 RVT FF），也就是公開版 reward 用的同一個 STA。
- 每種方法取「評估過的 netlist 中 delay 最小的」；搜尋類方法取前 40 次評估，5 個亂數種子平均。

## 比較的方法

| 名稱 | 做法 |
|---|---|
| `dp` | 不搜尋：整個電路用 mapper 的 delay DP |
| `dp_repair` | `dp` + 搜尋流程在拼超過 60% 後會做的整體 exact-area pass（`repair()`） |
| `fixed_aK` | 每步都從第 K 堆拿（0=delay、1=area、2=最長線、3=總線長），跑 1 輪 |
| `random` | 每步隨機選一堆，10 輪 |
| `mcts_orig` | 公開版 MCTS（reward 照原樣：baseline=0、轉 int，模擬 x86 行為 → 全部變 INT_MIN） |
| `mcts_fixed` | reward 修好（baseline = 起點 delay、有正負號的 double），PUCT=50 |
| `mcts_fixed_c1` | 同上，但 PUCT=1，讓 reward 真的主導選擇 |

## 重要限制

- **PigMap 的輸入跟論文不同**：論文 Fig. 2 的輸入標的是「Optimized AIG」，IWLS'05 實驗也先用 Yosys 做邏輯優化（EPFL 實驗沒寫用什麼優化）。我們標「原始結構 / orig」的 PigMap 直接用未優化的 EPFL AIG，所以不能拿來代表論文的完整流程。比較 mapper 本身，要看兩邊用同樣結構的結果。
1. **上面的結論表是 mapper 內部 STA 的 delay**；route 完的結果見「Post-route 檢查」。
2. **STA 裡線的 delay 是 0**：ASAP7 liberty 沒有 wire load 表，ABC 顯示 `WireLoad = "none"`。
   座標只影響 4 堆的排序（MW、TW），不影響打分。
3. **電路小**：上面的結論表用 EPFL 的 9 個小電路，不是論文用的 IWLS'05。較大電路的結果見「大電路」一節。
4. **為了讓原版能跑，有改幾個地方**（下一節）。
