# pigmap3-repro

重現 PigMap3（*A Physically Aware Incremental Mapping Framework with On-the-fly Post-Layout Critical
Path Tracking*，ASP-DAC 2026），並測試還有什麼方法能讓電路更快。

**PigMap3 在做什麼**：把邏輯電路換成標準元件（technology mapping）時，先估計每個節點會擺在哪裡，
再用 MCTS 搜尋最慢的那幾條路徑要選哪些 cell。

## 結論

延遲都是擺放、繞線完（post-route）的結果，負的代表比較快。

1. **PigMap3 的 MCTS 搜尋，繞線後跟不搜尋一樣**（−0.1%）。剛選完 cell 時看起來快 8.3%，調完 cell 大小就幾乎不見了。
2. **先換電路結構有用得多。** 固定 8 步 ABC 指令、不搜尋，比 ABC 的 `dch; map` 快 37.3%（去掉 `adder` 是 25.9%）。
3. **算術電路直接用教科書架構更快。** 比四種 ABC 改寫做法裡挑最好的再快 25.5%，面積 +23%（6 個電路平均）。
4. **但第 3 點有一部分是因為 EPFL 的原始電路慢。** 改跟 Yosys + OpenROAD-flow-scripts（ORFS）從 RTL 合成最好的設定比，平均只快 9.0%，面積還多 38%。
5. **教科書架構要配上全加器 cell 才會又快又小。** `square`、`voter`、`multiplier` 平均比 ORFS 最好的設定快 18.0%、面積小 19.7%。我們的 mapping 和 PigMap3 都用不到這種兩個輸出的 cell。

這五點的電路和對照組不同，百分比不能互相加減。

## 從哪裡看起

| 想知道 | 看 |
|---|---|
| 數字和比較 | 下面的[實驗結果](#實驗結果) |
| 每個實驗怎麼做、程式和數據在哪 | [experiments/README.md](experiments/README.md) |
| 公開的 PigMap3 程式壞在哪、我們怎麼修、哪些是推測 | [docs/PIGMAP3_REPAIR.md](docs/PIGMAP3_REPAIR.md) |
| 相關論文 | 每篇的問題、想法、結果：[docs/PAPERS.md](docs/PAPERS.md)；簡表：[docs/RELATED_WORK.md](docs/RELATED_WORK.md)、[references.bib](docs/references.bib) |
| 自己跑跑看 | 下面的[編譯](#編譯)和[跑](#跑) |

## 實驗結果

用 OpenROAD-flow-scripts 和 ASAP7 跑，取各電路的幾何平均，負的代表比較快（面積則是比較小）。
沒註明的都是 3 個擺放種子的平均。

### 同條件比較

EPFL 9 個小電路，同一份元件庫、同一個時脈，對照 ABC 的 `dch; map`（[報告 5](experiments/docs/5_paper_flow_and_public_code.md)）：

| 做法 | 延遲 | 延遲，不含 `adder` | 面積 |
|---|---:|---:|---:|
| **ABC 固定 8 步改結構，不搜尋** | **−37.3%** | −25.9% | −2.5% |
| 固定 8 步 → PigMap3，不搜尋 | −36.2% | −24.6% | +1.5% |
| ABC 4 ×（`if -g; dch; map`），E-morphic 論文的比較基準 | −34.6% | −21.8% | +4.4% |
| 固定 8 步 → PigMap3，MCTS | −34.4% | −21.9% | +3.9% |
| CRISTAL（只有 7 個電路） | −34.0% | −21.9% | +5.1% |
| PigMap3 公開版流程 | +9.8% | +12.3% | +22.7% |
| PigMap3 照論文，MCTS | +14.8% | +16.3% | +6.9% |
| PigMap3 照論文，不搜尋 | +14.9% | +14.9% | +6.1% |
| LevelSyn `pfmap`（不是完整方法，見下） | +37.8% | +31.3% | +16.1% |

- 改善集中在 `priority`、`adder`、`router`、`max`；`cavlc`、`dec` 幾乎沒差。
- 論文的輸入是先最佳化過的電路。「照論文」那兩列吃的是原始 EPFL 電路，「固定 8 步 → PigMap3」則先改過結構。
- CRISTAL 那 7 個電路上，固定 8 步是 −44.4%。
- LevelSyn 沒有公開訓練好的模型，位置改用 Poracle 的座標。

### 各個實驗

每一列的電路、對照組和時脈都不同，**不能互相比大小**。

| 報告 | 問題 | 結果 |
|---|---|---|
| [1](experiments/docs/1_search.md) | 公開版的 MCTS 有比不搜尋好嗎？ | 剛選完 cell 時，小電路快 10.3%、大電路快 16.7%；繞線後只剩 −0.8% 和 +1.6%（1 個種子）。跟隨機搜尋也差不多 |
| [2](experiments/docs/2_estimators.md) | 哪種估計最接近繞線後的延遲？ | 便宜的估計裡，用 Poracle 座標再修 buffer 和 cell 大小最準（排名相關 0.47，原本 0.18）。拿它引導 MCTS，繞線後沒有變快 |
| [3](experiments/docs/3_structure_sizing.md) | 換結構、調 cell 大小有用嗎？ | 8 個大電路：ABC `dch; map` 加調大小，比 PigMap 不搜尋快 10.1%；PigMap 只加調大小快 3.8%（時脈較鬆） |
| [4](experiments/docs/4_recipes.md) | 哪種改結構的指令最好？要搜尋嗎？ | 8 個大電路：固定 8 步比原始結構快 28.9%，貪婪搜尋快 28.1%，搜尋沒有更好。8 步就是在這 8 個電路上挑的，所以偏樂觀；上面那張表的 9 個電路沒有拿來挑 |
| [5](experiments/docs/5_paper_flow_and_public_code.md) | 照論文做的 PigMap3，跟公開程式比呢？ | 見上表。MCTS 對不搜尋是 −0.1% |
| [6](experiments/docs/6_other_representations.md) | 換別的邏輯表示法（XAG、MIG 等）有用嗎？ | 單獨改用 SOP、ESOP、XAG、MIG 或 XMG，都比固定 8 步慢 11～65%（只有估計，沒有繞線）。用 ABC 指令搜尋結構，14 個電路繞線後比四種已知做法挑最好的快 4.5%，去掉 `priority` 只剩 1.7% |
| [7](experiments/docs/7_textbook_and_sizing.md) | 算術電路直接換成教科書架構呢？ | 跟改寫 EPFL 原始電路的四種做法挑最好的比：6 個電路平均快 25.5%、面積 +23%。`multiplier` 快 51% 但面積 2.1 倍，`max` 快 44% 但面積 1.5 倍，`adder` 反而慢 2% |
| [8](experiments/docs/8_vs_yosys.md) | 跟 Yosys + OpenROAD-flow-scripts（ORFS）直接從 RTL 合成比呢？ | 同樣 6 個電路，每個都讓 ORFS 挑最好的設定和 RTL 寫法：教科書架構平均快 9.0%，但面積 +38%。`square`、`voter`、`multiplier` 改用全加器 cell、兩邊都走 ORFS 後，分別快 23%、19%、11%，面積也都比較小 |
| [9](experiments/docs/9_full_adder_trees.md) | 全加器的加法樹還能再快嗎？ | 照訊號到達時間來接，`voter` 比報告 8 再快 6.6%，`square` 和 `multiplier` 沒有變快。省掉反相器只會變小，不會變快；告訴合成工具哪些位元早到也沒用 |
| [10](experiments/docs/10_public_code_routed.md) | 論文的公開程式和網表，在我們的流程裡真的比較快嗎？ | 對固定 8 步：E-morphic 慢 8.3%（中位數 2.9%），CRISTAL 慢 12.9%（中位數 7.9%）。CPA-Remap 幾乎沒效果。PigMap3 作者的 7 個電路：比作者的 Yosys 對照組快 13.2%、面積小 10.8%；固定 8 步再快 4.1%，但面積多 13.1%，不算贏 |

### 看數字時要注意

- 報告 1～9 的電路功能都來自 EPFL benchmark，都是純組合邏輯。有暫存器的設計只有報告 10 的 7 個（PigMap3 作者的電路）。
- 同一份 netlist 只換擺放種子，延遲的標準差中位數就有 0.8～1.5%，所以 1～2% 的差距不要當真。
- 報告 7～9 有 316 份 netlist 沒能證明等價（報告 7 有 10 份、報告 8 有 108 份、報告 9 有 198 份，都是 `square`、`voter`、`multiplier`），只用隨機輸入比對過，沒有發現差異。

## 編譯

需要 cmake 和 C++17 編譯器（macOS clang、GCC 14 都編過）。

```bash
scripts/setup.sh
```

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
```

```bash
make -C build -j8 phyLS abc
```

找不到 readline 時，cmake 加 `-DREADLINE_FOUND=FALSE`。

## 元件庫

用 OpenROAD-flow-scripts 的 ASAP7 RVT FF liberty（`flow/platforms/asap7/lib/NLDM`，先解壓縮）。檔案太大，沒放進 repo。

```bash
scripts/make_lib.sh <liberty 資料夾>
```

## 跑

```bash
scripts/run_imap.sh examples/ctrl.aig examples/ctrl.def runs/ctrl
```

腳本跑完會用 ABC `cec` 確認輸出跟原電路等價。結果是 `runs/ctrl/best.v`，每次評估印在 `runs/ctrl/imap.log`。

換別的電路，先用 OpenROAD 產生 AIG 節點的座標（論文的 Poracle，需要 docker 或 podman）：

```bash
scripts/place.sh my.aig runs/my
```

### 原版和我們的版本

| 想跑 | 怎麼跑 |
|---|---|
| 照論文的版本 | 上面的指令，不加選項 |
| **原版的搜尋流程** | 同一個指令，最後加 `--flow released` |
| 原版的程式碼 | 切到 [`original`](https://github.com/Aqusia/pigmap3-repro/tree/original) 分支，只有讓它跑得起來的修改 |

```bash
scripts/run_imap.sh examples/ctrl.aig examples/ctrl.def runs/ctrl_released --flow released
```

`original` 分支和 `--flow released` 用同一組亂數時，9 個小電路各跑 3 次，27 次輸出的 netlist 完全相同。
差別只在 `original` 照原作者的寫法，每次用不同的亂數；`--flow released` 固定亂數，要換就設環境變數 `PIGMAP_SEED`。

### 選項

| `imap` 選項 | 意思 | 預設 |
|---|---|---|
| `--flow paper` / `released` | 照論文 / 公開版原本的流程 | `paper` |
| `--critical 0.1` | 交給 MCTS 的最慢路徑比例 | 0.1（論文） |
| `--length 10` | 一個 recipe 最多幾步 | 10（公開版） |
| `--evaluations 100` | 最多評估幾個狀態；0 = 不搜尋 | 100 |
| `--seed 1` | 亂數種子 | 1 |

## repo 裡有什麼

| 資料夾 | 內容 | 誰寫的 |
|---|---|---|
| `src/` | phyLS；`imap` 指令就是 PigMap3，主要在 `src/core/` 的 `MCTS.hpp`、`MapUCT.hpp`、`mapper_MCTS.hpp` | 原作者，我們修過 |
| `scripts/`、`patches/`、`examples/` | 編譯、準備元件庫、跑一個電路 | 我們 |
| `experiments/` | 所有實驗的報告、程式、數據，見 [experiments/README.md](experiments/README.md) | 我們 |
| `docs/*.md`、`docs/references.bib` | 修改說明、相關論文 | 我們 |
| `docs/*.rst`、`benchmarks/`、`lib/` | phyLS 原本的文件、測試電路、用到的函式庫 | 原作者 |

## 來源和授權

- 原始程式是 [panhomyoung/phyLS](https://github.com/panhomyoung/phyLS) commit `fc47bf1`，MIT License
  （見 [LICENSE](LICENSE)，原 README 在 [README.phyLS.md](README.phyLS.md)）。git 歷史從原作者的 commit 接下來。
- 這不是作者的官方版本。論文沒寫清楚的地方是我們推測的，都列在 [docs/PIGMAP3_REPAIR.md](docs/PIGMAP3_REPAIR.md)。
