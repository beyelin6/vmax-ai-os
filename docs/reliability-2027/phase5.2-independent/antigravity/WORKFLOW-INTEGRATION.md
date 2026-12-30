# 授權、QA、Checkpoint 與批次整合評估（WORKFLOW-INTEGRATION）

## 一、授權、QA 與版本綁定核對

1. **三層防呆機制有效運作**：
   - `visual_precision.py` 強制要求 `operation == "LOCAL_PAGE_PATCH"`、`result == "APPROVED"`、`scope == request` 且 `request_sha256` 完全一致，否則拒絕啟動修補。
   - 成功修補後僅產出 `status: "CANDIDATE"`，其 `qa.json` 固定為 `result: "PENDING"`、`content/visual/teacher: "NOT_RUN"`；`revision.json` 為 `OPEN`；候選 `manifest.json` 該頁 `status` 降為 `BLOCKED` 且清除舊 `teacher_confirmation_ref`。
   - 將該候選 `manifest.json` 直接送交 `vmax.py verify-delivery` 時，確定性遭拒絕，防止候選圖自動冒充正式交付。
2. **重要界線聲明**：本機 JSON 核准紀錄與雜湊比對僅保證**資料完整性與一致性**，**不等於真實教師身分認證或電子簽章**。

## 二、既有 RC1 功能退化檢查

- `test.py`、Phase 4 反向驗收（`adversarial_phase4.py` 6/6）、Benchmark 1.0／1.1／1.2 全數通過，未發現路由退化、三段式確認失效、未完成頁無法接續、自訂技能覆寫或假完成宣告。

## 三、操作成本與教師介入負擔（P1 實務缺口）

- 單頁局部修補實測耗時約 `0.9s–1.04s`（離線確定性合成，不含真實 AI 生圖等待時間）。
- **工作流程缺口（見 `FINDINGS.md` F-01）**：目前 `visual_precision.py` 屬於底層 CLI 工具，需傳入 `box` 像素座標、`mask.png`、`plate.png`、SHA-256 及標準化 JSON 請求與授權檔；在正式課堂流程中，這些技術資料必須由外層 Agent（AI 助手）自動準備與計算，**不可要求教師手動填寫座標、雜湊或遮罩**。
