# 測試報告

Windows 11 AMD64、Python 3.12.4、Pillow 12.3.0、fonttools 4.66.0。兩個乾淨副本前後狀態一致。[原始清單](run/manifest.json) 含 UTC、argv、退出碼、依賴、runner 與流摘要。[採集器](../../../benchmarks/reliability/capture4.py) 於本次執行在記憶體篩選下列任務並附加 visual 的 JSONL，未改歷史檔。collector 欄指原檔，測試程式另記實際摘要。空流不另建空檔。

|組別|結果|證據|
|---|---|---|
|AI OS 核心、教學結構|退出 0|[核心](run/core.stdout.txt)、[結構](run/structure.stdout.txt)|
|教學及 Windows 隔離同步|87/87、9/9|[教學](run/teaching.stderr.txt)、[客製保護](run/sync.stderr.txt)|
|Benchmark 1.0、1.1、另版 1.1、1.2|12/12、16/16、12/12、17/17|[1.0](run/v1.stdout.jsonl)、[1.1](run/v11.stdout.jsonl)、[另版](run/v11_parallel.stdout.jsonl)、[1.2](run/v12.stdout.jsonl)|
|Visual Precision|15/15 自動斷言通過|[測試](../../../benchmarks/reliability/visual_benchmark.py)、[JSONL](run/visual.stdout.jsonl)|

各組退出 0，兩版 1.1 有重疊。1.2 鎖訊息為負例。Windows 核心沿用既有模擬符號連結分支。Linux 本機沒有已安裝 WSL 發行版。遠端 CI 結果不計入上述數字，既有 CI 不執行需指定字型的 Visual Benchmark。

## 每案驗收邊界

|案|自動檢查|還需看圖或人工核對|教師核准事項|
|---|---|---|---|
|VP01|三字輸入、順序、右側、末符調位|逐符逐筆|真頁字音|
|VP02|1–3 符、四聲、不相交、非法字元|符號方向與疏密|教材用音|
|VP03|輕聲點在首符上方|圓點位置|語境|
|VP04|行走／銀行、未確認阻擋|對讀原句|多音字選讀|
|VP05|缺字、未列字型、錯語系拒絕|臺灣字形與筆畫|正式字體|
|VP06|墨跡分離、原 alpha 一致、陌生字拒絕|止與左部色界|部件色彩|
|VP07|修補後與預期圖逐像素相符|背景接縫|修補範圍|
|VP08|遮罩外逐位元比較|遮罩是否最小合理|不可變區域|
|VP09|原圖摘要不變、錯誤來源拒絕|版本來源|原圖選定|
|VP10|兩次輸出一致|無疊字與位移|無新增決策|
|VP11|錯遮罩、裁字、越界、路徑、缺底圖及未授權阻擋|範圍意圖|超界另授權|
|VP12|清單 BLOCKED、舊回條拒絕、新 QA 待驗|對照新版|依原核准範圍|
|VP13|2560×1440、透明層、文字與標點非空|實際標點及投影|成品品質|
|VP14|P1 保留、P2 進修復、重跑相同|任務版本|保留批次範圍|
|VP15|合成墨跡變動 0|辨讀及對比|標記是否合宜|

## 視檢與失敗追蹤

JSONL 的 visual、teacher 是執行器未執行的項目。另以助手預覽檢視三字、聲調示例、前後對照、智慧螢光標記，觀察到右側直排、三聲位於末符右上、輕聲在上方，三個「止」為橘紅，智慧兩字可辨。未作教師驗收、真實水彩融合、原生生圖、教師工時計量或 OCR 驗收。

初期向量對位出現偏移及遮罩不完整，捨棄該路線。改用實際墨跡輪廓匹配。加入 manifest 時測試誤取不存在的 SCHEMAS，造成 VP07 及依賴案例失敗，當次退出 1（[6 通過、9 失敗](development.stdout.jsonl)，[stderr](development.stderr.txt)）。修正為從教學 checkout 讀 schema 範例後全數重跑。這是開發過程未提交版本，錯誤流家目錄已隱去，不作 RC1 對照。

以測試清單的乾淨副本另跑 py -3.12 visual_precision.py ../run/samples patch.json patch-scope.json ../run/samples/replay，退出 0，stderr 空，[結果](replay.stdout.json) 新圖 SHA 與 VP07 相同。
