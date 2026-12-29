# Phase 3｜核心可靠度修正與驗收

教師現在可以在同一次指令中指定「只檢查簡報，同時製作學習單」。後者保留製作，前者不進入簡報製作。平台不明或技能缺件時，自動化可以在執行前辨認問題。同步前先辨識使用者自訂內容，避免以同名來源直接覆蓋。

## 最終整合驗收

本輪進行期間同一開發分支另收到 [主庫 d3dbfab](parallel-report.md) 與 [教學庫 2b95647](https://github.com/beyelin6/vmax-teaching-skills/commit/2b95647) 兩份平行提交。以正常 Git 合併保留雙方歷史、原始報告、差異與測試。以下結果取代各先前報告的驗收結論。沒有合併 main。

最終程式組合為 [AI OS 2659772](https://github.com/beyelin6/vmax-ai-os/commit/2659772f30d1eb4421aaf1f7b914903134a285e2) 和 [Teaching Skills 99ca489](https://github.com/beyelin6/vmax-teaching-skills/commit/99ca489361fd1b101424f97f1a21787fcc97f7d1)。在這兩個提交之後只補交主庫報告與測試紀錄。下方 engineering/ 是整合前資料，integrated/ 是整合後資料，以 final 命名者是同組的最後複測。

|範圍|最終結果|
|---|---|
|REL-001／002 離線路由與計畫|[核心通過](integrated/core.txt)、[Antigravity 7/7](integrated/ag.txt)、[新增 7/7](integrated/os-regression.txt)、[平行分支 8/8](integrated/parallel-final.txt)。兩個原預期失敗案例均為正式斷言。|
|REL-003 本機原文與版本|[兩種 JSON 輸出共 8 筆](integrated/strict.jsonl) 實測四種退出狀態。另由上述測試驗證空正文、重複別名及移走後復原。|
|REL-004 Windows 隔離同步|[6/6](integrated/sync-final.txt)，包含預覽、明示備份覆蓋、未管理與本機修改保護、名稱衝突、既有備份和完整來源清單。|
|教學庫與封裝|[87/87](integrated/teaching.txt)，[結構通過](integrated/structure.txt)。初次提交後同步測試成為 scripts/ 下的追蹤檔，造成 [191 > 190，4 個錯誤](integrated/packaging-failure.txt)。移至 [tests/sync_isolated.py](https://github.com/beyelin6/vmax-teaching-skills/blob/99ca489/tests/sync_isolated.py) 單獨執行，沒有增加檔案上限或移除驗收。|
|合成驗收與對照|[Benchmark 12/12](integrated/final-benchmark.jsonl) 與 [複測 12/12](integrated/final-repeat.jsonl) 逐案合計 8.703、8.875 秒，排除計時欄位後相同。另有 [19 筆獨立觀測](integrated/independent.jsonl)。測試時間無法代表教師工時。|
|真實模型及正式環境|NOT_RUN。未安裝 Muse、未操作教師資料或正式 Drive，未做實際模型、付費平台及正式安裝測試。|

### 合併後介面與風險

- 保留平行分支的 health --strict，遇名稱不符、欄位缺漏或重複等問題回傳非零。route --json 沿用 OK、MISSING_REQUIRED、AMBIGUOUS_ENTRY 與 verification 欄位。route --strict 使用下列 READY、MISSING、AMBIGUOUS，兩者都保留 evidence 與相同退出碼。歧義一律 exit 3，舊介面依賴 2 的呼叫端應更新。plan 遇歧義拒絕寫入，沒有採用第一個候選。
- verification.version_ok 在未釘選時可對主庫內建技能做換行正規化後的內容比對。外部入口缺乏可信對照時為 null。需要確定特定版本時應明設 --require-version。僅讀取本機正文不表示模型已使用。
- [最終同步腳本](https://github.com/beyelin6/vmax-teaching-skills/blob/99ca489/scripts/sync_codex_skills.ps1) 保留 -DryRun 的 skipped_custom。實際同步遇未納管或已修改項目預設整批停止，與平行版直接跳過並成功不同。只有操作者明確使用 -Force 才會將自訂目錄移至技能根目錄外的唯一 .saved- 備份後替換，原有 .previous 不會被覆蓋。這條路徑只在暫存測試目錄驗證。日常同步不應預設使用 -Force。
- [平行分支後續規格](REL-005_to_008_specs.md) 與 [整合驗收規格](phase4-spec.md) 同時保留。REL-005 至 REL-008 尚未全面實作。

## 首輪變更與來源

**整合前範圍**　主庫 f42a379 → [620a862](https://github.com/beyelin6/vmax-ai-os/commit/620a862454cdf8f6c1ce269b1e9bd550389fc811)，教學庫 745ffac → [f56ba37](https://github.com/beyelin6/vmax-teaching-skills/commit/f56ba37c431060a7dae51ae1815a0b06f4f4228d)。兩庫均為 dev/reliability-2027。原 [第一階段](../README.md)、[Benchmark 1.0 基準](../phase2/README.md)、[初版 Phase 3](initial-report.md) 及同層歷史數據保留。本輪證據均置於 engineering/。

已核對 [獨立診斷 bc39a52](https://github.com/beyelin6/vmax-ai-os/tree/bc39a52/docs/reliability-2027/independent) 和 [Antigravity df2db45](https://github.com/beyelin6/vmax-ai-os/tree/df2db45/docs/reliability-2027/antigravity)，同步時未發現 diagnosis/gemini-2027。原始診斷分支未改。整合副本及失敗紀錄遮蔽本機使用者家目錄，Antigravity 測試移除兩個 expectedFailure，修正非 Windows 分支提前匯入 msvcrt 的問題，保留原斷言。

## 整合前的驗收結果

Windows 11，CPython 3.12.4、PowerShell 7、Git、robocopy。先在未改核心的工作樹建立失敗測試，再修正與複測。子案例與上層方法分開計數。

|類別|改善前|改善後與原始紀錄|
|---|---|---|
|離線 CLI 核心|[既有腳本通過](os.txt)|[1.9.2 OK，exit 0](engineering/core.txt)，連結建立受限，沿用模擬分支|
|離線 Antigravity|[解除預期失敗後 5/7](engineering/red-ag.txt)|[7/7](engineering/ag.txt)，含鎖、並行 done、個資、交接、路由|
|離線新增 CLI|[首批 5 個方法有失敗](engineering/red-os.txt)，[補測 2 個方法也有失敗](engineering/red-extra.txt)|[7/7](engineering/os-regression.txt)，含子案例|
|隔離 Windows 同步|[4/4 重現失敗](engineering/red-sync.txt)|[5/5 通過](engineering/sync.txt)，新增完整來源清單對照|
|教學契約與既有自動測試|[87/87](teaching.txt)|[87/87，102.178 秒](engineering/teaching.txt)，[結構驗證通過](engineering/structure.txt)|
|Benchmark 1.0|[最初 10/12](control.jsonl)，[本輪進場 12/12](results.jsonl)|[12/12](engineering/benchmark.jsonl)，[複測 12/12](engineering/repeat.jsonl)，除計時外逐筆一致|
|合成流程|[舊觀測](after.jsonl)|[獨立診斷 19 筆](engineering/independent.jsonl)，第 8–14 筆計畫及續作文字改變，其他 12 筆一致|
|真實模型、教師、Drive|未測|NOT_RUN，無人工工時或節省比例|

Benchmark 逐案時間合計 12.609 秒與 9.126 秒，未含啟動。S 組使用暫存技能目錄，A 組使用合成檔案與既有驗證器。R 組確有啟動 CLI，但教學判定由測試端作出。M 組只評合成事件序列。未用合成成功代替真實模型執行。新舊執行器雜湊不同，唯一變更是在既有多入口 ChatGPT 測試情境明設 VMAX_PLATFORM=chatgpt，避免把歧義當作預設選擇。原斷言不變，另有獨立未指定平台、衝突、缺件與復原測試。

## REL-001｜授權與意圖

[routing.intent](../../../routing.py) 供 route 與 [project.steps](../../../project.py) 共用。依子句分出審查與授權製作，保留審查對象。只有「修正版」而未再說對象時沿用前述審查內容。沒有增設教師核准節點。

|指令|實測行為|
|---|---|
|只檢查國語簡報／檢查國語簡報，不要製作|只走審查|
|檢查國語簡報，請製作修正版|保留審查與國語製作|
|只檢查簡報，同時製作學習單|保留兩個動作，不製作簡報|
|不要製作簡報，請製作學習單|只安排學習單製作|
|只檢查這份高中地理簡報，同時製作學習單|保留高中學習單技能，不安排製作簡報|

這是明確語句的規則判定。未涵蓋任意省略、反諷及多輪撤回授權。仍需遵循教師原有核准範圍。

## REL-002｜入口選擇

[vmax.py](../../../vmax.py) 支援 --platform，其次讀 VMAX_PLATFORM，預設 auto。以有效清單辨識 generic、chatgpt 或 chatgpt-work、codex、gemini、antigravity、claude。Codex 完整同步只安裝 skills/，沒有專用 launcher 時可用通用入口。auto 只有一個入口才自動選取，多個回傳 3，plan --apply 不落盤。已用真實入口檔驗證，不表示曾呼叫平台模型。過去無設定且同時放置多入口者可一次設定環境變數。

## REL-003｜嚴格路由與證據

[原始 JSON 回條](engineering/strict.jsonl) 由實際 CLI 產生。一般 route 保持文字輸出與選配工具提示。自動化先執行 route --strict，僅收到 READY 才按原有核准流程繼續。此旗標不替 plan、resume 或執行器作決定。

|退出碼|意義|
|---|---|
|0 READY|必要技能已讀到非空正文，且所有指定版本吻合|
|1 MISSING|missing 列出必要技能缺失或無法載入|
|2|命令參數格式錯誤，沿用 argparse|
|3 AMBIGUOUS|candidates 列出可選入口|
|4 VERSION_MISMATCH|mismatches 列出版本缺漏或不符項目|
|5 CONFLICT|有效選用技能另有錯置的同名宣告|

[support.inventory](../../../support.py) 讀取原始位元，校驗目錄、宣告、描述與編碼。present 指有效登錄，loaded 指本機讀到非空正文。sha256 用於辨認本次讀取內容，不能證明可信來源。未提供 --require-version 時 version_match 為 null。execution 為 null，沒有推論模型確實遵守技能。選配助手仍允許備援，有必要時可用版本要求將具名工具列為必要項。

## REL-004｜安裝與同步

主庫正式 install 在暫存專案保留自訂 SKILL.md；核心腳本也覆測歷史版本備份、升級與還原。未發現正式安裝器把兩個不同來源入口合併，故未改目錄或重新命名技能。教學庫正式同步只掃 skills/，完整 29 項清單不含 chatgpt-work/。原本按資料夾名強制拼裝造成的同名覆蓋仍屬合成情境。

實際發現 [Codex 同步腳本](https://github.com/beyelin6/vmax-teaching-skills/blob/f56ba37/scripts/sync_codex_skills.ps1) 遇自訂同名、來源宣告錯置、已管理目錄內本機編輯與既存 .previous 時仍成功。現在先檢查整批來源、既有管理清單、目錄摘要和備份，搬動前複查目的地與暫存副本。衝突回報 CONFLICT；保留既有單目錄回復程序。沒有引入新服務或資料庫。

**相容性限制**　舊清單缺摘要時只接受與新來源完全相同的目錄，否則需先人工確認差異。未納管同名目錄也會停止。沒有實測中途斷電、兩個同步程序同時寫入、整批交易回復、正式使用者目錄或 Windows PowerShell 5.1。兩庫可獨立使用；需要本次同步防護時須採用教學庫 f56ba37 或其後相容版本，單更新 OS 不會更新教學庫腳本。

## 最終版本重跑與後續

在相鄰工作樹 vmax-ai-os、lab27-skills，安裝教學庫 requirements-dev.txt 的環境下，設定 PYTHONUTF8=1、PYTHONDONTWRITEBYTECODE=1。從主庫執行下列命令。同步測試自行建立本機 Git 倉庫並明設 cache 與 destination，勿直接用預設個人路徑執行同步。

```powershell
py -3.12 test.py
py -3.12 docs/reliability-2027/antigravity/test_regression_2027.py -v
py -3.12 benchmarks/reliability/test_phase3.py
py -3.12 docs/reliability-2027/phase3/test_phase3_reliability.py -v
py -3.12 benchmarks/reliability/benchmark.py
$env:VMAX_PLATFORM='chatgpt'
py -3.12 docs/reliability-2027/independent/probe.py ../lab27-skills
Set-Location ../lab27-skills
py -3.12 tests/sync_isolated.py
py -3.12 -m unittest discover -s tests -p "test_*.py" -v
py -3.12 scripts/validate_repository.py
```

[Phase 4 實作規格與驗收案例](phase4-spec.md)
