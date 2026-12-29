# 規則精簡與分層載入建議（RULE-OPTIMIZATION）

承接 Gemini 原始獨立診斷報告 `F-01`～`F-08`（見 `docs/reliability-2027/gemini/REPORT.md`）與 Phase 3.1 最新現況（`vmax-ai-os` `f79042f`、`vmax-teaching-skills` `cc83883`），本文件提出**不建立第二套競爭權威規則**的前提下，降低跨模型漏讀與教師操作負擔的精簡藍圖。

---

## 一、現行規模實測基線（實際驗證）

- `vmax-teaching-skills`（基準盤點）：**218 個 `.md` 檔，總計 723,652 字元 / 31,648 行**。
- `core/governance/`：**22 個獨立政策檔**，合計逾 10.5 萬字元。
- Top 5 單檔字數超過 **59,000 字元**（`vmax-golden-path-executor/SKILL.md` 13,193、`vmax-education-document-design/SKILL.md` 12,442、`chinese-visual-presentation-workflow.md` 12,298、`vmax-main-workflow.md` 10,814、`V-MAX_MANIFEST.md` 10,592）。

---

## 二、規則五層分級（對應 F-01～F-08）

| 分層 | 放置／載入原則 | 建議歸類之規則（對應診斷） |
| :--- | :--- | :--- |
| **1. 全平台共用核心紅線**<br>（每次任務必載，壓縮至 1 頁） | 精簡為平台執行卡（< 1,500 字元），確保任何模型不會漏讀 | 來源忠實不編造、不未經授權跳階（G5）、不宣稱完成無實檔（G6）、不擅改輸出媒介（G7）、預設三段式停等、繁中臺灣用語。（解 **F-05**） |
| **2. 任務條件載入**<br>（僅特定教材才讀） | 依路由結果按需載入，絕不預載無關工作流 | • 國語簡報才載 `chinese-visual-presentation-workflow.md`<br>• 預習單才載 `prestudy-worksheet/SKILL.md`<br>• 短文單才載 `postlesson-short-writing-worksheet/SKILL.md`<br>• 既有投影片轉圖才載 `visual-teaching-presentation-workflow.md`（解 **F-04**） |
| **3. 程式自動驗證**<br>（交給腳本，不佔用模型記憶） | 有 Python/CLI 環境時由驗證器執行，只回傳 pass/fail 與錯誤碼 | 路由分流與缺件檢查（**F-01、F-06**）、版號對齊（**F-03**）、字型與注音 glyph 檢查、JSON Schema 驗證、SHA-256 與檔案存在性核對（Phase 4 REL-005/006）、批次大小檢查（解 **F-07**） |
| **4. 模型視覺判斷**<br>（交給多模態 AI 讀圖） | 在代表頁與批次 QA 階段針對實際成品執行 | 構圖美感、留白動線、螢光筆貼合度、插圖是否對應成語例句、角色服裝/道具跨頁一致性、文字是否遮擋裁切。（補 **F-02**） |
| **5. 必須保留給教師決策**<br>（不可自動化取代） | 集中在三段式審核卡與高風險抽查清單 | 教學目標與活動取捨（VP1）、風格與角色審美確認（VP2/3/4）、代表頁整組核准（VP5）、罕見部首／細微繁體筆畫／直式注音最終抽查（**F-02**）、是否覆蓋核准原稿。 |

---

## 三、重複規則合併與主流程外移清單

| 類別 | 具體標的 | 建議動作 | 效益 |
| :--- | :--- | :--- | :--- |
| **重複規則合併** | `vmax-ai-os/skills/vmax-router/SKILL.md` 與 `VMAX-CHECK.md` 標題版號 | 統一與 `CHANGELOG.md`（`v1.9.2`）或機器可讀 `VERSION` 檔對齊（**F-03**） | 消除跨檔版號誤判 |
| **重複規則合併** | 多個平台 Launcher 分散於 `launchers/` 與 `chatgpt-work/` | 維持單一共用載入契約，僅在入口保留平台識別與 SHA 讀取指令 | 減少版本分裂 |
| **移出主流程** | `vmax-main-workflow.md`（`DETAILED_LESSON` 舊式細分 HOLD 鏈） | 明確標示為「非預設／細分模式專用」，從國語簡報主啟動路徑移出（**F-04**） | 防止模型誤停 10 個小 HOLD |
| **移出主流程** | `visual-teaching-presentation-workflow.md`（863 行，`Status: REVIEW`） | 移出日常新課路徑，僅於「既有 Slides/PPTX 轉圖」觸發時讀取 | 降低無關規則干擾 |
| **純對話降級規則** | `continuous-batch-repair-policy.md` 中要求 SHA-256 與 `validate_batch_size.py` 的條文 | 改標「CLI 環境強制；純對話環境降級為檔名／頁碼／張數／版本核對」（**F-07**） | 消除模型假造 hash 風險 |
| **快速草稿例外** | `prestudy-worksheet` / `postlesson-short-writing-worksheet` 強制完整 LKB 閘門 | 允許教師只上傳單一課文時產出 `DRAFT_NEEDS_TEACHER_VERIFY` 初稿（**F-08**） | 降低單張急用學習單門檻 |

---

## 四、精簡前後規則量與載入量估算

> 以下「估算」係以目前實測字元數（`vmax-teaching-skills` 723,652 字元）推估單一國語視覺簡報任務在 **按需載入** 下的上下文消耗，並非實際 Token 計費帳單（實際值依各模型 Tokenizer 而異）。

| 載入情境 | 現行模式（易誤載多份治理與舊流程） | 精簡分層後（核心執行卡＋按需載入） | 預估降幅 |
| :--- | :--- | :--- | :---: |
| **啟動＋路由（VP0）** | 讀入口＋Manifest＋Bootstrap＋多份治理檔（約 **35,000–55,000 字元**） | 1 頁執行紅線卡＋路由結果＋精簡 Manifest 摘要（約 **4,000–6,000 字元**） | **約 85%↓** |
| **單張獨立預習單／短文單** | 若誤啟整課流程＋多份治理政策（約 **40,000–60,000 字元**） | 執行卡＋單一學習單 SKILL＋版型參考（約 **12,000–16,000 字元**） | **約 70%↓** |
| **國語簡報全課執行（VP1–VP5 合計）** | 容易重複載入 3 套工作流與舊 HOLD 規範（約 **80,000–120,000 字元**） | 僅載入 `chinese-visual-presentation-workflow.md`＋該階段必要參考（約 **35,000–50,000 字元**） | **約 55%↓** |
| **純檢查／驗收** | 若未區隔製作規範（約 **30,000+ 字元**） | 只載入 `QUALITY-RUBRIC` 對應檢查項與目標產物（約 **8,000–12,000 字元**） | **約 65%↓** |
