# PigMap3 原版（只修到能跑）

這個分支是 [panhomyoung/phyLS](https://github.com/panhomyoung/phyLS) commit `fc47bf1` 的程式，**演算法沒有改**，只修了讓它編得過、跑得起來的地方。
要看我們的版本和實驗，請切到 [`main`](https://github.com/Aqusia/pigmap3-repro)。原作者的說明在 [README.phyLS.md](README.phyLS.md)。

## 改了哪些

| 改動 | 為什麼 |
|---|---|
| 補兩個 `#include`，`patches/` 裡兩個 submodule 的小修改 | 新的編譯器編不過 |
| 搜尋一開始讀到沒初始化的指標，改成從目前節點開始 | clang 編出來會直接當掉 |
| reward 除以 0 後轉成整數，明確寫成 x86 的結果（`INT_MIN`） | C++ 沒有規定結果，不同電腦會不一樣 |
| 讀 netlist 前設定 ABC 的 `glo_fMapped` | 不設的話 cell 連不到元件庫，算不出延遲 |
| `result_dir` 預設成目前資料夾 | 原本會寫到 `/temp.v`，沒有權限 |
| DEF 的元件數取最大編號 | 原本取最後一個，OpenROAD 照名稱排序時座標會錯 |
| 元件庫只讀一次 | 只影響速度 |
| 新增 `scripts/`、`examples/` | 準備元件庫、跑一個電路並檢查等價 |

全部的差異：`git diff fc47bf1 original -- src`。

原版跟論文不一樣的地方（例如 reward 永遠是同一個值、延遲沒有算線）**都保留著**，清單在 `main` 的 `docs/PIGMAP3_REPAIR.md`。

## 編譯

需要 cmake 和 C++17 編譯器。

```bash
scripts/setup.sh
```

```bash
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
```

```bash
make -C build -j8 phyLS abc
```

元件庫用 OpenROAD-flow-scripts 的 ASAP7 RVT FF liberty（`flow/platforms/asap7/lib/NLDM`，先解壓縮）：

```bash
scripts/make_lib.sh <liberty 資料夾>
```

## 跑

```bash
scripts/run_imap.sh examples/ctrl.aig examples/ctrl.def runs/ctrl
```

結果是 `runs/ctrl/best.v`，過程在 `runs/ctrl/imap.log`。原版每次用不同的亂數，所以每次結果可能差一點。
