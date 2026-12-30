# 問題分級與最小修正建議（FINDINGS）

本次獨立驗收未發現 **P0 阻斷性工程缺陷**。整理 **0 項 P0、1 項 P1、2 項 P2**，均**不阻擋**進入 Phase 5.3 真實單頁試驗。

| ID | 等級 | 摘要 | 影響與最小修正建議 | 是否阻擋 Phase 5.3 |
|---|---|---|---|---|
| **F-01** | **P1** | `visual_precision.py` 需完整技術參數（像素 `box`、二值 `mask.png`、等大 `plate.png`、SHA-256 與 `scope` JSON） | 屬底層 CLI 正常契約邊界，但若直接暴露給教師會造成極高操作負擔。**最小修正**：Phase 5.3 由上層 Agent 依教師指出的錯字與原圖自動計算座標、裁切遮罩／底圖並產生 JSON，教師僅需確認「修哪個字／讀音／局部預覽」。 | **否**（架構分層可控） |
| **F-02** | **P2** | `benchmarks/reliability/visual_benchmark.py` 執行時要求傳入「尚不存在」的目標資料夾路徑，若無參數會 `IndexError`，若傳入已存在暫存目錄會 `FileExistsError` | 僅影響自動化採集器呼叫便利性。**最小修正**：若未提供參數時自動建立 `tempfile.mkdtemp(prefix='vmax-vp-')`（或文件明確註記）。 | **否** |
| **F-03** | **P2** | `visual_precision.py` 僅鎖定 Windows 本機 `DFKai-SB 5.02` 單一 SHA-256（`KAI`）且無跨平台 Linux 字型白名單 | 屬設計有意保守防線（確保臺灣教育部字形一致），但使 Linux CI 無法直接執行 `visual_benchmark.py`。**最小修正**：維持嚴格白名單；未來若需 Linux CI，可另行審查並註冊合法開源繁中字型（如全字庫正楷體）之獨立 SHA-256，絕不靜默替代。 | **否** |
