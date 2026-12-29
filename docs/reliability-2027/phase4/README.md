# Phase 4｜成果驗收、任務續作與精準分流

測試版 AI OS `7a827d47d15c31aeae8c23c1f78876b5dbaa86d3`，教學技能 `8a854c298a93e61f046c35c757606eda2c37c52a`。均在 dev/reliability-2027。後續證據提交只變更本目錄。

[Gemini F01–F08、執行卡及 Phase 5 規格](gemini.md) · [12 句逐項比較](prompts.md) · [最終執行清單](run/manifest.json) · [原始測試輸出](run)

## 改善前後

新增 [Benchmark 1.2](../../../benchmarks/reliability/benchmark_1_2.py) 先在 AI OS f79042f、教學 cc83883 跑出 [1/17](before.jsonl)，退出 1。當時只有 G3 跨平台通過。D1–5、R1–7 包含尚不存在的命令或參數，不能解讀為 12 次真實教材事故。E1 查詢受鎖、E2 版本查詢、G1–2 產物與上下文分流未過。[錯誤流](before.stderr.txt) 及 [另一組 Phase 3.1 初測](parallel-before.txt) 保留失敗訊息，統一 UTF-8、換行及行尾空白，隱去使用者家目錄。初測使用未提交的新增測試，當時沒有採集完整工作樹快照。每筆保留實際 runner 雜湊及兩庫 SHA。

首輪實作 dad2bdf 通過原 17 組，另加 R5 循環祖先及 R7 新教材直接渲染兩個子案例，均[重現錯誤放行](edge-red.txt)。修正後以擴充斷言複驗 [17/17](run/v12.stdout.jsonl)。因此前後測組數相同，測試檔雜湊不同。G1 依本輪嚴格條件從 2/12 到 12/12，含 4 次可分流、4 次正確指明缺件及 4 次要求任務狀態。未將缺件算作可執行。

|離線驗收|結果|
|---|---|
|AI OS test.py 與教學結構檢查|均退出 0|
|教學 unittest、Windows 暫存同步|87/87、9/9|
|Antigravity、Phase 3、路由|7/7、8/8、7/7|
|Phase 3.1 兩組|7/7、4/4|
|Benchmark 1.0、1.1、另版 1.1、1.2|12/12、16/16、12/12、17/17|

兩版 1.1 有重疊，不加總。1.0、1.1 與舊基準未改。另版 Phase 3.1 的客製測試補驗未知摘要會被擋，再明示允許該摘要，保留原有成功斷言。唯讀查詢負例故意觸發 index 鎖訊息，見 v12.stderr.txt。Windows 本機核心測試無法建立實體符號連結，使用原測試的模擬分支。[AI OS CI](ci-os.json) 與 [教學 CI](ci-teaching.json) 的 Windows、Ubuntu 工作皆成功，兩邊依各自 workflow 執行，本機另跑完整 13 組。

## 使用與影響

- REL-005。設定 VMAX_TEACHING_ROOT 指向上述可信教學 checkout，安裝 requirements-phase4.txt 與教學 requirements-dev.txt。執行 `python vmax.py verify-delivery ROOT manifest.json`。依教學 output-manifest schema，正式驗收另要求 sha256。逐項讀取非空 PNG、PDF、PPTX，解析格式並比對來源腳本、SHA-256。QA 與教師回條 JSON 均須包含 lesson_id、output_id、version、slide_script_version、asset_ref、asset_sha256，result 分別為 PASS、APPROVED。全部通過且 manifest 已核准及確認才回 VERIFIED。一般進度及 HANDOFF_READY 不能代替驗收。只接受根目錄內安全相對路徑。雲端、外部及未知引用無法回讀時不算成功。
- REL-006。使用 `python vmax.py resume ROOT L1 --checkpoint history`，或指定單一 cp.json。plan 可繫結引用，之後按原專案 resume。單課歷史依 previous_revision 選唯一最新節點。衝突、未同步或損壞時停下，避免倒退到已失效授權。沿用 portable-checkpoint、hold-event 及教學 audit_run。核准事件核對課程、修訂、artifact_ref、sha256、APPROVED 與批次 authorized_page_ids。重製另驗 operation。已驗頁保留，缺損頁列 repair，待回收工作不重排。COMPLETE 限授權頁，不是正式交付。未綁定的舊專案保留既有進度查詢。新教材嚴格路徑只接受 SOURCE 0 至 STEP 1，其他起始慣例須先對應。
- REL-007。使用 `python vmax.py route ROOT "確認" --checkpoint cp.json --strict` 核對現況，不授予整批核准。具體產物先於通用教學。G2 另驗作文、高中筆記、教育文件、字群比較、續作、局部修改及複合任務。自動化須使用 --strict，互動模式仍可提示選配技能。
- REL-008。search 直接讀既有筆記，不建立索引或取得寫鎖，代價是每次掃描。index 保留寫鎖。version 區分工具 1.9.2 與教學套件，Manifest 和平台入口各自編版。保留路由器 v1.8 基準。教學同步使用 .NET 摘要；舊管理資料只有名稱時，僅在單檔與官方內容逐位元相符時認領，未知客製不自動覆寫。未對正式環境升級。

## 複驗與限制

在乾淨副本設定上述路徑、Python UTF-8、PowerShell 7，執行 `python benchmarks/reliability/capture4.py ../new-run`。清單含時間、依賴、命令、執行檔雜湊、兩庫前後狀態及退出碼。輸出統一 LF，空流僅記長度及摘要。執行 `python docs/reliability-2027/phase4/verify_remote.py` 重新從 GitHub 抓取分支，驗證證據及程式版本，分支後續若變動程式會拒絕比對。

合成測試使用暫存課程、實體測試檔及本機回條。驗證器不驗證簽署人身分，也不能辨識內容錯誤或證明外部同步。續作僅回傳可執行清單，不排程生圖。未呼叫真實模型、正式 Drive、Muse 或教師資料。未測教師工時、實際模型遵循率與雲端交付。
