# V-MAX Reliability Lab 2027｜Phase 5 前置作業：教材品質驗收與真實任務測試設計

- **文件定位**：V-MAX Teaching Quality Benchmark 1.0 設計套件（僅作驗收與測試前置規範，**不建立**與現行正式技能競爭的權威規則）
- **核心目標**：不是讓教師學會更多提示詞，而是在維持教材品質與教學主權的前提下，透過可重複、可比較、可量化的驗收機制，**真正減少教師的備課、檢查、退件與重工時間**。
- **基準分支與版本（實際驗證）**：
  - `vmax-ai-os`：`dev/reliability-2027` @ `f79042f`（含 Phase 3.1 收尾 `abd7962` 及 Gemini 原始診斷報告 `28fb561`）
  - `vmax-teaching-skills`：`dev/reliability-2027` @ `cc83883`（含 Phase 3.1 Windows 同步完整性升級 `0e9fb45`）
  - Phase 4 狀態：檢視時遠端 `dev/reliability-2027` 已有 `docs/reliability-2027/phase3/REL-005_to_008_specs.md` 規格書，**尚未**看到 Phase 4 核心實作提交。

---

## 一、交付文件導覽

| 檔案 | 內容摘要 |
| :--- | :--- |
| [QUALITY-RUBRIC.md](QUALITY-RUBRIC.md) | 百分制教材品質評分標準、權重合理性評估與調整建議、7 項不可抵銷重大缺陷（Zero-Tolerance Gates） |
| [TEST-CASES.md](TEST-CASES.md) | **V-MAX Teaching Quality Benchmark 1.0**：七類教材 × 4 種情境（共 28 個標準測試案例），含 3 個優先真實教材測試方案（A/B/C） |
| [VISUAL-QA.md](VISUAL-QA.md) | 11 類高風險頁面專門驗收流程、五種檢查手段能力比較表（AI 視覺／OCR／逐字比對／精確文字層／教師抽查） |
| [REPAIR-POLICY.md](REPAIR-POLICY.md) | 7 類錯誤自動修復決策樹，維持 AI 原生圖像美感與自由排版，嚴禁擅自改為傳統 PPT |
| [CROSS-MODEL-TEST.md](CROSS-MODEL-TEST.md) | ChatGPT、Gemini、Codex、Antigravity 公平測試基準、依實際工具能力分組規則與 9 項紀錄欄位 |
| [RULE-OPTIMIZATION.md](RULE-OPTIMIZATION.md) | 承接 Gemini 原始診斷 `F-01`～`F-08` 的五層規則分級、合併／外移建議及精簡前後載入量估算 |
| [METRICS.md](METRICS.md) | 教師工時（活躍操作秒數）、首次通過率、重大錯誤攔截率、無證據完成宣告次數之定義與 JSONL 紀錄格式 |

---

## 二、狀態區分總表（實際驗證 / 設計建議 / 尚未驗證）

| 類別 | 項目 |
| :--- | :--- |
| **實際驗證** | 1. `vmax-ai-os` `dev/reliability-2027`（`f79042f`）已完成 Phase 3.1：`routing.py` 已支援 `entry_for()`、`intent()`、`NoAuthorization`、`Ambiguous`；Benchmark 1.0 為 `12/12`、Benchmark 1.1 為 `16/16`。<br>2. `vmax-teaching-skills` `dev/reliability-2027`（`cc83883`）87/87 契約測試通過，但預設仍鎖定 AI 原生生圖 PNG，且 `traditional-chinese-font-safety` 僅適用程式合成文字。<br>3. Gemini 原始診斷 `F-01`～`F-08` 已合併於 `docs/reliability-2027/gemini/REPORT.md`。<br>4. `vmax-teaching-skills` 中「複習歌／Suno／Google Flow」相關檔案為 **0**；`vmax-social-teaching`／`vmax-social-slides` 亦未在兩庫內實作。<br>5. 檢視時 `dev/reliability-2027` 尚無 Phase 4 實作提交。 |
| **設計建議** | 1. 本目錄 8 份文件定義之 **Teaching Quality Benchmark 1.0**（七類 28 案、百分制權重微調建議、7 項重大缺陷阻斷、11 類高風險頁 QA 流程、自動修復決策樹、跨模型能力分組、規則精簡估算）。<br>2. 優先以真實教材執行 A（國小國語一課完整簡報）、B（同課預習單＋課後短文單）、C（社會一單元複習歌＋動畫 MV）三組代表性測試。 |
| **尚未驗證** | 1. 尚未取得正式授權的真實課本 PDF／圖片跑完 A/B/C 三組端到端實測。<br>2. 尚未量測各平台（ChatGPT / Gemini / Codex / Antigravity）在實際生圖任務下的**首次通過率**、**繁體字形／直式注音錯誤率**與**跨頁角色漂移率**。<br>3. 尚未取得真實教師操作計時（活躍秒數），**不宣稱**已節省任何工時。<br>4. 尚未將本分支推送至尚未完成憑證授權的遠端 GitHub（詳見執行說明）。 |

---

## 三、執行原則與邊界聲明

- **不修改** `vmax-ai-os` 或 `vmax-teaching-skills` 任何核心程式與現行正式技能。
- **不合併** `main`，**不覆蓋** Codex 正在規劃／執行的 Phase 4（REL-005～008）。
- **不操作**正式 Google Drive，**不安裝** Muse。
- **不虛構**任何課文全文、學生資料或未實測的 Benchmark 分數。
- **不建立**與現行正式技能互相競爭的第二套權威規則；所有門檻與指標皆為 Phase 5 驗收與後續最小修訂的依據。
