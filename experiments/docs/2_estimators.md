# 哪種估計最接近 route 後的延遲？拿來挑 netlist 或當 reward 有用嗎？

接續 [1_search.md](1_search.md)。

## 結論

- **mapper 自己的延遲估計幾乎預測不了 route 後的結果**（排名相關 0.18；1 是完全一致，0 是無關）。
- **便宜的估計裡，最準的是 `coord_rsz`**：把 cell 放在 Poracle 座標，修完 buffer 和大小再量延遲（0.47）。
- **但換成它也沒有變快**：拿來挑 netlist 只好 0.2～0.3%，拿來引導 MCTS 是 0.0%。瓶頸是搜尋的動作做不出更好的 netlist，不是分數不準。
- **雜訊**：同一份 netlist 換 placement 種子，延遲的標準差中位數是 0.8%。單一電路差 1～3% 不能當真。

## 哪種 route 前估計器準？（目標第 1 步）

用已經 route 好的 227 份 netlist（小電路 117 份、大電路 110 份，共 18 個電路），比較各種 route 前估計和 route 後 delay（週期 − WNS）的排名相關。
每個電路在不重複的 netlist 間算 Spearman ρ，再取平均。完整表見 [results_est/summary.md](../results_est/summary.md)。

| 估計器 | 做法 | ρ 小 | ρ 大 | ρ 全部 | 照它挑，route 後慢（大電路） | 成本（大電路） |
|---|---|---|---|---|---|---|
| `map` | mapper STA（原始大小，不算線） | 0.19 | 0.17 | 0.18 | 4.0% | 毫秒 |
| `abc_buf` | ABC `buffer -p` 後 STA | 0.24 | 0.41 | 0.32 | 1.7% | 秒 |
| `abc_size` | ABC `buffer; upsize; dnsize` 後 STA | 0.33 | 0.16 | 0.25 | 5.7% | 秒 |
| `fp` | ORFS floorplan 的 repair_timing（不算線） | 0.21 | 0.21 | 0.21 | 3.4% | 秒 |
| `coord_centroid` | Poracle 座標 + 線 RC，原始大小 | 0.26 | 0.45 | 0.35 | 2.9% | 秒 |
| `gp_orig` | **真正的** GP 座標 + 線 RC，原始大小 | 0.19 | 0.24 | 0.21 | 3.6% | — |
| `coord_rsz` | Poracle 座標 + OpenROAD repair_design + repair_timing | 0.40 | **0.55** | **0.47** | **0.9%** | 2 秒～1.5 分 |
| `gp_fast` | 重新做一次 GP（port buffer + timing-driven，不做 routability） | 0.32 | 0.50 | 0.41 | 1.2% | 中位數 38 秒 |
| `gp` | 流程自己的 GP（之後就是 route 這一份） | 0.79 | 0.79 | 0.79 | 0.3% | — |
| `place` | 流程自己的 3_place | 0.75 | 0.77 | 0.76 | 0.6% | — |

發現：

1. **只有座標、不調 cell 大小沒用。** 真正的 GP 座標配原始 cell 大小，ρ 只有 0.21，跟不算線差不多。
2. **只調大小、不算線也沒用。** ABC sizing 是 0.25，floorplan 的 repair_timing 是 0.21。
3. **兩者要一起做。** 先放到某個位置、再依線負載修 buffer 和 cell 大小：Poracle 座標配上 repair 就到 0.47，是不需要真正 placement 的估計器中最好的。
4. **0.79 大部分來自「是同一次 placement」。** 對同一份 netlist 重新做一次 GP（`gp_fast`），只有 0.41。比較兩次 GP 本身：
   - delay 的中位數相差 1.3%，最多約 4%。
   - 兩次 GP 對 netlist 的排名，ρ 平均只有 0.46。

   也就是說，**P&R 本身的雜訊（1～4%）跟各方法之間的差距（1～3%）一樣大**，任何 route 前的估計器大約都只能做到 ρ ≈ 0.45。`coord_rsz` 已經到這個上限了。
5. **對前面結論的影響。** 每份 netlist 只跑一次 P&R 的比較，1～3% 的差距都在雜訊內。我們的「MCTS vs 隨機 1.5%」「搜尋比不搜尋差 1～4%」都屬於這類，論文的比較也是。要下結論，每份 netlist 要用多個 placement seed 跑幾次再平均（ORFS 有 `GPL_RANDOM_SEED`）。

做法：

- `scripts/sta_est.tcl`：OpenROAD 各階段的估計器，包括 fp、gp、rsz、gp_orig、coord_fp、coord_rsz、gp_fast。
- `scripts/est_job.sh`、`scripts/est_all.sh`：把上面的估計器套到每份已 route 的 netlist。
- `scripts/est_abc.py`：ABC 的 buffering 和 sizing 估計器。
- `scripts/est_collect.py`：算 ρ 和 regret，輸出 `results_est/`。
- 限制：
  - sqrt 是約 5000 級深的電路，ABC sizing 會當掉；`coord_rsz` 每份要跑 17 分鐘以上，所以這兩欄 sqrt 缺值。
  - multiplier 和 log2 的 netlist 彼此差異很小（route 後最多差 2.6%～16%），所有估計器在這兩個電路上的 ρ 都偏低。

## 多個 placement seed 重跑 P&R（雜訊有多大、結論還成立嗎）

每份不重複的 netlist 再用 `GPL_RANDOM_SEED` = 2 和 3 各跑一次完整 ORFS，加上原本那次共 3 次。小電路 75 份、大電路 108 份，共多跑 370 次（sin/dp 的兩次 route 沒跑完，不影響比較）。
完整表見 [results_seed/summary.md](../results_seed/summary.md)。

**1. 雜訊**

- 同一份 netlist 換 seed，delay 的變異係數中位數是 0.8%，90 百分位是 2.9%，最大約 10%（bar）。
- 兩個 seed 對 netlist 的排名相關，平均只有 ρ = 0.54。
- 各電路差很多：
  - adder、arbiter、sin、sqrt 約 0.9，因為各份 netlist 之間差距大。
  - ctrl、dec、voter 約 0，因為各份 netlist 差距跟雜訊一樣大。

**2. 方法比較（3 個 seed 平均；括號內是 3 個 seed 各自算出來的範圍）**

| 比較（route 完的 delay） | 小電路 | 大電路 nw | 大電路 w |
|---|---|---|---|
| MCTS vs 隨機選堆 | +0.4%（−0.2～+0.9） | −1.2%（−1.0～−1.5） | −1.6%（−1.3～−1.8） |
| MCTS（照 reward 搜）vs 隨機選堆 | — | −1.1% | −0.1% |
| MCTS vs 不搜尋 | −0.7% | +1.4%（+0.5～+2.0） | +0.9% |
| 隨機選堆 vs 不搜尋 | −1.1% | +2.6%（+1.5～+3.2） | +2.5% |
| 4 堆中最好的一堆 vs 不搜尋 | +0.4% | +3.2% | +4.2% |
| 算線的 reward vs 不算線 | — | MCTS −0.5%，隨機 −0.1% | |

- 9 個電路的 geomean 把雜訊平均掉不少，3 個 seed 各自算出來的方向都一致，所以前面的整體結論成立：
  - 大電路上搜尋 route 後比不搜尋差。
  - MCTS 比隨機選堆好約 1～1.5%，小但穩定，只在大電路上出現。
  - 把線加進 reward 沒差。
- 單一電路的勝負不能看：一次 P&R 的雜訊就有 1～3%。

**3. 估計器對「3 個 seed 平均」的預測力（比較不受雜訊影響的目標）**

| 估計器 | ρ（對單次 route） | ρ（對 3 個 seed 平均） |
|---|---|---|
| mapper STA | 0.18 | 0.16 |
| Poracle 座標 + 線 RC | 0.36 | 0.37 |
| 重新做一次 GP（`gp_fast`） | 0.41 | 0.49 |
| **Poracle 座標 + repair_design + repair_timing（`coord_rsz`）** | 0.49 | **0.54** |
| 流程自己的 GP / place | 0.79 / 0.76 | 0.67 / 0.62 |
| **真的跑一次完整 P&R（預測另外兩個 seed 的平均）** | — | **0.59** |

- 流程自己的 GP 原本 0.79，對 3 個 seed 平均只剩 0.67。原本那麼高，是因為它就是之後被 route 的那一份。
- **`coord_rsz` 達到 0.54，非常接近「真的跑一次完整 P&R」的 0.59。** 成本只要幾秒到 1.5 分鐘，完整 P&R 則要數分鐘到一小時。所以它是目前最值得拿來當 reward 或最後挑 netlist 的估計器。

重跑：`seedjobs.lst` 列出所有工作，用 `scripts/podrun.sh env NUM_CORES=4 bash /work/scripts/seed_all.sh 28` 執行（`scripts/pr_seed.sh`），再用 `python3 scripts/seed_collect.py` 統計。

## 換一個估計器來挑 netlist，route 後會變好嗎？

在大電路上，每次搜尋（隨機選堆和 MCTS 各 3 個種子，reward 不算線）重跑一次，這次保留每一份評估過的 netlist。結果跟之前完全一樣（54/54）。
這些 netlist 加上 DP、DP+repair，去重後共 1,443 份。每份都用兩種分數評估：

- `map`：mapper 的 STA，也就是 PigMap3 現在挑 netlist 用的分數。
- `coord_rsz`：放在 Poracle 座標上，跑 repair_design + repair_timing 後的 STA。

每次搜尋各用兩種分數挑出最好的一份。挑出來的 netlist 各用 3 個 placement seed 跑完整 P&R，取平均。
sqrt 沒做，因為 `coord_rsz` 每份要跑 17 分鐘以上。完整表見 [results_pick/summary.md](../results_pick/summary.md)。

| 比較（route 後，3 個 seed 平均） | geomean | 較好 / 持平 / 較差 | 電路數 |
|---|---|---|---|
| 用 coord_rsz 挑 vs 用 mapper STA 挑 | −0.2% | 3 / 4 / 1 | 8 |
| 用 coord_rsz 挑（不搜尋的 netlist 也可以選）vs 用 mapper STA 挑 | −0.3% | 4 / 1 / 2 | 7 |
| 用 mapper STA 挑 vs 不搜尋 | +1.2% | 2 / 3 / 3 | 8 |
| 不搜尋：用 coord_rsz 在 DP / DP+repair 二選一 vs 用 mapper STA 選 | +0.6% | 0 / 6 / 1 | 7 |

逐個電路看：

- bar、sin、multiplier：用 coord_rsz 挑比較好，快 0.6～2.8%。
- arbiter、square：兩種分數挑到同一份。
- voter、log2：持平。
- mem_ctrl：用 coord_rsz 挑反而慢 3.8%。在 mem_ctrl 上，coord_rsz 預測「DP 比 DP+repair 快」，但 route 後 DP 比較慢（2032 vs 1943 ps）。mem_ctrl 的 netlist route 後全部達到時脈，所以這個電路量到的是沒有修 timing 的 delay。

**結論**：換成目前最好的 route 前估計器來挑 netlist，平均只改善 0.2～0.3%，在雜訊範圍內。8 個電路裡只有 6 個沒變差，這樣的改善也不穩定。原因是：

- `coord_rsz` 的排名相關只有約 0.5，P&R 本身的雜訊也大。
- 同一次搜尋產生的候選，route 後的差距只有幾個百分點。

所以只換「挑哪一份」救不了搜尋：候選本身就不比不搜尋好，估計器也沒準到能穩定挑出贏家。

未完成：

- log2 的 DP netlist 三次 route 都在第一輪就有約 9.5 萬個 DRC 違規，跑了 2 小時以上我停掉了。因此 log2 少了「不搜尋的 netlist 也可以選」和「不搜尋：用 coord_rsz 選」兩欄。
- mem_ctrl/c112 第 3 個 seed 卡在 detailed route，所以這份 netlist 用 2 個 seed 的平均。

做法：

- `RUNS=runs3 KEEP_R=1 VARIANTS=random,mcts_orig REWARDS=nw python3 scripts/run_exp2.py …`
- `scripts/cand_gen.py`：收集候選並去重。
- `scripts/cand_job.sh`、`cand_all.sh`：ORFS 只做 synth，再算 `map` 和 `coord_rsz`。
- `scripts/cand_pick.py jobs|report`：挑 netlist，產生 P&R 工作，最後輸出比較表。
- `scripts/pr_seed.sh`：seed 0 代表 ORFS 預設的 seed。

## 直接拿 coord_rsz 當 MCTS 的 reward（調 cell 大小、插 buffer 後再打分）

上一節是先搜尋，最後才用 `coord_rsz` 挑。這一節改成每次評估就用 `coord_rsz` 當 reward，讓它直接引導搜尋：

- phyLS 新增 `PIGMAP_REWARD_CMD` hook：每評估一份 netlist，就呼叫外部指令，用它印出的 delay 取代 mapper 的 STA。
- `scripts/reward_rsz.py` 會把 netlist 放到 Poracle 座標上，跑 repair_design 和 repair_timing，再做 STA。每份約 15 秒到 1.5 分鐘。
- 搜尋用 `mcts_fixed_c1`（reward 修好、PUCT=1，讓 reward 主導），8 個大電路各跑 3 個種子。
- 每次搜尋挑出的 netlist，用 3 個 placement seed 跑完整 P&R 取平均。之前 route 過的 netlist 直接沿用（用 md5 比對），新的共 30 次 P&R。

完整表見 [results_rsz/summary.md](../results_rsz/summary.md)。下表的數字是新 reward 相對各方法的 route 後 delay，負的代表新 reward 比較快：

| 電路 | vs 不搜尋 | vs 公開版 MCTS | vs 舊 reward（mapper STA） | vs 亂搜 + 用 coord_rsz 挑 |
|---|---|---|---|---|
| bar | −1.3% | −1.7% | +1.2% | +0.2% |
| sin | +4.1% | −1.9% | −1.7% | +0.4% |
| arbiter | +0.7% | 0.0% | −1.5% | −0.7% |
| voter | −1.6% | −0.7% | −0.9% | −0.8% |
| square | −6.8% | +0.3% | +0.1% | −0.5% |
| multiplier | 0.0% | −0.9% | −0.1% | +0.1% |
| log2 | −0.7% | −0.5% | −0.4% | −0.2% |
| mem_ctrl | +14.4% | +6.4% | +9.7% | +1.5% |
| **geomean** | **+0.9%** | **+0.1%** | **+0.8%** | **0.0%** |
| geomean（不含 mem_ctrl） | −0.9% | −0.8% | −0.5% | −0.2% |

在它自己最佳化的分數（`coord_rsz` 估計值）上，新 reward 的 MCTS 也沒有贏過「亂搜，最後用 `coord_rsz` 挑」：

- 4 個電路贏，1 個平手，3 個輸。輸的是 sin、voter、log2，其中 log2 差 2.6%。
- arbiter 和 log2 上，不搜尋的 DP+repair 估計值比所有搜尋結果都好。
- 反過來，log2 的估計值最差，route 後卻是所有方法裡最快的。這又是一次估計和 route 結果對不上。

**結論**：直接用比較準的估計器當 reward，route 後的 delay 跟只在最後用它挑的結果一樣（0.0%），也沒有比不搜尋好。

- 不含 mem_ctrl 時，新 reward 平均快不到 1%，在 P&R 雜訊範圍內（中位數 CV 0.8%）。
- mem_ctrl 上 `coord_rsz` 本來就判斷錯（上一節也是），用它當 reward 就被它帶偏，慢了 10～14%。

原因跟上一節相同，而且更清楚了：

- 這個搜尋空間能做出的 netlist 差異只有 1～3%。每步只是從 4 堆裡選一堆、拿走 10%。
- 每次搜尋只評估 40～100 份 netlist。這個數量下，MCTS 的引導跟亂抽差不多。

所以瓶頸不在「用什麼分數引導」，而在搜尋能做的動作本身產生不出更好的 netlist。

做法：

- `RUNS=runs4 REWARDS=rsz VARIANTS=mcts_fixed_c1 OUT_CSV=runs4_results.csv JOBS=24 python3 scripts/run_exp2.py bar sin arbiter voter square multiplier log2 mem_ctrl`
- `scripts/rsz_post.py jobs`：產生 `rszpick/prjobs.lst`。用 `scripts/pr_seed.sh` 跑 P&R。
- `scripts/rsz_post.py report`：輸出 `results_rsz/summary.md`。
