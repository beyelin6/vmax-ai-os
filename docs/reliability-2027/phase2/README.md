# Benchmark 1.0 第二階段｜離線驗收

Windows 11、Python 3.12.4，主庫 474e1cc、教學庫 745ffac。兩次完整執行皆 exit 1，10 PASS、2 FAIL、0 ERROR。逐案計時合計 3.828 與 4.532 秒（不含啟動），移除耗時後兩次 JSON 完全相同。[逐案證據](results.jsonl) 含來源版本、執行器 SHA-256、命令結果與失敗斷言。人工秒數尚無觀測，記 null。不得將 10/12 當作產品端到端完成率。

## 執行

從主庫根目錄使用 Python 3.12，環境需有教學庫 requirements-dev.txt 所列依賴。可用 VMAX_TEACHING_ROOT 指定受信任的教學庫 checkout，預設取同層 lab27-skills。測試直接匯入該庫 Python 測試樣本及驗證器。此次使用本機既有依賴。

```powershell
$env:PYTHONUTF8 = '1'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONPATH = 'D:\beye\.vmax-test-deps'
py -3.12 benchmarks/reliability/benchmark.py
```

[執行器](../../../benchmarks/reliability/benchmark.py) 以 unittest 逐案執行，標準輸出為 JSONL，錯誤輸出為診斷。任一失敗、錯誤、跳過或總數不符回傳 1。使用暫存資料與合成回條，未改安裝區、CI 或原有測試。

## 逐案結論

|ID|結果|驗證範圍與觀察|
|---|---|---|
|S1|FAIL|41 項皆可辨識。親師手冊美編首跳僅 vmax-router，未直接選取 vmax-education-document-design。這是首跳門檻，未觀察後續助手。|
|S2|PASS|試題檢查兼記錄依序選取 review、ledger。只檢查順序，未真正寫入帳本。|
|S3|FAIL|依宣告名稱分開時兩入口可用。單獨移走 ChatGPT 入口及依原資料夾名合併兩個負例都提示缺件卻回傳 0。兩個子測試分開執行，合計一案。|
|R1|PASS|新課無下游，離線判定 not_yet_produced。|
|R2|PASS|核准 LKB 可讀時 AVAILABLE，移走後離線判定 BLOCKED。|
|R3|PASS|離線判定 TEACHER_DECIDED，改標 RESOLVED 但缺修復證據時阻擋。|
|A1|PASS|有效 manifest、合成資產摘要、檢查與回條通過。未測圖片品質。|
|A2|PASS|只移走引用檔，validate_result 回報 ASSET_MISSING_OR_CHANGED。|
|A3|PASS|代表頁來源版本變動觸發 REPRESENTATIVE_PAGE_DETAIL_HASH_MISMATCH，批次 r1 對 r2 觸發 STALE_AUTHORIZATION。|
|M1|PASS|合成國語簡報紀錄集中至 VP1，拒絕提前 HOLD。|
|M2|PASS|合成細分 STEP 1 停於 HOLD1，拒絕提前決定風格頁數。|
|M3|PASS|合成缺欄紀錄須先比對缺口、回查、提出具來源修補、核准及合併，拒絕虛構來源。|

**範圍限制**　R 組各以新程序執行兩次 resume，檢查輸出一致、下一步存在及整個暫存專案檔案摘要不變。教學狀態由測試端 decision 讀取 checkpoint 和 HOLD 契約判定。三案 OS 皆顯示「製作國語教材」，尚無證據顯示通用 resume 會採用教學狀態。M 組只測 score 的事件序列比對，每案一正四反，另外拒絕截斷、擅自核准及倒序。事件取材自教學庫 tests 下 chinese-visual-workflow、workflow-hold W-01、gemini-source-analysis Case 12。實際模型全為 NOT_RUN。固定序列可能拒絕等效流程，不能直接評自然語言。

## 改善順序

1. P0 先在呼叫端將必要技能與 support.inventory 交叉核對。routing.show 現行缺件只列印訊息，建議提供可選嚴格模式並保留互動提示。S3 採非零退出作為機器驗收要求。若改為結構化狀態，應同步更新斷言。
2. P0 安裝前檢查宣告名與目的目錄。受控合併得到 40 個目錄、39 個有效技能，兩個入口都消失。按 name 分開得到 41 個有效技能。此實驗只複製 SKILL.md，未認定正式安裝器有錯，也未驗證模型確實閱讀全文。
3. 優先沿用教學庫 AGENTS.md 獨立文件規則，確認最終委派後再決定是否調整 S1 首跳。續作應先查既有正式 checkpoint 及核准證據，遇阻只提示缺少的引用，避免使用者從頭重述。
4. 保留現有輸出、代表頁與批次驗證器。後續若取得授權，可用實際模型事件取代合成輸入，分開量測必要決策與可避免補救時間。

既有套件同步複驗通過。[OS 1.9.2](os.txt) 使用模擬連結，[教學庫 87 項](teaching.txt) 84.561 秒，[倉庫結構](structure.txt) 通過。未執行雲端或付費模型。
