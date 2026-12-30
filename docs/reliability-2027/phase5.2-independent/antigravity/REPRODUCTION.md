# 既有測試與 Visual Precision Benchmark 獨立重現結果（REPRODUCTION）

所有測試均於隔離虛擬環境與獨立暫存目錄執行，元資料與退出碼見 [`raw/repro_meta.json`](raw/repro_meta.json)。

## 一、全套回歸與 Benchmark 重現總表

| 測試組別 | 實測結果 | 退出碼 | 原始紀錄 |
|---|---|---|---|
| AI OS 核心測試（`test.py`） | **PASS**（13 階段 `OK`～`1.9.2 OK`，Windows 模擬連結） | `0` | [stdout](raw/ai_os_core.stdout.txt) |
| Phase 4 獨立反向驗收（`adversarial_phase4.py`） | **PASS**（6/6） | `0` | [stderr](raw/phase4_adv.stderr.txt) |
| Benchmark 1.0 | **PASS**（**12/12**） | `0` | [jsonl](raw/benchmark_1_0.stdout.jsonl) |
| Benchmark 1.1（Codex 版） | **PASS**（**16/16**） | `0` | [jsonl](raw/benchmark_1_1_codex.stdout.jsonl) |
| Benchmark 1.1（Antigravity 版，兩版有重疊不加總） | **PASS**（**12/12**） | `0` | [jsonl](raw/benchmark_1_1_ag.stdout.jsonl) |
| Benchmark 1.2 | **PASS**（**17/17**） | `0` | [jsonl](raw/benchmark_1_2.stdout.jsonl) |
| **Visual Precision Benchmark（VP01–VP15）** | **PASS**（**15/15**） | `0` | [jsonl](raw/visual_benchmark.stdout.jsonl) |
| 教學庫結構檢查（`validate_repository.py`） | **PASS**（`Repository validation passed`） | `0` | [stdout](raw/teaching_validate.stdout.txt) |
| 教學庫單元測試（87 項） | **PASS**（**87/87**） | `0` | [stderr](raw/teaching_unittest.stderr.txt) |
| Windows 隔離同步與客製保護（`sync_isolated.py`） | **PASS**（**9/9**） | `0` | [stderr](raw/teaching_sync.stderr.txt) |

## 二、VP01–VP15 驗收邊界說明

- `visual_benchmark.py`（VP01–VP15）實際執行 `visual_precision.py` 的字型雜湊檢查、注音／調號渲染、局部遮罩合成、`alpha` 保護、重複執行一致性及負面阻擋，**非單純結構驗證**。
- **仍不涵蓋之邊界**：國字字形是否符合臺灣教育部標準筆畫、直式注音調號美感及真實水彩背景融合自然度，屬於 Gemini 與教師人工視檢範圍；自動化測試通過**不代表**教材字形與美感已通過。
- 另有 `content: NOT_RUN`、`visual: NOT_RUN`、`teacher: NOT_RUN` 與真實 L08 P32 `NOT_RUN`。
