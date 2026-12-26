# 實驗目錄

每份報告先寫結論，後面才是做法和完整的表。第一次看建議順序：[5](docs/5_paper_flow_and_public_code.md) →
[7](docs/7_textbook_and_sizing.md) → [8](docs/8_vs_yosys.md)。1～4 是得到這些結論之前的過程。

| 報告 | 問題 | 主要程式（`scripts/`） | 數據 |
|---|---|---|---|
| [1 搜尋](docs/1_search.md) | MCTS 比隨機、比不搜尋好嗎？ | `run_exp*.py`、`analyze*.py`、`pr_gen*.py`、`pr_collect*.py` | [results](results)、[results2](results2)、[postroute](postroute)、[postroute2](postroute2) |
| [2 估計](docs/2_estimators.md) | 不繞線，怎麼估延遲最準？ | `est_*.py`、`cand_*`、`seed_collect.py`、`reward_rsz.py`、`rsz_post.py` | [results_est](results_est)、[results_seed](results_seed)、[results_pick](results_pick)、[results_rsz](results_rsz) |
| [3 結構和大小](docs/3_structure_sizing.md) | 換電路結構、先調 cell 大小有用嗎？ | `s0_*` ～ `s8_*` | results_s0 ～ [results_s7](results_s7) |
| [4 改寫指令](docs/4_recipes.md) | 哪種 ABC 指令最好？要搜尋嗎？ | `s9_*`、`s10_*`、`s11_*` | [results_s9](results_s9)、[results_s10](results_s10)、[results_s11](results_s11) |
| [5 照論文、公開程式](docs/5_paper_flow_and_public_code.md) | 照論文做的 PigMap3，跟 CRISTAL、LevelSyn、ABC 比呢？ | `s20_compare.py`、`run_cristal.sh` | [results_s20](results_s20) |
| [6 其他表示法](docs/6_other_representations.md) | XAG、MIG 等表示法有用嗎？搜尋時混著用呢？ | `s21_represent.py`、`s21_choices.py`、`s22_mixed_search.py`、`s23_route.py` | [results_s21](results_s21)、[results_s22](results_s22) |
| [7 教科書架構](docs/7_textbook_and_sizing.md) | 算術電路換成教科書架構、換調大小的參數呢？ | `s24_arith.py`、`s25_sizing.py`、`s26_route.py`、`s27_variants.py` | [results_s24](results_s24) ～ [results_s27](results_s27) |
| [8 Yosys](docs/8_vs_yosys.md) | 跟 Yosys 直接從 RTL 合成比呢？ | `s28_yosys.py` | [results_s28](results_s28) |
| [9 全加器](docs/9_full_adder_trees.md) | 加法樹和最後的加法器還能再快嗎？ | `s29_fulladder.py`、`s30_adder_arrival.py` | [results_s29](results_s29) |
| [10 公開程式](docs/10_public_code_routed.md) | E-morphic、CRISTAL、CPA-Remap、PigMap2 和 PigMap3 的網表，在我們的流程裡比較快嗎？ | `s31_public_code.py`（只重算表格） | [results_s31](results_s31) |

其他資料夾：`bench/` 是 9 個小電路和 Poracle 座標，`rtl/` 是報告 8 的 Verilog，`src/` 是報告 6 的改寫工具。
`phyLS`、`lib` 是連結，指到 repo 最上層和 `lib_asap7/`（要先照[首頁](../README.md#元件庫)產生，不然是斷的）。

## 名詞

| 名詞 | 意思 |
|---|---|
| route 後 / post-route | 用 OpenROAD-flow-scripts 擺放、繞線完的延遲。沒寫的話，數字只是估計 |
| 估計 | 只跑 ABC 的時序分析，沒有擺放。大多不含線延遲 |
| `dch; map` | ABC 做 mapping 的標準指令，常拿來當基準 |
| 固定 8 步 | 四種改結構的 ABC 指令做兩輪，不搜尋。完整指令在[報告 4](docs/4_recipes.md) |
| 調大小 | mapping 後用 ABC `buffer; upsize; dnsize` 插 buffer、換 cell 大小 |
| Poracle | 論文的方法：把每個 AIG 節點當成 AND2 先擺一次，拿來估座標 |
| 種子 0、2、3 | 擺放用的亂數種子。沒註明的 route 後數字都是這三個的平均 |
| cec | ABC 的等價檢查，證明改完的電路功能沒變 |

## 重跑

1. 照[首頁](../README.md#編譯)編譯，並產生 `lib_asap7/`。
2. 報告 6 之後要多編一個工具：`experiments/src/build.sh`。
3. 報告 8 需要 Yosys（用的是 0.68）。
4. 擺放、繞線用 podman 跑 OpenROAD-flow-scripts 的公開 image，版本寫在 [podrun.sh](scripts/podrun.sh)。
5. 指令在每份報告最後，或程式開頭的說明。

大電路的繞線一次可能要幾小時。中間檔有好幾 GB，沒有放進 repo，這裡只留整理過的表。
