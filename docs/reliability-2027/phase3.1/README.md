# Phase 3.1｜獨立驗收缺失修正

## 受測版本與重現條件

正式驗收在兩個獨立 Git 複本進行，測試前後工作樹都必須乾淨。採集期間寫入倉庫外的空目錄，驗收結束才將結果提交。報告提交與程式提交因此不同。

- AI OS [da0c1b6c154a1e96af9fd35182b372602a3f6fd3](https://github.com/beyelin6/vmax-ai-os/commit/da0c1b6c154a1e96af9fd35182b372602a3f6fd3)
- Teaching Skills [0dd881376d37bbedce121c833d04de69d1091aae](https://github.com/beyelin6/vmax-teaching-skills/commit/0dd881376d37bbedce121c833d04de69d1091aae)
- Windows 11 AMD64、Python 3.12.4、PowerShell 7.7.0、Git 2.56.1.windows.2。PYTHONUTF8=1、PYTHONDONTWRITEBYTECODE=1、VMAX_PLATFORM=auto。1.0 既有 ChatGPT 情境使用明確設定，1.1 新案逐一傳入平台。
- [完整執行清單](manifest.json) 記錄每個指令、來源庫、測試程式 SHA-256、兩庫 Git 狀態、依賴、時間與退出碼。stdout 和 stderr 分流，空串流在清單內記錄 0 位元組與空內容雜湊，不產生空檔。unittest 預設將通過紀錄也寫入 stderr，判讀時以退出碼和測試摘要為準。

## 離線程式與隔離同步實測

|套件|結果|原始紀錄|
|---|---|---|
|AI OS 核心|exit 0，至 1.9.2 OK|[stdout](core.stdout.txt)|
|教學技能|87/87|[stderr](teaching.stderr.txt)|
|教學庫結構|exit 0|[stdout](structure.stdout.txt)|
|Windows 同步及客製保護|9/9|[stderr](sync.stderr.txt)|
|Antigravity|7/7|[stderr](antigravity.stderr.txt)|
|Phase 3 整合回歸|8/8|[stderr](phase3.stderr.txt)|
|Phase 3 路由|7/7|[stderr](routing.stderr.txt)|
|Phase 3.1 新增|7/7，含子案例|[stderr](phase31.stderr.txt)|

所有同步操作使用暫存來源、快取與目的目錄。測試既有 -Force 行為只在獨立的明示覆蓋案例中執行，舊版遷移不會自行加上 -Force。沒有操作正式環境、安裝 Muse 或新增服務。核心連結測試受限於 Windows 權限，沿用原有模擬分支。

## 合成流程與 Benchmark 基準

|紀錄|通過數|如何解讀|
|---|---|---|
|[Phase 2 原始紀錄](../phase2/results.jsonl)|10/12|紀錄中的 OS HEAD 是 474e1cc，測試檔隨後存入 98f15d6。S1 未直接命中手冊技能，S3 缺件及碰撞回傳成功。|
|[Phase 3 同機對照](../phase3/control.jsonl)|10/12|在 98f15d6 重現同兩案失敗。|
|[初次修正成果](../phase3/results.jsonl)|12/12|cc9db40 已修正 S1、S3。後續擴充報告稱「進場 12/12」採此後的 f42a379 階段，不是最初改善前基準。|
|[平行分支歷史紀錄](../phase3/benchmark_after.jsonl)|11/12|當時 S3 移除 ChatGPT 入口後走通用入口，與固定入口舊斷言不符。歷史執行輸出記錄 HEAD f42a379，但未記錄 dirty 狀態，不能據此認定為乾淨 f42a379 的結果。|
|[Phase 3 整合版](../phase3/integrated/final-benchmark.jsonl)|12/12|測試情境明設 ChatGPT，保留原斷言。|
|[原始 1.0 本輪複驗](original.stdout.jsonl)|12/12|在獨立複本還原 [98f15d6 原始程式](original/benchmark.py)，從外部設定 VMAX_PLATFORM=chatgpt。唯一工作樹差異及兩庫版本見 [original.json](original.json)。|
|[既有 1.0 本輪複驗](v1.stdout.jsonl)|12/12|沿用 Phase 3 的 [benchmark.py](../../../benchmarks/reliability/benchmark.py)，本輪沒有改動。|
|[Benchmark 1.1](v11.stdout.jsonl)|16/16|[獨立入口](../../../benchmarks/reliability/benchmark_1_1.py) 繼承 1.0 全部 12 案，另加四案。|

1.1 的 P1 指定 ChatGPT 後移除入口，即使通用入口存在也須回傳缺件。P2 只留 canonical，auto 與 Codex 都要正確載入。P3 移除全部教學入口，必須失敗。P4 依資料夾名拼裝造成宣告錯置，須同時提供衝突名稱與缺件結果。這四種狀態分開計分。其他 12 案保留原限制，R 組的 checkpoint 判讀是測試端邏輯，M 組評分使用合成事件。

## 技能讀取、版本與授權

[五組原始回條](receipts.jsonl) 由 [receipts.py](receipts.py) 在受測主庫根目錄執行，退出碼 0。各列記錄子指令退出碼。互動模式既有提示保留，自動化建議使用 route --strict 或 route --json。

|欄位|證據邊界|
|---|---|
|exists|路徑有檔案。格式錯誤仍可能為真。|
|discovered|目錄名稱、宣告與描述通過本機辨識。|
|version_ok|明確符合為 true，明確不符為 false，資料不足為 null。version_status 說明依據。|
|loaded|本機程式已讀取、解碼並取得非空正文。sha256 是整個原始檔案，body_bytes、body_sha256 針對去除標頭、正規化換行及首尾空白後的實讀正文。只有標頭時為 false。|
|executed|路由未執行技能，固定 false，execution 為 null。沒有推論模型已取得、理解或遵循原文。|

- 已知舊版基準或明確版本／摘要不匹配回傳 VERSION_MISMATCH（4），嚴格輸出不會回傳 OK。必要內建技能的未知差異，或明確要求版本卻無版本資料，回傳 VERSION_UNKNOWN（7）。外部技能未指定對照值時 version_ok 為 null，READY 只代表已達指定載入條件；需要鎖版時使用 --require-version NAME=VERSION。
- 合法客製版本由呼叫端提供事先核准的 --allow-custom NAME=SHA256，完全吻合才標記 APPROVED_CUSTOM。若另釘選版本，仍要符合版本條件。不可把臨時讀到的未知摘要自動當成授權。檢查指令不修改技能。
- 先不要設計簡報、禁止修改原稿、不要重新製作已完成頁面，兩個入口皆回傳 6，plan --apply 不建立計畫。只檢查學習單作答空間、檢查簡報且不要製作修正版均保留審查。否定簡報但要求學習單時只做學習單。要求檢查並製作修正版時同時保留兩項。這是規則測試，未窮舉全部自然語言。
- [同步程式](https://github.com/beyelin6/vmax-teaching-skills/blob/0dd8813/scripts/sync_codex_skills.ps1) 在既有管理紀錄缺少樹摘要時，先比對來源、目的與舊提交，再逐檔核對 Git 樹及相對路徑，沿用 Git 路徑文字規則處理 Windows 換行。完整相符才允許更新並寫回摘要。若已與新來源完全相同可直接補摘要。舊提交無法確認且內容不同、本機新增或修改參考檔時保護現況，未採用僅比 SKILL.md 的方式。淺層快取可能需取回舊提交，網路不可用時不應假設相符。

## 證據修復與重跑

[轉碼清單](conversion.json) 保存 7 份原 UTF-16LE 紀錄的原始及轉換後雜湊。[原始 Git 版本](https://github.com/beyelin6/vmax-ai-os/tree/c35563d/docs/reliability-2027/phase3) 保留不變。工作分支上的對應檔案改為 UTF-8，整理換行與行尾空白，遮蔽本機家目錄。歷史 benchmark_after.jsonl 只保留 12 筆可解析物件，非 JSON 的錯誤及 PowerShell 包裝文字分離於 [stderr](../phase3/benchmark_after.stderr.txt)。過去未採集的執行中工作樹狀態不事後補造。

使用兩個乾淨工作樹，Python 環境裝有教學庫 requirements-dev.txt，測試輸出指定為兩庫以外的新目錄。

```powershell
$env:PYTHONUTF8='1'
$env:PYTHONDONTWRITEBYTECODE='1'
$env:VMAX_TEACHING_ROOT=(Resolve-Path ../lab27-skills).Path
py -3.12 benchmarks/reliability/capture31.py ../phase31-new-run
py -3.12 docs/reliability-2027/phase3.1/verify_remote.py
```

[採集程式](../../../benchmarks/reliability/capture31.py) 採集正式十組測試。原版 1.0 另用隔離複本，把 original/benchmark.py 放在該複本 benchmarks/reliability/benchmark.py，明設 ChatGPT 再執行。[遠端驗證程式](verify_remote.py) 讀取 GitHub 兩個開發分支，核對程式雜湊、提交關係、測試結果與編碼。

**真實平台與人工工時**　未執行實際模型、正式 Drive、真實教師任務或工時量測，無法推算教師節省時間。這是 Phase 3.1 收尾，不包含 Phase 4。
