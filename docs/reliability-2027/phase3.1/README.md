# V-MAX Reliability Lab 2027｜Phase 3.1 獨立驗收缺失修正報告

- **開發分支**：`dev/reliability-2027`（`beyelin6/vmax-ai-os` 與 `beyelin6/vmax-teaching-skills`）
- **測試環境**：Windows（Python `3.15.2`）、獨立暫存目錄執行；不合併 `main`、不正式發布、不啟動 Phase 4、不安裝 Muse。
- **元資料紀錄**：[`run_meta.json`](run_meta.json)（含測試時雙庫基線 SHA、工作樹狀態、作業系統、Python 版本與各項目退出碼）。

---

## 一、修正測試證據與基準差異釐清

### 1.1 UTF-8 與 JSONL 純淨度修正
- 以 [`run_all_evidence.py`](run_all_evidence.py) 統一以純 UTF-8（無 BOM）寫入所有 `.txt` 與 `.jsonl` 紀錄，避免 PowerShell `Tee-Object` 預設 UTF-16 LE BOM 造成遠端亂碼或解析失敗。
- `benchmark_1_0.jsonl` 與 `benchmark_1_1.jsonl` **僅保留 stdout 有效 JSON 行**（每行皆經 `json.loads` 驗證可解析，各 12 筆），`stderr` 分離存於 `benchmark_1_0.stderr.txt` 與 `benchmark_1_1.stderr.txt`。

### 1.2 Phase 2（10/12）與 Phase 3（12/12）基準差異釐清
- **Phase 2（`98f15d6` / `474e1cc`）**：`docs/reliability-2027/phase3/control.jsonl` 紀錄當時 Benchmark 1.0 為 **10/12**（`S1_manual` 與 `S3_entry` 失敗）。
- **Phase 3 原報告基準（`cc9db40` → `f42a379`）**：在該分支先前提交 `cc9db40` 已修補 `S1_manual` 與 `S3_entry`（未移除 `chatgpt-work` 硬編碼前），故 Phase 3 開始時（`f42a379`）Benchmark 1.0 改善前即為 **12/12**。
- **本階段現況**：保留原始 `benchmarks/reliability/benchmark.py`（Benchmark 1.0）與既有診斷紀錄不變，執行結果為 **11/12**（exit `1`，僅 `test_S3_entry` 因仍硬編碼斷言 `vmax-teaching-skills-chatgpt-work` 而差異）；另新增相容 REL-002 跨平台路由的 [`benchmarks/reliability/benchmark_v1_1.py`](../../../benchmarks/reliability/benchmark_v1_1.py)（Benchmark 1.1），實測 **12/12 全部通過**（exit `0`）。

---

## 二、技能載入證據修正（`routing.py`）

`route --json` 的 `verification.<skill>` 欄位已改為嚴格區分五項狀態：
- `discovered`（bool）：技能 frontmatter 是否已由 `support.inventory()` 辨識。
- `exists`（bool）：`SKILL.md` 實體檔案是否存在。
- `version_ok`（bool \| null）：與官方基準／原始碼比對結果（`true` 一致、`false` 明確為舊版基準、`null` 外部未知或合法客製）。
- `version_state`（string）：`match` \| `mismatch` \| `custom` \| `unknown`。
- `loaded`（bool）：**固定為 `false`**（`route` 僅掃描單行 frontmatter 標頭，未完整載入技能本文執行）。
- `executed`（bool）：**固定為 `false`**（離線靜態路由不執行技能，絕不冒充已執行）。

---

## 三、版本驗收與客製化保留補強

1. **嚴格模式版本不符攔截**（`routing.py`、`core.py`）：
   - `route --strict` 遇必要技能命中 `baseline/<skill>/*.txt` 舊版基準（`version_ok == false`）時，回傳 `status="VERSION_MISMATCH"` 並以 exit `3` 結束，不得回傳 `OK`。
   - `health --strict` 偵測到 `版本不符` 時印出警示並以 exit `1` 結束；對於 `合法客製`（使用者修改過且非已知舊版）與 `版本未知`（外部技能）則保留且不誤報失敗。
2. **舊版 Codex 同步升級與客製保護**（`vmax-teaching-skills/scripts/sync_codex_skills.ps1`）：
   - 若目標目錄僅有舊版 `.vmax-managed-skills.json`（無 `skill_sha256` 欄位），腳本會比對 `$CacheDir` Git 歷史版本（`Test-MatchesHistoricalSkill`）；若符合任一官方歷史版本則**自動安全升級**，若不符合（未知或客製修改）則**跳過並保留**，絕不自動使用 `-Force` 覆寫。

---

## 四、授權判定補強（`routing.py`、`project.py`）

擴充 `NO_CREATE` 與 `CREATE` 涵蓋「設計、修改、更動、改寫」，確保 `route` 與 `plan` 雙邊一致。7 項新增否定／混合案例全部實測通過：

| 測試指令 | `route` 結果 | `plan` 結果 | 狀態 |
|---|---|---|---|
| 先不要設計簡報 | 無任何製作／簡報技能 | `只檢查指定內容` | 通過 |
| 禁止修改原稿 | 無任何製作／簡報技能 | `只檢查指定內容` | 通過 |
| 只檢查學習單作答空間 | 僅 `vmax-review`（無學習單製作） | `只檢查指定內容` | 通過 |
| 不要重新製作已完成頁面 | 無任何製作／簡報技能 | `只檢查指定內容` | 通過 |
| 不要製作簡報，但請製作學習單 | 含 `助手`、不含 `bee-slide-layout` | 含 `製作講義與答案`、不含簡報 | 通過 |
| 檢查簡報，不要製作修正版 | 僅 `vmax-review`（無製作） | `只檢查指定內容` | 通過 |
| 檢查簡報，並製作修正版 | 含 `bee-slide-layout` 與 `vmax-review` | 含 `製作簡報並試放` | 通過 |

---

## 五、完整複驗結果

| 驗收項目 | 退出碼 | 摘要結果 | 原始紀錄 |
|---|---|---|---|
| AI OS 核心測試（`python test.py`） | `0` | 13 階段 `OK`～`1.9.2 OK` | [os_core.txt](os_core.txt) |
| 教學技能結構檢查（`validate_repository.py`） | `0` | `Repository validation passed` | [teaching_validate.txt](teaching_validate.txt) |
| 教學技能既有單元測試（87 項） | `0` | `Ran 87 tests -> OK` | [teaching_unittest.txt](teaching_unittest.txt) / [stderr](teaching_unittest.stderr.txt) |
| Phase 3 回歸測試（8 項） | `0` | `Ran 8 tests -> OK` | [phase3_tdd.txt](phase3_tdd.txt) / [stderr](phase3_tdd.stderr.txt) |
| Phase 3.1 新增回歸測試（4 項，含 `sync_codex_skills.ps1` 舊版升級與客製保留） | `0` | `Ran 4 tests -> OK` | [phase3_1_tdd.txt](phase3_1_tdd.txt) / [stderr](phase3_1_tdd.stderr.txt) |
| Benchmark 1.0（保留原基準未改） | `1` | 11/12 通過；`S3_entry` 因基準斷言硬編碼 `chatgpt-work` 而失敗，12 行 JSONL 皆有效 | [benchmark_1_0.jsonl](benchmark_1_0.jsonl) / [stderr](benchmark_1_0.stderr.txt) |
| Benchmark 1.1（新版跨平台路由） | `0` | **12/12 全部通過**（含指定平台缺件、canonical fallback、全缺件、碰撞），12 行 JSONL 皆有效 | [benchmark_1_1.jsonl](benchmark_1_1.jsonl) / [stderr](benchmark_1_1.stderr.txt) |
