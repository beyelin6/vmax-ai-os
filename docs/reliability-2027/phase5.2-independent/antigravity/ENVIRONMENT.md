# 測試環境與實際提交版本（ENVIRONMENT）

## 一、雙倉庫實際 HEAD 與工作樹狀態

- **主倉庫（`beyelin6/vmax-ai-os`）**：
  - 基準分支：`dev/reliability-2027` @ `d1c7d78014f78258c6c06a1098fb63efb73a34b6`
  - 獨立驗收分支：`diagnosis/antigravity-visual-2027`（基於上述 SHA 建立）
  - 註：Codex Phase 5.2 報告所列實測 SHA 為 `062ad67acdd43b684058df361b77449063519d2e`，其後僅有 `d1c7d78`（新增合成證據檔案與交接文件），未更動 `visual_precision.py` 或 `visual_benchmark.py`。
  - 核心程式修改：**0 筆**（測試前後核心工作樹保持乾淨）。
- **關聯倉庫（`beyelin6/vmax-teaching-skills`）**：
  - 分支：`dev/reliability-2027` @ `f1096936e97de4401d092dd112603f86c7ae63ab`
  - 工作樹狀態：乾淨（未修改任何檔案）。

## 二、作業系統、執行環境與套件版本

| 項目 | 實測值 |
|---|---|
| 作業系統 | `Windows-11-10.0.26300-SP0 AMD64` |
| Python | `3.15.2`（隔離虛擬環境 `.venv`） |
| Pillow | `12.3.0` |
| fontTools | `4.69.1` |
| jsonschema | `4.26.0` |
| pypdf | `6.21.4` |
| python-pptx | `1.0.2` |
| Git | `2.56.1.windows.2` |

## 三、字型來源與雜湊驗證

- **字型路徑**：`C:\Windows\Fonts\kaiu.ttf`（本機合法安裝之標楷體 DFKai-SB）
- **SHA-256**：`d5cb3539cd9cab3d38fccc5e04c42b6adc11d7dcf87bea624f1b269c6c360c6d`
- 與 `visual_precision.py` 鎖定常數 `KAI` 完全一致；未下載、未散佈受限制字型。
- Linux / WSL 環境：未強制安裝 WSL，標記 `NOT_RUN`。
