# 跟 PigMap3 有關的論文

整理到 2026-12-24。只放我們自己寫的重點和連結；IEEE / ACM 的 PDF 有版權，沒有放進來。
BibTeX 在 [references.bib](references.bib)。數字都是各論文對自己的基準，**不能互相比大小**。

## 最關鍵的幾篇

| 論文 | 做法 | 結果 | route 後？ | 對我們的意義 |
|---|---|---|---|---|
| **PigMap**，ICCAD'24，[10.1145/3676536.3676676](https://doi.org/10.1145/3676536.3676676) | 先擺放 AIG，用線長引導 mapping | – | 是 | PigMap3 的第一代 |
| **PigMap2**，TCAD'26，[10.1109/TCAD.2025.3618931](https://doi.org/10.1109/TCAD.2025.3618931) | 加上壅塞指標 | EPFL 延遲 −9%、功耗 −13%、面積 +9% | 是 | 刻意不做前段邏輯最佳化；把 gate sizing 列為未來工作 |
| **PigMap3**，ASP-DAC'26，[10.1109/ASP-DAC66049.2026.11420306](https://doi.org/10.1109/ASP-DAC66049.2026.11420306) | 關鍵路徑用 MCTS 選 cell | – | 是 | 這個 repo 重現的對象 |
| **PCR**，[arXiv 2610.01918](https://arxiv.org/abs/2610.01918) | 擺放後取小視窗，用整數規劃重選 cell | 平均 WNS 違規比 PigMap3 少 86.7% | 到 global route | **直接跟 PigMap3 比**，見下 |
| **DeltaMap**，[arXiv 2612.36630](https://arxiv.org/abs/2612.36630) | 只改 15% 的節點，MCTS + 學習模型 + 實際擺放 | EPFL 線長 −9.5% | IWLS 有 | 也量到 PigMap3：線長 −1.9%，64 次隨機搜尋 −3.3% |

### 兩篇論文的數字和我們的結論同方向

- **PCR**（作者跟 PigMap3 有重疊）的表 I 有 9 個案例，其中 **7 個 PCR 完全沒有改 mapping**，只走擺放和時序修補，
  平均仍明顯好於 PigMap3。也就是在他們的流程裡，保留原本的 mapping 往往比 PigMap3 重做的好。
  例外：partition_p 的 WNS 是 PigMap3 較好（−160.88 vs −184.16 ps）。
- **DeltaMap** 量到隨機搜尋比 PigMap3 好。它量的是線長，不是延遲。

## 其他有用的

| 論文 | 做法 | 結果 | route 後？ |
|---|---|---|---|
| Delay-Driven Iterative Mapping，TCAD'25，[10.1109/TCAD.2024.3524463](https://doi.org/10.1109/TCAD.2024.3524463) | 用 AIG 的 fanout 估負載和 slew，反覆 mapping 調參數 | 對 ABC（含 buffer、sizing）延遲 −10%，P&R 後 −6~7% | 是 |
| ExactMap，ICCAD'25，[10.1109/ICCAD66269.2025.11240698](https://doi.org/10.1109/ICCAD66269.2025.11240698) | 用上一輪 mapping 的實際負載估下一輪 | 對 `&nf` 延遲 −32%、面積 +3% | 否 |
| GradMap，ICCAD'25，[10.1109/ICCAD66269.2025.11240773](https://doi.org/10.1109/ICCAD66269.2025.11240773) | mapping、buffer、sizing 一起用梯度下降 | 無 sizing −33%，雙方都 sizing −12~17% | 否 |
| CPA-Remap，ICCD'25，[10.1109/ICCD65941.2025.00063](https://doi.org/10.1109/ICCD65941.2025.00063) | route 後把關鍵路徑附近重做，變慢就不換 | 7 個設計 TNS 改善 ≥9% | 是 |
| MCH，DAC'25，[10.1109/DAC63849.2025.11133368](https://doi.org/10.1109/DAC63849.2025.11133368) | 關鍵節點加「淺」的候選結構，其他加「小」的 | 對 `&nf` 延遲 −20.4%、面積 +9.75% | 否 |
| CRISTAL，ICCAD'25，[10.1109/ICCAD66269.2025.11240920](https://doi.org/10.1109/ICCAD66269.2025.11240920) | e-graph 產生候選結構，挑差異大的當 choice | 延遲 −8.35%、面積 −3.85% | 否 |
| E-morphic，DAC'25，[10.1109/DAC63849.2025.11133110](https://doi.org/10.1109/DAC63849.2025.11133110) | e-graph 改寫 + 模擬退火挑結構 | 對重複 `if -g` 的強基準延遲 −7.3%、面積 −12.5% | 否 |
| LevelSyn，[arXiv 2609.03594](https://arxiv.org/abs/2609.03594) | GNN 直接預測節點位置，再做線長導向 mapping | 只有 bar 有 route 後數字 | 1 個 |
| GPA，[arXiv 2601.14286](https://arxiv.org/abs/2601.14286) | GNN 預測 cell 延遲 | 對 techmap 延遲 −20%、面積 +25% | 否 |

## 公開程式

| 程式 | 狀態（2026-12-24） |
|---|---|
| [CRISTAL](https://github.com/chestercc1997/Cristal) | 能跑，但要改：4 個檔案的 import、多開一個編譯選項、裝 gawk。沒有授權條款 |
| [LevelSyn](https://github.com/zhoujy22/PhysicalAwareSynthesis) | ABC 部分（`pfmap`、`pwmap`）能編能跑。GNN 沒附訓練好的模型。沒有授權條款 |
| [E-morphic](https://github.com/Gy-Hu/E-Syn2) | 有公開，重現論文要用 `SA-golden-model-delaytuning` 分支。16 個電路跑成 15 個，結果在[報告 10](../experiments/docs/10_public_code_routed.md)。沒有標明授權條款 |
| [CPA-Remap](https://github.com/hemingxiao-3/CPA-remap) | 有公開，MIT，附一個小範例（`gcd`）。需要 ABC 和 OpenSTA。改元件名稱和時間單位後能跑，結果在[報告 10](../experiments/docs/10_public_code_routed.md) |
| PCR `github.com/jzj3021/PCR` | 論文寫的連結打開是 404 |

CRISTAL、LevelSyn 和 E-morphic 都沒有授權條款，所以我們沒有把它們的程式碼放進來，只放執行步驟和結果（見[報告 5](../experiments/docs/5_paper_flow_and_public_code.md) 第 4 節和報告 10）。

## 看論文時要注意

1. **沒做 sizing 的比較會高估 mapper**：GradMap 雙方都加 sizing 後，改善從 33% 掉到 12~17%。
2. **`if -g` 是強基準**：只跟單純的 `dch; map` 比會高估改善。
3. **很多論文沒有 route 後的數字**。我們的實驗裡，mapper 階段的好處常在 route 後消失。

沒讀到全文：MappingEvolve（DAC'26）。
