# V-MAX Reliability Lab 2027｜Phase 5.2 獨立工程可靠度與局部修補驗收摘要（Antigravity）

- **驗收分支**：`diagnosis/antigravity-visual-2027`
- **實測基準 SHA**：
  - `beyelin6/vmax-ai-os`（`dev/reliability-2027`）：`d1c7d78014f78258c6c06a1098fb63efb73a34b6`（含 Codex 實測 `062ad67` 及後續合成證據提交 `d1c7d78`）
  - `beyelin6/vmax-teaching-skills`（`dev/reliability-2027`）：`f1096936e97de4401d092dd112603f86c7ae63ab`
- **工作樹狀態**：核心程式零修改、未合併 `main`/`dev`、未操作正式 Google Drive、未安裝 Muse。

---

## 一、總體結論（GO / NO-GO）

| 評估項目 | 結論 | 關鍵依據 |
|---|---|---|
| **Phase 5.3 真實單頁試驗（L08 P32）** | **GO（工程就緒）** | 原圖 SHA-256 保持不變、遮罩外 `3,631,104` 像素變動 `0`、VP01–VP15 `15/15` 重現通過、25+ 負面案例全數阻斷、雙次重跑 SHA-256 一致。 |
| **六張代表頁批次處理** | **NO-GO（待單頁實測）** | 須先取得真實 `L08_P32_native.png` 並完成單頁雙重複核後方可啟動。 |
| **全課正式量產交付** | **NO-GO（待代表頁與完整 QA）** | 須通過三段式教師確認、實體 `verify-delivery` 與真實工時量測後方可放行。 |

---

## 二、核心實測指標摘要

- **既有回歸測試**：AI OS `test.py`（`0`）、Phase 4 反向（`6/6`）、教學庫結構與 `unittest`（`87/87`）、Windows 同步（`9/9`）、Benchmark 1.0（`12/12`）、1.1 Codex（`16/16`）、1.1 Antigravity（`12/12`）、1.2（`17/17`）全數通過。
- **Visual Precision Benchmark**：**`15/15` 獨立重現通過**（`raw/visual_benchmark.stdout.jsonl`）。
- **獨立像素與原圖保護**（[`verify_pixel_integrity.py`](verify_pixel_integrity.py)）：
  - 原圖 `synthetic.png` SHA-256 保持不變：`8f5c0f39043e5b3cc68411556576ba8133c9dbf47b3c8fc69da5eceee135f264`。
  - 授權矩形（`288×192`）外 `3,631,104` 像素變動 **`0`**；實際遮罩外變動 **`0`**；遮罩內實際變動 **`482`** 像素；`diff.png` 誤差 **`0`**。
- **負面與流程整合測試**（[`test_phase5_2_adversarial.py`](test_phase5_2_adversarial.py)）：**7/7 測試方法（25+ 子情境）全數通過**。
- **問題統計**：**P0 = 0**、**P1 = 1**（`F-01` 上層 Agent 須代教師準備座標／遮罩／雜湊）、**P2 = 2**（`F-02`、`F-03`），無阻斷項目。
- **BLOCKED / NOT_RUN**：Linux/WSL 環境（`NOT_RUN`）、真實 L08 P32 原生水彩單頁修補（`NOT_RUN`，缺真實單頁 PNG 與無字底圖）、真實模型與教師工時計量（`NOT_RUN`）。

---

## 三、交付文件索引

1. [`README.md`](README.md)（本報告摘要）
2. [`ENVIRONMENT.md`](ENVIRONMENT.md)（系統、套件、字型 SHA-256 與雙庫版本）
3. [`REPRODUCTION.md`](REPRODUCTION.md)（回歸與 VP01–VP15 重現結果）
4. [`PIXEL-INTEGRITY.md`](PIXEL-INTEGRITY.md)（獨立像素與遮罩統計）
5. [`ADVERSARIAL-TESTS.md`](ADVERSARIAL-TESTS.md)（負面測試與安全阻擋）
6. [`WORKFLOW-INTEGRATION.md`](WORKFLOW-INTEGRATION.md)（授權、QA、checkpoint 與批次整合）
7. [`FINDINGS.md`](FINDINGS.md)（問題分級與最小修正建議）
8. [`PHASE5.3-HANDOFF.md`](PHASE5.3-HANDOFF.md)（真實單頁接續條件）
9. [`EVIDENCE.jsonl`](EVIDENCE.jsonl)（結構化測試與證據索引）
10. 測試程式與原始紀錄：[`reproduce_phase5_2.py`](reproduce_phase5_2.py)、[`verify_pixel_integrity.py`](verify_pixel_integrity.py)、[`test_phase5_2_adversarial.py`](test_phase5_2_adversarial.py)、[`raw/`](raw)
