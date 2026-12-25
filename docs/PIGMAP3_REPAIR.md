# PigMap3 修了什麼、為什麼

對照對象：論文 Section III（Algorithm 1、Algorithm 2、式 1–3、Definition 1–3），和公開的 phyLS
commit `fc47bf1` 的 `imap` 指令。

分三類，每一類是一個 commit：

1. 不改就編不過。
2. 不改就跑不起來，或結果沒有意義。
3. 跑得起來，但跟論文寫的不一樣。照論文改，原本的流程保留成 `--flow released`。

只做前兩類的程式在 [`original`](https://github.com/Aqusia/pigmap3-repro/tree/original) 分支，那就是「能跑的原版」。

## 1. 編譯

| 檔案 | 問題 | 改法 |
|---|---|---|
| `src/phyLS.cpp` | 用到 `getrusage` 等，沒 include | 加 `<sys/time.h>`、`<sys/resource.h>` |
| `lib/alice`（patch） | pybind11 要 Python 已移除的 `distutils` | 不編 Python 介面（沒用到） |
| `lib/mockturtle`（patch） | `choice_view` 的 `const` 成員讓 GCC 14 編不過 | 拿掉 `const` |

submodule 是別人的 repo，所以改動放在 `patches/`，由 `scripts/setup.sh` 套用。

## 2. 執行

| 問題 | 後果 | 改法 |
|---|---|---|
| `MCTS::iter()` 讀沒初始化的 `State* r` | clang 編出來直接當掉 | 從目前節點開始 |
| 讀自己剛寫出的 netlist 前沒設 ABC 的 `glo_fMapped` | cell 連不到元件庫，STA 失敗 | 每次 `Io_Read` 前設定 |
| `result_dir` 沒給就寫到 `/temp.v` | 沒權限，失敗 | 預設目前資料夾 |
| 座標照節點編號排，ABC 照 netlist 寫出的順序編號 | 每個 cell 拿到別人的座標 | `get_written_netlist_position()` 照寫出順序排 |
| 反相器的座標用 mapped netlist 的編號去查 AIG 的座標表 | 位置錯，大電路會超出範圍 | 用被反相的那個 AIG 節點的座標 |
| DEF 讀取器把「最後一個元件的編號」當元件數 | OpenROAD 照名稱排序，PO 座標全錯 | 取最大編號 |
| 每次評估都重讀 42 MB 的 liberty | 每次約 0.3 秒 | 只讀一次。4 個小電路從 14–19 秒降到 0.6–1.9 秒，延遲和獨立的 ABC `stime` 一致 |

**推測**：作者的環境是 x86 + GCC，前面剛好跑過 `read -m`，元件也剛好照數字排，所以這些問題不會出現。

## 3. 公開版和論文不同的地方

| # | 論文 | 公開版 | 現在（`--flow paper`） |
|---|---|---|---|
| 1 | Alg. 1 第 2、17 行：MCTS 只做最慢的 10% 路徑，其他用 area mapping | 沒有分，所有節點都進 MCTS | 照論文 |
| 2 | Alg. 2：還沒 map 的節點暫時換成 AND2，需要反相時選 NAND2 或 AND2+INV 中快的 | 有寫 `compute_unmapped_matches()`，但沒人呼叫；實際用整個元件庫做 delay DP 補 | 照論文 |
| 3 | Sequential deletion：跟已 map 的節點重疊的候選要刪掉 | 只刪被拿走的那些 | 照論文 |
| 4 | 選定的 supergate 就固定了 | 下一步的 delay DP 和 `repair()` 會把它換掉 | 固定，之後的 mapping 都不動它 |
| 5 | 延遲用 Poracle 座標估的線長算 | 這行（`stime_of_res`）被註解掉，reward 沒有線 | 打開 |
| 6 | 式 1 的 reward，baseline 是平均改善量 | `baseline` 沒設到（區域變數蓋掉成員，永遠是 0），除以 0 再轉 `int`，每次都是 `INT_MIN` | 照式 1（見下面推測 A） |
| 7 | MapUCT 選 Q + R 最大的；式 2 平均、式 3 折扣 0.5 | 多了 PUCT 項（係數 50，蓋過其他項）、折扣 0.4、沒有平均 | 照論文 |
| 8 | 每輪展開一個新狀態、評估、回傳 | 每輪從頭走到底，每步都評估 | 照論文 |
| 9 | D 和 MW 除以 cut 的層數 | `count_level()` 永遠回傳 1 | 真的算層數 |
| 10 | MW、TW 包含到輸出端的距離，TW 除以參考次數 | 只算輸入端，沒有除 | 照 Definition 1 |
| 11 | cell 座標是所蓋節點的重心；map 完更新 | 漏掉不直接碰到 cut 葉子的節點；沒有更新 | 算所有蓋到的節點；每步更新 |

跟論文一致、沒動的：Poracle 用 AND2 擺放、四個排序集合、每個動作拿該集合最前面的 10%。

### 論文沒寫清楚，我們推測的

- **A. reward 的正負號。** 式 1 寫的是 `|D_t − D_{t+1}|`，照字面變慢也會得到獎勵。
  內文說它是 delay *improvement*，所以我們讓變慢的 reward 是負的。
- **B. baseline。** 內文是「從 M0 起的平均延遲減少量」。我們取目前評估過的狀態的 `max(0, D0 − Di)` 平均。
- **C. 「最慢的 10% 路徑」。** 每個 PO 取一條最慢的路徑，照到達時間排序，取前 10%（至少一條）。
- **D. 一個動作拿多少。** Algorithm 1 看起來一次一個，圖 4 說的是複數的 top supergates。我們沿用公開版：
  拿原始候選數的 10%，跟已選的重疊就跳過。
- **E. 用什麼挑最後的 recipe。** Definition 2 說看「最終 netlist」的延遲，並包含所有中間解。
  所以每個評估過的狀態都用 area mapping 補完再量，取最快的；reward 仍用 Algorithm 2 的暫時延遲。
- **F. area mapping 的時序限制。** 先做一輪 delay mapping 得到能達到的延遲，再在這個限制下做 area flow 和 exact area
  （phyLS 既有的做法）。
- **G. 評估次數。** 論文沒寫。預設 100，等於公開版的上限（10 輪 × 10 步）。
- **H. TW 的輸出端除以什麼。** 用 cut 根節點的 fanout 數。

### 還是跟論文不同的

- 有些 cut 不進搜尋。mockturtle 會把函數用不到的輸入從 cut 裡刪掉，剩下的輸入圍不住一塊邏輯，「這個 cell 蓋住哪些節點」
  就沒有定義。論文沒提到這種情況，我們只讓一般的 mapping 用它。log 裡的 `open_cuts` 是數量。
  第一版沒處理，`sin`、`voter` 會一路走到電路輸入而跑不完；現在不搜尋約 1.3 秒和 3.8 秒。
  EPFL 9 個小電路用新舊版各跑一次，輸出的 netlist 完全相同。
- Definition 3 的線延遲含線電阻。作者加進 ABC 的 STA 只算線電容，取 driver 到最遠 fanout 的距離，我們沿用。
- ASAP7 liberty 沒有線的模型。`scripts/add_wire_load.py` 加上 0.166 fF/µm（ORFS 的 ASAP7 設定）。
- 論文輸入是先最佳化過的 AIG，`imap` 不做這一步，給什麼就 map 什麼。

## 確認過的事

EPFL 9 個小電路，種子 1，ASAP7 RVT FF。18 次輸出都通過 ABC `cec`。
延遲是「Poracle 座標 + 線電容」的估計（ps），**不是 route 後的結果**。Route 後的比較在[報告 5](../experiments/docs/5_paper_flow_and_public_code.md)：有搜尋和不搜尋一樣快。

| 電路 | 不搜尋（`-n 0`） | `--flow paper` | 差 | 面積差 |
|---|---:|---:|---:|---:|
| ctrl | 167.5 | 165.8 | −1.0% | −0.7% |
| int2float | 199.9 | 184.6 | −7.6% | +0.2% |
| cavlc | 360.1 | 340.2 | −5.5% | +0.7% |
| router | 433.1 | 407.5 | −5.9% | −6.8% |
| dec | 160.6 | 149.2 | −7.1% | +2.7% |
| i2c | 378.9 | 319.6 | −15.6% | +2.4% |
| priority | 1950.8 | 1943.5 | −0.4% | +0.3% |
| adder | 2624.4 | 2251.9 | −14.2% | +3.7% |
| max | 4002.2 | 4002.2 | 0% | 0% |
| **幾何平均** | | | **−6.5%** | **+0.2%** |

「不搜尋」也是被評估的狀態之一，所以搜尋的估計值不可能比它差。這張表只說明程式照預期運作，不代表 route 後會變快。

**值得注意**：Algorithm 2 的暫時延遲和補完後的延遲相關性不高。其中 6 個電路的 Spearman ρ 是
0.04（router）到 0.64（i2c）。如果用暫時延遲挑 recipe，cavlc、router、priority 會比不搜尋慢 26–44%。
這就是推測 E 的由來；reward 用的還是這個不太準的延遲。
