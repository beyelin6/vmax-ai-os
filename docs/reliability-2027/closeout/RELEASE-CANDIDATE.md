# Phase 5 試行候選 RC1｜Phase 4 結案

工程 GO。僅供隔離試行，未發布、未合併 main。RC1 是這組不可變提交的試行名稱，沿用既有 VERSION、Manifest 及套件建置方式，沒有另設版號、Git 標籤或自動更新服務。

|元件|固定提交|適用範圍|
|---|---|---|
|[AI OS 1.9.2](https://github.com/beyelin6/vmax-ai-os/commit/ca5909ebf5a9dd49fbe3807907863527d1cd0f6d)|ca5909ebf5a9dd49fbe3807907863527d1cd0f6d|含 Phase 4 證據，程式為 7a827d4。成果實檔、QA 與核准核對，保頁續作、嚴格分流及唯讀查詢。|
|[Teaching 0.5.16](https://github.com/beyelin6/vmax-teaching-skills/commit/8a854c298a93e61f046c35c757606eda2c37c52a)|8a854c298a93e61f046c35c757606eda2c37c52a|Manifest 3.10.25，現行流程索引、成果摘要欄位及同步保護。|

本次只增加文件與證據。試行請依 [安裝更新](INSTALL-UPDATE.md)、[平台啟動](PLATFORM-QUICKSTART.md)、[外部依賴](DEPENDENCIES.md)、[真實試行](PHASE5-PILOT.md) 操作。

## 來源與更正

- [正式工程報告](../phase4/README.md) 及 [13 組原始證據](../phase4/run/manifest.json) 留在原處。
- [Antigravity 原始樹](https://github.com/beyelin6/vmax-ai-os/tree/928d82898ae378892736d1144b89b759e9e988c0/docs/reliability-2027/phase4-independent) 來自 diagnosis/antigravity-phase4-2027 的 928d82898ae378892736d1144b89b759e9e988c0。[整合摘要](../phase4-independent/README.md) 僅更正舊回歸一列，[原始 stderr](../phase4-independent/repro_ag_reg.stderr.txt) 為 7/7 OK。空白輸出流也原樣保留。
- [Gemini 原始樹](https://github.com/beyelin6/vmax-ai-os/tree/bf4a742493a37894f4e76664c328fce01fd2d9a0) 來自 diagnosis/gemini-quality-2027 的 bf4a742493a37894f4e76664c328fce01fd2d9a0。八份文件逐檔匯入[規格目錄](../phase5-quality-spec/README.md)。其中版本及尚無 Phase 4 實作等描述只反映當時狀態。未覆蓋根 README，未合併診斷分支。

## 最終回歸

在乾淨 Windows 副本使用既有 capture4.py，執行時僅篩選以下六個 jobs，未改倉庫採集器。manifest 的 collector 是原檔摘要，篩選在記憶體完成。兩庫前後乾淨。測試以固定提交執行，結案文件另行加入。

|測試|通過|退出碼|
|---|---:|---:|
|[教學](run/teaching.stderr.txt)|87/87|0|
|[同步與客製保護](run/sync.stderr.txt)|9/9|0|
|[1.0](run/v1.stdout.jsonl)|12/12|0|
|[1.1](run/v11.stdout.jsonl)|16/16|0|
|[另版 1.1](run/v11_parallel.stdout.jsonl)|12/12|0|
|[1.2](run/v12.stdout.jsonl)|17/17|0|

[環境、命令與摘要](run/manifest.json) · [隔離路由](routes.jsonl) · [候選包校驗](bundles.json)。兩版 1.1 重疊，未加總。1.2 的鎖訊息來自負例。已用既有 all 建置器產出五份本機 ZIP、逐包驗證資料夾並檢查 ZIP CRC，未上傳套件。平台匯入、真實模型、教材品質、教師工時與雲端讀寫均為 NOT_RUN。
