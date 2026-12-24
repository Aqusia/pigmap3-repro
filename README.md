# pigmap3-repro

把 PigMap3（*A Physically Aware Incremental Mapping Framework with On-the-fly Post-Layout Critical
Path Tracking*，ASP-DAC 2026）公開的程式修到能跑，並且改成照論文寫的方法做。

- 原始程式：[panhomyoung/phyLS](https://github.com/panhomyoung/phyLS) commit `fc47bf1`，MIT License
  （見 [LICENSE](LICENSE)，原 README 在 [README.phyLS.md](README.phyLS.md)）。git 歷史從原作者的 commit 接下來。
- 不是作者的官方版本。論文沒寫清楚的地方是我們推測的，都列在文件裡。
- **改了什麼、為什麼、哪些是推測**：[docs/PIGMAP3_REPAIR.md](docs/PIGMAP3_REPAIR.md)
- 相關論文整理：[docs/RELATED_WORK.md](docs/RELATED_WORK.md)
- 我們做過的實驗在各個 PR。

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

| `imap` 選項 | 意思 | 預設 |
|---|---|---|
| `--flow paper` / `released` | 照論文 / 公開版原本的流程 | `paper` |
| `--critical 0.1` | 交給 MCTS 的最慢路徑比例 | 0.1（論文） |
| `--length 10` | 一個 recipe 最多幾步 | 10（公開版） |
| `--evaluations 100` | 最多評估幾個狀態；0 = 不搜尋 | 100 |
| `--seed 1` | 亂數種子 | 1 |
