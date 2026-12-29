V-MAX Reliability Lab 2027｜教學技能獨立健檢報告（Gemini）
審查基準：獨立健檢，唯讀分析，不修改核心功能、不合併 `main`
主倉庫：`https://github.com/beyelin6/vmax-ai-os`（基準 commit：`24e9db38ea5b30598fbf5b28cc77c9445fb62ab5`）
教學技能倉庫：`https://github.com/beyelin6/vmax-teaching-skills`（基準 commit：`745ffac095bd3ce6b2f781b248a5a4f3992b54fe`）
審查日期：2026-12-29
審查視角：臺灣國小教師日常備課與課堂教學實際使用情境
---
執行摘要與自動化測試基線（實際驗證）
兩倉庫的既有自動化驗證腳本皆已於本機實跑通過，說明核心契約與單元邏輯在設計層面具備穩定基礎；然而，從「國小教師真實指令入口 → 跨技能分流 → 跨模型載入 → AI 原生生圖驗收」這條端到端鏈路，存在多處明顯斷點與認知負荷問題。
驗證項目	執行結果	證據狀態
`vmax-ai-os/test.py`（於 repo 根目錄執行）	通過（`OK`, `1.3 OK` ～ `1.9.2 OK`）	實際驗證
`vmax-teaching-skills` `python3 -m unittest discover -s tests -v`	通過（87 tests in 9.889s, `OK`）	實際驗證
`vmax-teaching-skills/scripts/validate_repository.py`	通過（`Repository validation passed`）	實際驗證
`vmax-ai-os/routing.py` 12 句教師短指令實測	僅 1 句（「只檢查國語簡報」）精準命中	實際驗證
`vmax-teaching-skills` 規模盤點	218 個 `.md` 檔，總計 723,652 字元 / 31,648 行	實際驗證
Google Drive / 遠端 API / 原生生圖實跑 E2E	本次健檢未連線外部雲端或執行實際生圖	尚未驗證
> **註記**：`python3 vmax-ai-os/test.py` 若從 repo 外層目錄執行會因相對路徑找不到 `vmax.py` 而失敗；必須在 `vmax-ai-os/` 根目錄執行（實測確認）。
---
問題總覽與優先順序（P0 / P1 / P2）
編號	優先級	維度	問題摘要	狀態
F-01	P0	1 / 3	`vmax-ai-os/routing.py` 硬編碼國語入口為 `vmax-teaching-skills-chatgpt-work`，且缺失預習單、課後短文單、社會、複習歌曲 MV 分流	實際驗證
F-02	P0	6	預設鎖定 AI 原生生圖輸出 PNG，但 `traditional-chinese-font-safety` 僅能檢查程式合成字型，AI 圖中繁體字形／筆畫／注音缺乏機器防線	實際驗證（規則落差）＋推測風險（實圖錯誤率）
F-03	P1	2	`vmax-ai-os` 與 `vmax-teaching-skills` 多處版本與入口命名不一致（VMAX 1.8 vs v1.9.2；各平台 Launcher 1.0 / 1.1 / 2.3）	實際驗證
F-04	P1	2	三套工作流文件並存（`vmax-main-workflow.md`、`chinese-visual-presentation-workflow.md`、`visual-teaching-presentation-workflow.md`），治理層達 22 檔	實際驗證
F-05	P1	5	規格總量達 723,652 字元（31,648 行），跨模型（尤其 Gemini App / ChatGPT / Claude REMOTE）易出現漏讀、截斷與狀態漂移	實際驗證（規模）＋推測風險（模型遵循率）
F-06	P1	3	短指令「繼續這一課」「下一步」「確認」「V-MAX 做這一課」在 `routing.py` 無法正確指向教學主入口或原課階段	實際驗證
F-07	P2	4	教師端「三段式確認」設計合理，但內部仍維護 5 個 VP 階段與大量 SHA-256／回條／快照驗證，對純對話環境教師造成額外摩擦	實際驗證（規則）＋推測風險（操作成本）
F-08	P2	7	VP1→VP2→VP3→VP4 跨階段銜接、LKB Patch、代表頁清單與 Drive 歸檔存在可再自動化的低風險步驟	推測風險（改善機會）
---
七大面向詳細健檢
1. 五類教學任務的技能分流（國語視覺化簡報、預習單、課後短文單、社會簡報、複習歌曲 MV）
實際驗證
國語視覺化簡報：
`vmax-teaching-skills/skills/vmax-teaching-skills/SKILL.md`（第 3、14 行）明確規定預設 `CHINESE_VISUAL_PRESENTATION`。
但 `vmax-ai-os/routing.py`（第 14–15 行）與 `vmax-ai-os/skills/vmax-router/SKILL.md`（第 16 行）將所有包含「國語」的任務一律導向 `vmax-teaching-skills-chatgpt-work`，而非跨平台共用入口 `vmax-teaching-skills`。
預習單：
`vmax-teaching-skills/skills/vmax-teaching-skills/SKILL.md`（第 3 行）與 `skills/prestudy-worksheet/SKILL.md`（第 3、24 行）明定獨立預習單應直接啟動 `prestudy-worksheet`，不啟動整課流程。
但 實測 `routing.py` 輸入「幫我做國語預習單」，結果為 `['vmax-teaching-skills-chatgpt-work']`（錯誤啟動整課國語入口）。
課後短文單：
`vmax-teaching-skills/skills/postlesson-short-writing-worksheet/SKILL.md`（第 1–8 行，v1.4.3）已定義完整獨立技能。
但 實測 `routing.py` 輸入「做一課課後短文單」，結果回退至 `['vmax-router']`（完全未識別）。
社會簡報：
`vmax-ai-os/routing.py`（第 16–17、24–25 行）將「社會」與「簡報」導向 `vmax-social-teaching` 與 `vmax-social-slides`。
經全倉庫掃描，這兩個技能均不存在於 `vmax-ai-os/skills/` 或 `vmax-teaching-skills/skills/`。`vmax-teaching-skills` 中「社會簡報」僅在 `core/governance/visual-teaching-presentation-workflow.md`（第 118、828 行）以舉例出現。
複習歌曲 MV：
經全倉庫掃描 `vmax-teaching-skills`，關鍵字「複習歌」「edu-song」「Suno」「Google Flow」命中數皆為 0。
實測 `routing.py` 輸入「幫我做社會複習歌曲 MV」→ `['vmax-project', 'vmax-social-teaching', '助手', 'vmax-review']`；「製作國語複習歌」→ `['vmax-project', 'vmax-teaching-skills-chatgpt-work', '助手', 'vmax-review']`。因 `routing.py` 第 20 行正規表達式 `has('講義|複習|學習單')` 誤攔截「複習」二字。
最小改善方案
在 `vmax-ai-os/routing.py` 第 14–28 行優先比對具體產物（「預習單」→ `prestudy-worksheet`、「短文單／童詩仿作單」→ `postlesson-short-writing-worksheet`、「複習歌／歌曲 MV」→ 明確標記外部獨立技能 `edu-song-mv-studio`），並將「國語」預設導向平台無關的 `vmax-teaching-skills`（再由 Launcher 決定平台）。
在 `vmax-ai-os/skills/vmax-router/SKILL.md` 第 16 行補上外部技能依賴表，清楚標示社會簡報與複習歌曲 MV 不在 `vmax-teaching-skills` 倉庫內。
---
2. 技能重複、衝突、過度限制與版本不一致
實際驗證
跨倉庫版本不一致：
`vmax-ai-os/CHANGELOG.md`（第 3 行）最新為 v1.9.2，但 `vmax-ai-os/skills/vmax-router/SKILL.md`（第 5 行）仍寫 `# VMAX 1.8 主入口`，`vmax-ai-os/VMAX-CHECK.md`（第 1 行）仍寫 `# V-MAX 1.8 雙人審查`。
`vmax-teaching-skills/VERSION` 為 `0.5.16`，`V-MAX_MANIFEST.md` 為 `3.10.25`，但各平台 Launcher 位置與版本分散：
`launchers/vmax-teaching-skills-antigravity/SKILL.md`（v1.1）
`launchers/vmax-teaching-skills-claude/SKILL.md`（v1.1）
`launchers/vmax-teaching-skills-codex/SKILL.md`（v1.0）
`launchers/vmax-teaching-skills-gemini/SKILL.md`（v1.0）
`chatgpt-work/vmax-teaching-skills/SKILL.md`（v2.3，且位於獨立頂層目錄 `chatgpt-work/`）
三套工作流文件重疊：
`core/governance/vmax-main-workflow.md`（315 行，Main Workflow 3.4，`DETAILED_LESSON` 細分 HOLD 鏈）
`core/governance/chinese-visual-presentation-workflow.md`（206 行，v1.8.0，預設三段式停等 / 5 個 VP 內部階段）
`core/governance/visual-teaching-presentation-workflow.md`（863 行，檔頭 `Version: 1.2`、`Status: REVIEW`，針對 Slides/PPTX 轉圖）
雖然文件內有說明優先順序，但三份檔案同時出現在 `core/governance/`（全目錄共 22 個政策檔），增加檢索與誤套用風險。
規則張力／潛在衝突：
`core/governance/chinese-visual-presentation-workflow.md`（第 13 行）鎖定預設使用 AI 原生生圖繪製 2560×1440 PNG，且嚴禁未經要求改用 HTML/PPTX/Slides；
而 `skills/traditional-chinese-font-safety/SKILL.md`（第 3、43–48 行）針對的是「由程式合成繁體中文學生可見文字」（Python、Pillow、ReportLab 等）。兩者對字形安全的技術驗證手段未對齊。
過度限制：`skills/prestudy-worksheet/SKILL.md`（第 26–32 行）與 `skills/postlesson-short-writing-worksheet/SKILL.md`（第 24–28 行）要求沒有完整 LKB 核准母檔不得憑上傳附件製作。這在「整課嚴謹備課」很安全，但對只想快速出一張預習單或短文單的教師，門檻偏高。
最小改善方案
統一更新 `vmax-ai-os/skills/vmax-router/SKILL.md` 與 `VMAX-CHECK.md` 標題版本至 `1.9.2`。
在 `core/governance/README.md`（或於 `V-MAX_MANIFEST.md` 頂端）加一張 5 行以內的「現行有效工作流狀態表」，明標 `visual-teaching-presentation-workflow.md` 為 `REVIEW / 既有投影片轉圖專用`、`vmax-main-workflow.md` 為 `DETAILED_LESSON 專用`。
為獨立預習單／短文單新增「快速草稿模式」例外條件：教師僅上傳單一課文附件時，可產出明確標記為 `DRAFT_NEEDS_TEACHER_VERIFY` 的初稿，不阻擋教師日常急用。
---
3. 短指令啟動完整工作流程的可靠度
實際驗證（`vmax-ai-os/routing.py` 實測紀錄）
教師短指令	`routing.py` 實際輸出	判定
`做四年級國語第三課簡報`	`快速｜vmax-teaching-skills-chatgpt-work`	入口名稱硬編碼且於 `vmax-ai-os` 缺失
`幫我做國語預習單`	`快速｜vmax-teaching-skills-chatgpt-work`	錯導整課流程，未分流 `prestudy-worksheet`
`做一課課後短文單`	`快速｜vmax-router`	未識別
`做社會三上第一單元簡報`	`深度｜vmax-project → vmax-social-teaching → vmax-social-slides → vmax-review`	目標技能缺失
`幫我做社會複習歌曲 MV`	`深度｜vmax-project → vmax-social-teaching → 助手 → vmax-review`	「複習」被誤配至「助手」，缺 MV 技能
`製作國語複習歌`	`深度｜vmax-project → vmax-teaching-skills-chatgpt-work → 助手 → vmax-review`	錯導整課國語＋「助手」
`繼續這一課`	`快速｜vmax-project`	未同時喚起教學主入口 `vmax-teaching-skills`
`下一步`	`快速｜vmax-router`	未識別（需靠上下文）
`確認`	`快速｜vmax-router`	未識別（需靠上下文）
`只檢查國語簡報`	`快速｜vmax-review`	通過
`做一份三年級數學簡報`	`快速｜bee-slide-layout`	目標技能缺失
`V-MAX 做這一課`	`快速｜vmax-router`	僅回入口，未明示教學預設
最小改善方案
補齊 `routing.py` 短指令詞彙：`預習單`、`短文單`、`童詩`、`複習歌`、`MV`、`繼續這一課`（搭配課次狀態同步導向 `vmax-teaching-skills`）。
若未指定科目但出現「這一課／本課／第 X 課」，應優先檢查是否為國語接續任務而非停在通用 `vmax-router`。
---
4. 三階段確認、代表頁審核、批次製作、自動修正與正式交付
實際驗證
`core/governance/chinese-visual-presentation-workflow.md`（第 31–57、162–184 行）與 `continuous-batch-repair-policy.md`（第 5–84 行）設計了非常嚴謹的治理閉環：
教師端三段式停等（1. 課程內容 → 2. 視覺設計 → 3. 代表頁）大幅優於舊版十餘個小步 HOLD，符合國小教師閱讀與決策習慣。
母子頁一致性（第 170 行要求以 `image_references` 原圖編修解答子頁）與 分冊輸出（主課程＋習作）邏輯清晰。
連續批次與自動修復（`continuous-batch-repair-policy.md` 第 46 行規定同頁同問題最多重試 3 次，且允許修正錯字、遮擋、裁切而不改母稿）具備良好風險控管。
推測風險
帳本與 hash 負擔偏重：`continuous-batch-repair-policy.md` 第 42、70–82 行要求 `qa_asset_sha256`、`asset_sha256`、`manifest_sha256`、`qa_manifest_sha256` 及 `validate_batch_size.py --audit-run / --archive-check`。在沒有本機 Shell / Python 的純對話平台（如一般網頁版 Gemini App / ChatGPT）上，模型無法真正計算 SHA-256，容易產生「形式化填報」或因缺工具停滯。
「代表頁一次審核」可能遇見多頁型重工：第 37 行要求涵蓋所有頁型（封面、課文、提問與解答、形近字、成語）。若某課啟用全部頁型，第三關一次展示張數仍可能偏多；若只挑 1–2 張不滿意，容易連帶影響整批啟動速度。
最小改善方案
明確將 SHA-256 與 `validate_batch_size.py` 歸類為「具備 Python/CLI 環境時強制執行；純對話環境降級為可見檔名／頁碼／張數／版本號核對」，避免模型假造雜湊值。
允許第三關代表頁在「其餘通過、僅單一頁型需修」時，先放行已通過頁型的背景／草稿準備，不必全課凍結等待。
---
5. 跨模型使用時容易被忽略或誤解的規則
實際驗證（結構證據）
`vmax-teaching-skills` 總規模達 218 個 `.md` 檔 / 723,652 字元 / 31,648 行，其中 `core/governance/` 就有 22 個檔案。
Top 5 單檔字數即超過 59,000 字元（`vmax-golden-path-executor/SKILL.md` 13,193、`vmax-education-document-design/SKILL.md` 12,442、`chinese-visual-presentation-workflow.md` 12,298、`vmax-main-workflow.md` 10,814、`V-MAX_MANIFEST.md` 10,592）。
`shared-platform-loading-policy.md`（第 12 行）要求依同一 GitHub SHA 逐檔抓取，並區分 repository 根目錄與技能內 `references/` 相對路徑。
推測風險（跨模型常見失誤）
強制載入回條遺漏或偽填版本：`skills/vmax-teaching-skills/SKILL.md`（第 26 行）要求 5 欄 `V-MAX LOAD` 回條；弱上下文或快取環境下，模型容易漏抓最新版 SHA 或直接從舊對話記憶抄版本號。
「VP1 含候選 ≠ 已核准」混淆：不同模型在收到教師簡短回覆「好」「OK」時，容易將未展示或並列互斥的候選選項誤判為全數核准並直接跨階（`STAGE_LEAP`）。
三套工作流混用：`hold-teacher-interface-policy.md` 內大量保留 `DETAILED_LESSON` 的 `HOLD 1 / HOLD 2 / HOLD 2.5 / HOLD 2.6` 規則，跨模型常在 `CHINESE_VISUAL_PRESENTATION` 模式下錯誤停等舊 HOLD 鏈。
路徑拼接錯誤：`shared-platform-loading-policy.md` 第 12 行已提醒 `references/` 相對路徑陷阱，但無檔案系統工具的平台仍極易拼接出 404 URL。
12 pt 字級與繁中字型規則在 AI 生圖中失效：文字模型雖讀懂「不得低於 12 pt」，但圖像生成模型對 pt 單位沒有物理列印概念，必須轉譯為相對畫布高度百分比或像素基準。
最小改善方案
在 `adapters/` 為每個平台提供一份 1 頁式執行卡（< 1,500 字元），只列該平台最常犯錯的 5 條紅線（載入回條、三段式停等、不跳階、相對路徑規則、無 Python 環境替代驗收）。
將 `chinese-visual-presentation-workflow.md` 中的「12 pt」補充對應的「A4 橫式列印等效比例或像素建議」，讓生圖模型可理解。
---
6. 教材內容、繁體字形、角色一致性及版面品質的驗收機制
實際驗證
優點：
`tests/` 共有 87 個自動化契約測試，完整覆蓋核准狀態轉移、批次鎖定、字群排版（每頁 1–2 組，單組 5 字獨占一頁）、代表頁選擇、直式注音觸發、成語雙軌與 `traditional-chinese-font-safety` 字型檢查。
`chinese-visual-presentation-workflow.md` 第 136–140、168–171 行明定「形近字一字一圖＋情境短語」、罕見部首核對（如「辵部」不可誤寫為「走部」）與母子頁 `image_references` 原圖編修。
缺口：
`traditional-chinese-font-safety/SKILL.md` 的自動化腳本（`check_fonts.py`、`render_font_qa_page.py`、`bootstrap_fonts.py`）僅適用於程式合成文字，無法檢查 AI 原生生圖 PNG 中的 pixel 文字是否出現錯筆畫、簡體混入、缺聲調或部首錯寫。
`continuous-batch-repair-policy.md` 第 23–28 行對角色與道具一致性提供很好的文字比對清單，但缺少可自動化的差異門檻（全靠模型視覺自檢或教師目視）。
尚未驗證事項
未以真實課本 PDF／圖片跑完一整課 `VP1 → VP5` 的實際 AI 生圖成品，因此無法量化現行提示詞下「繁體字形錯誤率」、「直式注音正確率」與「跨 20 頁角色漂移率」。
最小改善方案
針對高風險頁面（課文原文頁、形近字頁、多音字直式注音頁、成語例句頁），在 QA 階段增加一條強制步驟：「對成圖執行 OCR / 逐字讀圖回傳 → 與核准母稿做 diff 比對」，若出現任何單字差異即自動標記 `NEEDS_REPAIR`。
為角色一致性建立「標準三視圖／主視覺參考圖必帶」的檢核欄位，避免僅用文字描述維持跨頁角色。
---
7. 可減少教師人工介入的流程
基於上述分析，以下四項可在不犧牲教師教學主權前提下顯著減少人工來回（目前屬設計層面推測機會，建議以 1–2 課試點實測）：
自動化「分流＋接續」入口：修正 `routing.py` 後，教師輸入「四年級第三課預習單」或「繼續這一課」即可直接對準單一模組與目前進度，省去教師手動指定技能名與貼上模式提示。
「視覺設計包」預設推薦值收斂：在 `chinese-visual-presentation-workflow.md` 第 36 行中，目前 VP2 要給 3–5 組風格候選；日常課次可改為「1 組最佳推薦（預設可一鍵採用）＋ 2 組替代風格」，並同步預備代表角色樣稿，讓教師只需說「照推薦」或改例外。
高風險文字頁半自動校正通道：對生圖一再出錯字（重試達 2 次仍失敗）的形近字／注音頁，允許自動切換至「純無字背景插圖＋ `traditional-chinese-font-safety` 程式疊加核准字型與直式注音」，一次解決死循環並省去教師反覆退件。
純對話環境的輕量交付檢查表：當無 Python/Drive 寫入工具時，由助手自動產出可直接貼入 Drive 的單一整合摘要卡（含頁數、已完成/待補清單、逐字校對疑點），減少教師在多個對話訊息間人工拼裝紀錄。
---
建議最小行動路線（按投資報酬率排序）
立刻可做（低風險）：修正 `vmax-ai-os/routing.py` 的國語／預習單／短文單／複習歌分流與短指令；同步 `vmax-router/SKILL.md` 與 `VMAX-CHECK.md` 版號至 `1.9.2`。
近期補洞（中影響）：在 `vmax-teaching-skills/core/governance/` 頂層補充現行工作流狀態索引（區分 `CHINESE_VISUAL_PRESENTATION` / `DETAILED_LESSON` / `VISUAL_TEACHING_PRESENTATION`），並新增跨模型 1 頁式執行紅線卡。
品質躍升（高影響）：在 `continuous-batch-repair-policy.md` 補上「AI 生圖高風險頁 OCR／讀圖逐字 diff」及「重試 2 次仍錯字時，轉無字圖＋安全字型疊加」的自動退路機制。
後續實測驗證：擇定一課真實國小國語課文與一份社會單元，完整執行端到端壓測，補齊本次未驗證的實際字形錯誤率、注音準確率與跨頁角色一致性數據。
---
證據清單（主要引用檔案）
`vmax-ai-os/routing.py`（第 1–77 行）
`vmax-ai-os/skills/vmax-router/SKILL.md`（第 1–19 行）
`vmax-ai-os/skills/vmax-health/SKILL.md`（第 1–8 行）
`vmax-ai-os/skills/vmax-review/SKILL.md`（第 1–18 行）
`vmax-ai-os/CHANGELOG.md`（第 1–16 行）
`vmax-ai-os/VMAX-CHECK.md`（第 1–11 行）
`vmax-teaching-skills/VERSION`（第 1 行）
`vmax-teaching-skills/V-MAX_MANIFEST.md`（第 1–147 行）
`vmax-teaching-skills/skills/vmax-teaching-skills/SKILL.md`（第 1–58 行）
`vmax-teaching-skills/launchers/vmax-teaching-skills-gemini/SKILL.md`（第 1–20 行）
`vmax-teaching-skills/chatgpt-work/vmax-teaching-skills/SKILL.md`（第 1–20 行）
`vmax-teaching-skills/adapters/gemini.md`（第 1–53 行）
`vmax-teaching-skills/core/governance/shared-platform-loading-policy.md`（第 1–35 行）
`vmax-teaching-skills/core/governance/chinese-visual-presentation-workflow.md`（第 1–206 行）
`vmax-teaching-skills/core/governance/continuous-batch-repair-policy.md`（第 1–84 行）
`vmax-teaching-skills/core/governance/hold-teacher-interface-policy.md`（第 1–306 行）
`vmax-teaching-skills/core/governance/visual-teaching-presentation-workflow.md`（第 1–25、118、828 行）
`vmax-teaching-skills/skills/prestudy-worksheet/SKILL.md`（第 1–90 行）
`vmax-teaching-skills/skills/postlesson-short-writing-worksheet/SKILL.md`（第 1–90 行）
`vmax-teaching-skills/skills/traditional-chinese-font-safety/SKILL.md`（第 1–90 行）
