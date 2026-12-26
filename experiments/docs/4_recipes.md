# 用 ABC 指令改寫電路結構再 mapping

接續 [3_structure_sizing.md](3_structure_sizing.md)。

## 結論

- **固定 8 步 ABC 指令，不搜尋，route 後比原始結構快 28.9%**（8 個較大的電路，面積 +3%）。貪婪搜尋是 28.1%，沒有更好。
- **這 8 步是看同樣 8 個電路挑的，所以上面的數字偏樂觀。** 在 11 個沒看過的電路上，估計延遲的中位數是快 25.6%，面積 +13.4%。其中 9 個後來有 route，見 [5_paper_flow_and_public_code.md](5_paper_flow_and_public_code.md)。
- 改善集中在很深的電路（`adder`、`priority`）；`cavlc`、`dec`、`int2float` 幾乎沒差。

固定 8 步是 `if -g -K 6; if -x -K 6; refactor; refactor -z; balance; rewrite; rewrite -z; balance`，做兩輪。

## 搜尋整條 ABC 改寫指令

狀態是 AIG，動作是 15 種 ABC 改寫指令之一，分數是 `dch; map`＋調大小後的 STA（不含線延遲）。隨機、貪婪、MCTS 各 3 個 seed、各評分 100 次（`runs9b/`，[results_s9/summary.md](../results_s9/summary.md)）。估計延遲跟原始結構比：隨機 −32.3%、MCTS −34.5%、貪婪 −36.6%；不搜尋的固定指令：一次 `if -g` −25.6%、固定 8 步 −31.9%。

**route 驗證**（`stage10/`，時脈更緊，480 次 P&R，4 次失敗；路徑每一步都做 cec）。用的是第一版搜尋（`runs9/`）找到的結構：那一版把 ABC 寫檔的時間算進 hash，評分有一些浪費在重複的結構上，但結構本身等價、正確。完整表見 [results_s10/summary.md](../results_s10/summary.md)。

| 做法 | 延遲 vs ABC 原始結構 | 面積 |
|---|---|---|
| ABC 從 10 種挑 | −18.4% | −8% |
| ABC 一次 `if -g` | −22.1% | +3% |
| **ABC 固定 8 步，不搜尋** | **−28.9%** | +3% |
| ABC 貪婪搜尋 | −28.1% | −1% |
| ABC 從 9 次搜尋裡用 STA 挑 | −29.4% | −2% |

| 比較 | 延遲 | 較快 / 持平 / 較慢 |
|---|---|---|
| 貪婪 vs 隨機 | −3.7% | 4 / 3 / 1 |
| MCTS vs 隨機 | −3.1% | 4 / 1 / 3 |
| MCTS vs 貪婪 | +0.6% | 1 / 3 / 4 |
| PigMap 不搜尋 vs ABC（都用搜尋到的結構） | +2.1% | 1 / 2 / 5 |
| PigMap 隨機選堆 vs 不搜尋 | +1.3% | 1 / 1 / 6 |
| PigMap MCTS 選堆 vs 不搜尋 | +1.1% | 1 / 2 / 5 |
| PigMap MCTS vs 隨機選堆 | −0.2% | 3 / 4 / 1 |

**結論**：

- 結構是最大的影響因素。固定 8 步（`if -g; if -x; refactor; rewrite` 兩輪）不用搜尋就跟貪婪搜尋一樣快。這 8 步是看同樣 8 個電路的 STA 從 10 條裡挑的。沒看過的電路見下一節（估計）和[報告 5](5_paper_flow_and_public_code.md)（route 後）。
- MCTS 平均比隨機好約 3%，但 route 後是 4 勝 3 負；簡單的貪婪法一樣好。
- 在好的結構上，PigMap 選堆的搜尋（隨機或 MCTS）沒有幫助。PigMap 還是比 ABC 慢約 2～3%。
- square 的延遲從 1644 降到約 690，但面積大約 70%。voter 用固定 8 步反而慢 1.7%。

做法：`scripts/s8_gen.py`、`scripts/s9_search.py`、`scripts/s9_report.py`、`scripts/s9_fixed.py`、`scripts/s10_gen.py`，以及對應的 `*_drive.sh`。

## 固定 8 步在沒看過的電路上還有效嗎？（2026-12-24，只有估計延遲）

後來有 9 個小電路做了 route：比 ABC `dch; map` 快 37.3%，去掉 `adder` 是 25.9%，見[報告 5](5_paper_flow_and_public_code.md)。下面是當時的估計。

固定 8 步是看 8 個電路挑出來的，所以拿另外 11 個 EPFL 電路驗證（hyp 太大，沒跑）。估計延遲 = ABC 調大小後的 STA，不含線。也補上比原始 AIG 公平的對照：`yosys` 是照 Yosys 預設 ABC 腳本寫的（不含 retiming），`resyn2` 是 ABC 標準優化。完整表見 [results_s11/summary.md](../results_s11/summary.md)。

| 固定 8 步跟誰比（11 個沒看過的電路） | 延遲 geomean | 延遲中位數 | 較快 / 持平 / 較慢 | 面積 |
|---|---|---|---|---|
| 原始結構 | −45.3% | −25.6% | 9 / 1 / 1 | +13.4% |
| Yosys 式優化 | −42.8% | −26.0% | 10 / 0 / 1 | +25.3% |
| resyn2 | −41.5% | −16.6% | 8 / 2 / 1 | +20.2% |

- 平均值被 adder（−85%）、priority（−83%）拉大，cavlc、dec、int2float 幾乎沒差。看中位數比較保守。
- EPFL 的算術電路本來就是很深的結構（例如 ripple 式的 adder），改結構特別有利。RTL 合成出來的電路不一定有這麼多。
- 代價是面積：4 個算術電路（adder、max、sqrt、div）平均 +68%，div 是 2.4 倍。

試了三種省面積的做法，都不夠好：

| 做法 | 結果 |
|---|---|
| 新舊結構一起存成 choice，讓 mapper 挑（`merge`） | 跟固定 8 步比，沒看過的電路延遲 +6.0%、面積 +1.5% |
| 只有太慢的輸出換成新結構（`s11_select.py`） | 不穩定：div 在門檻 0.8 時面積 −24%、延遲不變，但門檻 1.0 時面積 +11%；sqrt 面積 +7～12%；square、multiplier 幾乎沒變（兩份結構有重複的邏輯） |
| 改完結構後，不增加總層數地回收面積（`s11_recover.py`） | 延遲約 −2%；面積在沒看過的 8 個小電路 −2%，在看過的 6 個電路 −8% |

等價檢查：完成的都通過，沒有失敗；最大的幾個電路有些還沒證完。做法：`scripts/s11_heldout.py`、`scripts/s11_select.py`、`scripts/s11_recover.py`，在 Mac 上跑，輸出在 `runs11/`。
