# 第三階段｜分流與必要技能修正

在 Windows 11、CPython 3.12.4 以教學庫 745ffac 比對主庫 98f15d6 和 cc9db40。修正只涉及核心 [routing.py](../../../routing.py)，另增 [test.py](../../../test.py) 斷言，沿用獨立診斷 [probe.py](../independent/probe.py)。沒有變更 Benchmark 1.0、安裝器、教學庫、課程狀態或驗收契約。

## 同機重測

|項目|修正前|修正後|
|---|---|---|
|Benchmark 1.0|[10/12，exit 1](control.jsonl)|[12/12，exit 0](results.jsonl)；[複跑 12/12](repeat.jsonl)|
|禁止製作的國語簡報檢查|安排製作教材|route 僅 review，plan 只檢查|
|S3 移走教學入口、同名資料夾覆蓋|兩者提示缺件仍 exit 0|兩者保留提示並 exit 1，完整目錄仍 exit 0|
|S1 親師手冊美化|通用 router|直接選取教育文件設計|
|S2、A1–3、R1–3、M1–3|10 案通過|10 案維持通過|
|主庫 test.py|[1.9.2 OK](../phase2/os.txt)|[含新斷言通過](os.txt)，符號連結使用模擬|
|教學庫 unittest|[87/87](../phase2/teaching.txt)|[87/87，77.990 秒](teaching.txt)|
|教學庫 validate_repository.py|[通過](../phase2/structure.txt)|[通過](structure.txt)|

逐案耗時合計舊版 4.266 秒，新版 14.860、5.203 秒。新版兩次除耗時外逐筆完全一致，與第二階段及本輪對照組執行器 SHA-256 相同。單機少量執行有波動，不能推論加速或實際節省教師時間。M 組只測合成事件評分，R 組的教學判定由測試端執行，未測付費模型、真實跨平台續作、Ubuntu、Python 3.13。

## 獨立診斷對照

[原始 19 筆觀測](https://github.com/beyelin6/vmax-ai-os/blob/bc39a52/docs/reliability-2027/independent/probe.jsonl) 與[本輪結果](after.jsonl) 僅第 4、5、10、15 筆改變，依序對應禁止製作的 route、自然語句手冊路由、禁止製作的 plan 和必要入口缺失。正向製作修正版仍安排製作。新增混合要求「不要製作簡報，請製作學習單」測試，保留學習單。

- 使用既有 audit_only 和 production 共用否定判斷，按標點或轉折分句。這是規則比對，無法涵蓋所有指代或複雜反轉。獨立手冊規則限親師／班級手冊與美化、美編、重排、排版。
- route 沿用 support.inventory。必要技能無法辨識時退出 1，外部選配工具仍列提示並允許助手接手。既有自動化須檢查退出碼。此處攔下衝突造成的缺件，未對實際安裝目錄做自動覆寫或修復，也未證明模型已閱讀技能。plan 和 resume 維持進度建議用途。
- 暫不把文字回報、checkpoint 結構或非空 review_ref 升格為成果驗證。下一步可在正式交付時僅核對相關檔案、版本和審查引用，並計時教師重述及補救負擔。

## 重跑

依第二階段相同 Python 依賴環境，設定 PYTHONUTF8=1、PYTHONDONTWRITEBYTECODE=1。主庫 test.py 不需額外依賴。其餘使用教學庫 requirements-dev.txt，兩工作樹相鄰，教學庫目錄名 lab27-skills。

```sh
python test.py
python benchmarks/reliability/benchmark.py
python docs/reliability-2027/independent/probe.py ../lab27-skills
cd ../lab27-skills
python -m unittest discover -s tests -p "test_*.py"
python scripts/validate_repository.py
```
