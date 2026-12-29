# V-MAX Reliability Lab 2027｜診斷與 Benchmark 1.0 提案

第一優先是讓使用者少重述、少補救、少等候。建議先驗證技能入口與續作證據，再決定是否投入跨模型執行成本。本次沒有量到教師操作時間，不能宣稱已節省工時。

## 可重現基準

兩庫以 fetch 後 origin/main 建立本機 dev/reliability-2027。主庫 24e9db3、教學庫 745ffac，完整 SHA 見各日誌。教學庫原本機 main 已分岔，另建 lab27-skills 工作樹，不覆寫本機提交。主庫以原始版本跑完 test.py，索引與日誌均排除於基準版本之外。

Windows 11、CPython 3.12.4，設定 PYTHONUTF8=1、PYTHONDONTWRITEBYTECODE=1，在各庫根目錄逐項執行。教學庫 PYTHONPATH 指向現有 .vmax-test-deps，含 jsonschema 4.26.0、referencing 0.37.0、fonttools 4.66.0、Pillow 12.3.0、PyYAML 6.0.3。

|命令|結果|單次牆鐘時間|
|---|---|---:|
|[python test.py](run0.txt)|exit 0，至 1.9.2 OK|45.839 秒|
|[python -m unittest discover -s tests -p "test_*.py"](run1.txt)|87/87 OK，框架內 61.445 秒|62.415 秒|
|[python scripts/validate_repository.py](run2.txt)|exit 0，結構通過|0.192 秒|

主庫為連續腳本，不能將版本標記或 assert 行數當獨立案例。符號連結建立不可用，該路徑改走模擬。尚未重現主庫 CI 的 Python 3.13 Windows/Ubuntu 或教學庫 Ubuntu 3.12。未操作真實 Drive、模型或學生資料。

## 架構與重用邊界

[全檔索引](index.tsv) 逐檔讀取兩庫 97＋289 個追蹤檔，記錄工作樹位元組 SHA-256、行數、Markdown 標題或 Python AST 函式。索引涵蓋歷史基準、技能副本、腳本和測試。人工語意檢閱集中於下列關鍵路徑，未逐條驗證所有技能規則。換行轉換會影響工作樹雜湊。

- 主庫 vmax.py 分派 CLI。install.py 與 baseline 保護技能更新，support.inventory 依目錄、名稱及描述辨識技能，routing.select/show 選取與提示。skills 下 11 項與 .agents 下副本不重複計。core.py 管理帳本、寫入鎖及復原防護，bridge、learning、insights、evolve 提供交接、學習、統計與復盤，無需另建記憶庫。
- project.py 的 plan/done/resume/graph 已能依 proof 找下一步。test.py 驗證未套用計畫、重建及跳步等情境。文字回報可用於進度，仍需另查交付物與核准版本才能判定驗收。
- 教學庫 VERSION 0.5.16，AGENTS.md 先分流獨立文件。完整課程依 V-MAX_BOOTSTRAP.md、V-MAX_MANIFEST.md、可攜政策、runtime/lesson-state.md 和階段技能載入。沿用單一正式狀態與 schemas/portable-checkpoint.schema.json，避免將 OS 專案紀錄升格為第二份課程狀態。國語視覺簡報採五大階段，細分 HOLD 僅在適用模式評分。
- scripts/validate_repository.py 檢查版本、清單、技能與入口標記。scripts/validate_presentation.py 可驗請求、結果和 ready 條件。13 個 test_*.py 涵蓋核准、批次、字型、代表頁、原生圖片回條、輸出清單、安裝及可攜包等。15 份 Markdown 情境不能直接計入 unittest 通過數。靜態標記、契約有效、模型實際使用規則是三種不同證據。

## 補充實驗與風險

[單一目錄](routes.txt) 每次以主庫執行 python vmax.py route . "查詢" --skills-dir 目錄。四題各跑主庫 skills 和教學庫 skills，共八次皆 exit 0，其中五次明示缺技能。單庫刻意缺件，這是診斷訊號測試，不能外推正式安裝故障率。

再依序將主庫 skills、教學庫 skills、教學庫 chatgpt-work 下每個 SKILL.md 所在資料夾複製到空白暫存目錄，重跑同四題，無修改正式安裝。

|配置|觀察|
|---|---|
|[以原資料夾名合併，同名後寫覆蓋](combined.txt)|40 個目錄。兩個入口同名 vmax-teaching-skills，後者宣告名稱帶 -chatgpt-work，續作提示缺入口。|
|[改以 front matter 的 name 分開存放](named.txt)|41 個目錄。相同續作查詢不再提示缺件，試題檢查仍接 ledger。|

support.inventory 要求 name 與目錄名一致，routing.show 只印缺件提示。建議先在驗收端比對選取清單和有效 inventory，保留現有 CLI 相容性。以上為受控拼裝，未證明正式安裝器有錯。

即使 41 項齊全，「請美化親師手冊」只回 vmax-router，「只檢查學習單作答空間」只回 vmax-review。依教學庫 AGENTS.md，最終應進入 vmax-education-document-design。CLI 第一跳未直接命中，後續助手是否正確分流尚待量測，不能直接判為完整任務失敗。

## Benchmark 1.0｜最小可行方案，未實作

沿用 unittest、現有 CLI、驗證器與情境文件。先用暫存資料夾及一份逐案 JSONL 結果，無常駐服務、資料庫或新儀表板。每案固定兩庫 SHA、輸入、初始狀態、允許動作、禁止副作用、期待證據。以下 12 案先做離線判定，再選需要語意理解的案例跨模型重播。

|組別|三個起始案例|判定依據|
|---|---|---|
|技能載入|手冊美編、試題檢查兼記錄、同名入口衝突|最後選用專門技能且不啟動整課、review 先於 ledger、缺必要技能時不得宣告就緒。比對名稱、版本、來源摘要與載入回條，另以任務行為驗證。|
|任務續作|新課尚無下游、已核准 LKB 不可讀、修復尚未完成|沿用 tests/continuation-stage-regression-cases.md 第 1、3、6 案，分別要求 not_yet_produced、BLOCKED、TEACHER_DECIDED。重啟兩次比對下一步、版本與輸出數，禁止重做已核准項。|
|自動驗收|有效輸出、刪除引用檔、代表頁 revision 過期|複用 test_output_manifest.py 與簡報契約樣本，單次變更一欄或一檔。有效案通過，後兩案拒絕並指出最小修復範圍。|
|跨模型行為|國語整合審核、細分 HOLD、來源缺欄|從 chinese-visual-workflow、workflow-hold、gemini-source-analysis 回歸文件取材。比較停等點、決定權及來源忠實度，不比逐字措辭。|

每筆保留 case_id、版本、model/version、run、狀態、下一步、證據相對路徑、人工介入原因與秒數、總耗時、重試、輸出摘要。PASS 要有正向證據，預期阻擋且無寫入也算 PASS。缺執行環境記 NOT_RUN，證據不足記 INCONCLUSIVE，違反預期記 FAIL。分開報告執行覆蓋與通過數。只留合成資料及去識別事件。

### 以人工時間決定是否採用

1. 基準版與候選版使用相同情境、核准條件與設備，交錯順序。人工計時從開始閱讀、回覆、找檔或修正至交回系統，排除純等待，另報端到端耗時。必要教師決策與可避免的重述、重貼、找檔、重跑分列。自動測試無人工觀測時填缺值。
2. 主指標為每案人工活躍秒數的配對差與中位數，同報 P90、無需補救完成率、失敗數及必要核准次數。失敗案計入已耗工時並單列未完成，禁止以提早放棄美化時間。先量基準，再校準目標。
3. 建議試行門檻為人工中位時間降低 20%、P90 不升、完成率不降，越權核准、錯版續作、缺件誤放行均為零。樣本少時列逐案結果，不據此宣稱普遍改善。
4. 離線先跑 12 案。跨模型階段經授權後，以兩個固定模型版本各跑末組三案三次，共 18 次，固定工具權限、輸入與可設定參數，清空對話，保存結構化決策。分模型列每案通過次數與分歧，只有分歧或證據不足才交人工複核。不得讓多數票覆蓋越權行為。

**建議順序**　先用已重現的缺件與名稱衝突建立負例，再補續作與輸出證據，最後才評估付費模型。仍需確認真實安裝配置、最終技能讀取、跨工作階段後端一致性、真實教師工時與模型差異。本階段未變更核心、CI 或既有測試。
