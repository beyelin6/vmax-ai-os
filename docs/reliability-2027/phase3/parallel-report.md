# V-MAX Reliability Lab 2027｜Phase 3 核心可靠度修正與驗收報告

- **開發分支**：`dev/reliability-2027`（`beyelin6/vmax-ai-os` 與 `beyelin6/vmax-teaching-skills`）
- **測試環境**：Windows（Python 3.15.2，獨立暫存目錄執行；未修改 `main`、未操作真實教師資料、正式 Drive 或 `~/.codex`）。
- **測試分類聲明**：本階段所有驗證均屬**離線程式測試與合成流程測試**；真實付費模型、Google Drive 遠端讀寫與線上平台端到端行為**尚未實測**，不宣稱完成。

---

## 一、修正前後測試結果總覽

| 測試項目 | 修正前（`f42a379` 基準） | 修正後（Phase 3） | 原始紀錄 |
|---|---|---|---|
| Phase 3 TDD 回歸（`test_phase3_reliability.py`） | 8 項中 6 失敗/錯誤（`FAIL=9, ERROR=1` subtests） | **8/8 全部通過（4.650s，無 `expectedFailure`）** | [before_tdd.txt](before_tdd.txt) → [after_tdd.txt](after_tdd.txt) |
| 主庫核心測試（`python test.py`） | 13 階段 `OK`（註：第 206 行舊斷言硬編碼 `chatgpt-work`） | **13 階段 `OK`～`1.9.2 OK`（exit `0`）** | [os.txt](os.txt) → [os_after.txt](os_after.txt) |
| 教學庫結構檢查（`validate_repository.py`） | `Repository validation passed` | **`Repository validation passed`（exit `0`）** | [structure.txt](structure.txt) → [teaching_structure_after.txt](teaching_structure_after.txt) |
| 教學庫單元測試（87 項） | `Ran 87 tests -> OK` | **`Ran 87 tests in 100.851s -> OK`（exit `0`）** | [teaching.txt](teaching.txt) → [teaching_after.txt](teaching_after.txt) |
| Codex 同步客製化保留（`sync_codex_skills.ps1 -DryRun`） | 未檢查本地客製修改即覆寫 | **跳過客製/未納管技能並輸出警告（`skipped_custom`，exit `0`）** | [sync_ps1_after.txt](sync_ps1_after.txt) |
| Benchmark 1.0（`benchmarks/reliability/benchmark.py`） | 12/12 通過（[results.jsonl](results.jsonl)） | 11/12 通過；`test_S3_entry` 因基準腳本仍硬編碼斷言 `vmax-teaching-skills-chatgpt-work` 而差異（詳見第 5 節） | [benchmark_after.jsonl](benchmark_after.jsonl) |

---

## 二、程式變更與影響範圍

### 主倉庫（`beyelin6/vmax-ai-os`，`dev/reliability-2027`）
1. [`routing.py`](../../../routing.py)：
   - **REL-001**：擴充 `AUDIT_ONLY_CLAUSE` 與 `allowed_work(goal)`，按子句分離「只檢查／不要製作」與獨立的「同時製作…」要求；`audit_only(goal)` 僅於無有效授權製作子句時回傳 `True`。
   - **REL-002**：移除 `vmax-teaching-skills-chatgpt-work` 硬編碼，新增 `PLATFORM_ENTRIES` 與 `resolve_chinese_entry(skills, platform)`；支援單一入口自動解析、canonical `vmax-teaching-skills` 回退、`--platform` / `VMAX_PLATFORM` 指定，以及多入口共存時回報明確歧義（exit `2`）。
   - **REL-003**：`show(a, skills, target, source)` 新增 `--json` 結構化輸出（`status`、`skills`、`missing`、`missing_optional`、`ambiguous`、`verification`），區分 `exists`、`version_ok`、`loaded` 與 `executed`（靜態檢查固定為 `False`）。
2. [`vmax.py`](../../../vmax.py)、[`support.py`](../../../support.py)、[`project.py`](../../../project.py)、[`core.py`](../../../core.py)：
   - 新增 `--platform`、`--json`、`--strict` CLI 選項。
   - `project.py` `plan` 改為傳入已安裝 `skills` 與 `platform` 至 `routing.production()`，與 `route` 共用意圖與平台解析邏輯。
   - `core.py:health(target, source, strict=False)` 於 `--strict` 模式下發現 `缺件`、`缺欄`、`名稱不符`、`重複` 時回傳 exit `1`。
3. [`test.py`](../../../test.py)：
   - 第 206 行同步 REL-002 預期輸出為 `未偵測到 vmax-teaching-skills`。

### 關聯倉庫（`beyelin6/vmax-teaching-skills`，`dev/reliability-2027`）
1. `scripts/sync_codex_skills.ps1`：
   - **REL-004**：新增 `-Force` 開關（預設關閉），同步前比對 `.vmax-managed-skills.json` 的 `skill_sha256`；若目標技能為使用者自訂或未納管目錄，跳過覆寫並警告，保留原 `$dst.previous` 備份流程。

---

## 三、REL-001 至 REL-004 逐項驗收結果

| 編號 | 驗收項目 | 實測案例與結果 | 狀態 |
|---|---|---|---|
| **REL-001** | 意圖與授權判定 | 「只檢查國語簡報」「檢查國語簡報，不要製作」→ 僅 `vmax-review`；「檢查國語簡報，請製作修正版」→ 含國語入口與 `vmax-review`；「只檢查簡報，同時製作學習單」→ `route` 與 `plan` 皆保留 `製作講義與答案`；「不要製作簡報，請製作學習單」→ 僅製作學習單。 | **通過** |
| **REL-002** | 跨平台技能路由 | 逐一實測 `antigravity`、`codex`、`gemini`、`claude`、`chatgpt-work`、`vmax-teaching-skills` 皆正確路由（exit `0`）；雙平台入口共存未指定 `--platform` 時回報「歧義」並 exit `2`；加上 `--platform antigravity` 正常解析（exit `0`）。 | **通過** |
| **REL-003** | 必要技能載入驗證 | 缺失國語必要入口執行 `route --json` 回傳 `status="MISSING_REQUIRED"`、`missing=["vmax-teaching-skills"]`、exit `1`；`verification` 欄位明確區分 `exists`、`version_ok`、`loaded`、`executed=false`。互動文字輸出相容性維持不變。 | **通過** |
| **REL-004** | 技能名稱與安裝衝突 | 模擬 `chatgpt-work` 依資料夾名覆寫導致 `name != folder.name` 時，`health --strict` 偵測 `名稱不符` 並 exit `1`；`vmax.py install` 保留自訂 `SKILL.md`；`sync_codex_skills.ps1` 跳過未納管或已客製目錄。 | **通過** |

---

## 四、未解決問題與相容性風險

1. **Benchmark 1.0 `test_S3_entry` 基準腳本差異**：
   - `benchmarks/reliability/benchmark.py` 為改善前基準（依指示保留未改），其 `test_S3_entry` 在 `missing` 情境僅移除 `vmax-teaching-skills-chatgpt-work` 而保留 canonical `vmax-teaching-skills`，並硬編碼斷言輸出必須包含 `未偵測到 vmax-teaching-skills-chatgpt-work`。
   - 依 REL-002 移除硬編碼後，`routing.py` 在 `vmax-teaching-skills` 仍存在時會正確回退至 `vmax-teaching-skills`；在 `collision` 情境則正確報告 `未偵測到 vmax-teaching-skills` 並 exit `1`。因此 Benchmark 1.0 其餘 11 案全過，僅 `test_S3_entry` 因基準斷言本身假設舊硬編碼而呈 `FAIL`。
2. **舊版無 `skill_sha256` 之 `.vmax-managed-skills.json`**：既有 Codex 安裝目錄若首次升級至此版 `sync_codex_skills.ps1`，未記錄雜湊的舊目錄會被視為未納管而保守跳過，需教師確認後加 `-Force` 一次建立基線。
3. **尚未實測項目**：真實 LLM 呼叫、Google Drive `00_Runtime_State` 遠端讀寫與 Linux/macOS CI 執行結果。

---

## 五、Phase 4 建議實作規格（REL-005 至 REL-008）

詳見獨立規格文件：[REL-005_to_008_specs.md](REL-005_to_008_specs.md)。

---

## 六、跨倉庫版本依賴

| 倉庫 | 分支 | 基準 Commit | Phase 3 角色 |
|---|---|---|---|
| `beyelin6/vmax-ai-os` | `dev/reliability-2027` | `f42a379` | 修正 `routing.py`、`vmax.py`、`support.py`、`project.py`、`core.py`、`test.py`；新增 `docs/reliability-2027/phase3/` 驗收套件與紀錄 |
| `beyelin6/vmax-teaching-skills` | `dev/reliability-2027` | `745ffac` | 修正 `scripts/sync_codex_skills.ps1` 客製化技能保護；保留其餘 87 項契約與結構測試不變 |

---

## 重跑指令

```sh
# 1. vmax-ai-os 核心與 Phase 3 回歸測試
python test.py
python -m unittest docs/reliability-2027/phase3/test_phase3_reliability.py -v

# 2. vmax-teaching-skills 結構與 87 項契約測試（需 requirements-dev.txt）
cd ../vmax-teaching-skills
python scripts/validate_repository.py
python -m unittest discover -s tests -p "test_*.py"
```
