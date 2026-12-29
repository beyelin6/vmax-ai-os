# V-MAX Reliability Lab 2027｜工程可靠度獨立健檢報告（Antigravity）

- **受檢倉庫與基準版本**
  - 主倉庫：`https://github.com/beyelin6/vmax-ai-os`（`24e9db3`）
  - 教學技能倉庫：`https://github.com/beyelin6/vmax-teaching-skills`（`745ffac`）
- **測試環境**：Windows（Python 3.15.2，獨立暫存目錄執行；未修改任何核心程式碼、未合併 `main`、未讀取或改動使用者本機真實記憶與 `~/.codex`）。
- **交付目錄**：`docs/reliability-2027/antigravity/`（含本報告、`probe_reliability.py`、`test_regression_2027.py`、`raw_probe.log`、`raw_probe.jsonl`）。

---

## 摘要總覽

| 類別 | 實測結論 |
|---|---|
| **已重現缺陷（2 項）** | 1. `vmax-ai-os/routing.py:15` 對「國語」硬編碼路由至 `vmax-teaching-skills-chatgpt-work`，未偵測已安裝之平台入口（如 `vmax-teaching-skills-antigravity`）。<br>2. `vmax-ai-os/routing.py:4-5,42` `audit_only()` 只要命中「只檢查…」，即完全壓制 `production()`，導致「只檢查簡報，同時製作學習單」這類複合需求遺漏製作技能。 |
| **推測／已觀察風險（5 項）** | 1. `vmax-teaching-skills` CI（`.github/workflows/validate-repository.yml`）僅跑 `ubuntu-latest`，缺少 `windows-latest` 驗證（儘管含 `.ps1` 同步腳本）。<br>2. `vmax-ai-os/vmax.py:55` 顯示技能升級目標為 `1.8`，與 OS／鎖檔／README 的 `1.9.2` 並存且無獨立技能 `VERSION` 檔。<br>3. `output-manifest.schema.json` 僅檢查 `RENDER_VERIFIED` 的字串長度，缺少實體檔案存在性與雜湊的 CLI 驗收。<br>4. `core.py:health()` 未檢查多平台 Launcher（如 `antigravity` + `codex`）同時存在同一目錄的衝突風險。<br>5. `core.py:48` `memory_access` 對唯讀查詢 `search` 亦要求 `.write.lock`，在殘留鎖檔情境下會連帶阻斷搜尋。 |
| **通過驗證之核心防護** | OS 層級寫入鎖（`msvcrt.locking`）、殘留鎖安全復原與未知鎖拒絕、並行 `done` 序列化防重複完成、`done` 學生個資與空證據攔截、`sync` 跨技能 `VMAX-RULE` 衝突整批中止、`backup`/`recover` 路徑穿越阻擋、`vmax-teaching-skills` 87 項契約測試與可攜包建置驗證。 |
| **尚未驗證事項** | Google Drive `00_Runtime_State` 遠端讀寫與真實 `HOLD` 跨日續作、實際生圖工具／Canva／Codex／ChatGPT Work 線上平台端到端執行（本環境為離線獨立測試且不接入外部調度器）。 |

---

## 1. 現有測試與 CI 機制健檢

### 1.1 實測結果
- **`vmax-ai-os` (`24e9db3`)**：
  - 執行 `python test.py`：**13 個階段（`OK` 至 `1.9.2 OK`）全部通過**，耗時 45 秒（exit code `0`）。
  - Windows 無符號連結權限時會自動降級：`Symlink creation unavailable, testing simulated link`。
  - CI（[`.github/workflows/test.yml`](../../.github/workflows/test.yml)）：已涵蓋 `ubuntu-latest` 與 `windows-latest`（Python 3.13），執行 `python test.py`。
- **`vmax-teaching-skills` (`745ffac`)**：
  - 執行 `python scripts/validate_repository.py`：**`Repository validation passed`**（exit code `0`，零第三方套件依賴）。
  - 未安裝 `requirements-dev.txt` 直接跑 `python -m unittest discover -s tests -p "test_*.py"` 時，51 個測試中有 12 項因缺少 `jsonschema`、`fontTools`、`PyYAML` 而 `ImportError`/`ModuleNotFoundError`。
  - 建立獨立虛擬環境安裝 `requirements-dev.txt` 後重新執行：`Ran 87 tests in 87.639s -> OK`（exit code `0`）。
  - CI（`vmax-teaching-skills/.github/workflows/validate-repository.yml`）：僅設定 `runs-on: ubuntu-latest`（Python 3.12），**未涵蓋 `windows-latest`**，無法自動驗證 PowerShell 同步腳本（`scripts/sync_codex_skills.ps1`、`scripts/enable_codex_skill_auto_sync.ps1`）與 Windows 路徑行為。

### 1.2 最小可行改善
- 在 `vmax-teaching-skills/.github/workflows/validate-repository.yml` 加入 `windows-latest` matrix（至少執行 `validate_repository.py` 與核心 `unittest`）。

---

## 2. 技能安裝、載入、路由與版本辨識測試

### 2.1 實測結果（`T01`–`T06`）
- **安裝與自訂保留（`T01`）**：`check` → `install` → `health` → `discover` → `doctor` 均正常（exit `0`）；修改 `vmax-review/SKILL.md` 後 `check` 正確輸出 `保留自訂或未知版本`；由 `baseline/vmax-review/v11.txt` 升級時自動建立 `vmax-backup-*`，`restore --apply` 可還原。
- **版本辨識（`T02`，推測／已觀察風險）**：`vmax.py:55` 輸出 `可升級至 1.8（現行技能版）`，而 `core.py:54` 鎖檔與 `README.md` 為 `VMAX-1.9.2`；`vmax-ai-os` 技能目錄無獨立 `VERSION` 檔。`vmax-teaching-skills` 則有 `VERSION`（`0.5.16`）與 `.codex-plugin/plugin.json` 一致性檢查，並由 `validate_repository.py` 驗證。
- **跨倉技能載入（`T03`）**：將 `vmax-teaching-skills` 的 29 個技能與 `vmax-teaching-skills-antigravity` 複製到 `.agents/skills/` 後，`vmax.py health` 與 `discover` 正確辨識全部 **30 個技能**（`health issues=0`）。
- **國語路由硬編碼（`T04`，已重現缺陷）**：
  - 檔案位置：`vmax-ai-os/routing.py:15`
  - 現象：僅安裝 `vmax-teaching-skills-antigravity` 時，執行 `python vmax.py route <proj> "製作國小國語第三課簡報"`，輸出：
    ```text
    快速 ｜ vmax-teaching-skills-chatgpt-work
    未偵測到 vmax-teaching-skills-chatgpt-work 請核對目錄或提供技能原文
    ```
  - 影響：在 Antigravity、Codex、Claude、Gemini 等非 ChatGPT Work 平台上路由必報缺件。
- **混合指令遭 `audit_only()` 壓制（`T05`，已重現缺陷）**：
  - 檔案位置：`vmax-ai-os/routing.py:4-5, 42`
  - 現象：執行 `python vmax.py route <proj> "只檢查這份高中地理簡報，同時製作學習單"`，輸出 `快速 ｜ vmax-review`，完全遺漏 `製作學習單` 對應技能。
- **可攜包建置與驗證（`T06`）**：`build_portable_bundle.py --target antigravity` 與 `--target gemini` 建置後，`verify_portable_bundle.py` 均通過（`Bundle integrity passed: antigravity 0.5.16`、`gemini 0.5.16`）。

### 2.2 最小可行改善
- `routing.py:15`：依 `skills` 目錄中實際存在的入口技能動態選擇（優先比對 `vmax-teaching-skills` 或 `vmax-teaching-skills-*` 已安裝者，無則回退預設名稱）。
- `routing.py:42`：僅當查詢不含明確製作動詞（`製作|產出|設計|建立`）或「只檢查」位於獨立且無後續製作子句時才抑制 `production()`。

---

## 3. 任務中斷、跨程序續作及失敗復原測試

### 3.1 實測結果（`T07`–`T09`, `T11`）
- **殘留鎖檔復原（`T07`）**：寫入 `VMAX-1.9.2 999999\n` 模擬程序崩潰殘留 `.write.lock` 後，`add --apply` 正確阻斷（`有殘留或舊版鎖檔，請先執行 unlock 檢查`）；`unlock` 預覽不刪檔；`unlock --apply` 清除鎖檔並恢復寫入。
- **未知／空鎖檔保護（`T08`）**：空 `.write.lock` 或非 `VMAX-1.9.2 <pid>` 格式均被 `unlock --apply` 拒絕移除（`無法驗證舊版或未知鎖檔，未移除`）。
- **活體鎖保護與寫入排隊（`T09`）**：子程序持有 `.write.guard`（Windows `msvcrt.locking`）期間，`unlock --apply` 立即失敗（`記憶目錄使用中，請稍後再試`），而並行 `add --apply` 等待鎖釋放後成功寫入（實測等待 `1.37s`）。
- **備份與還原安全（`T11`）**：`backup` → `recover` 至新目錄成功且檔案完整；還原至既有目錄遭拒；含 `../evil.md` 的惡意 ZIP 遭拒（`不支援的路徑`）。
- **唯讀查詢受鎖檔連帶影響（推測／已觀察風險）**：`core.py:48` 將 `index`、`search` 納入需鎖定清單，若遇殘留 `.write.lock` 會使唯讀搜尋一併失敗。

### 3.2 最小可行改善
- 將 `search` 的只讀查詢與 `index` 重建分離：若索引已最新且不寫入 SQLite，允許不取 `.write.lock` 直接唯讀查詢。

---

## 4. 成果檔案、核准版本、完成證據及交付狀態驗證

### 4.1 實測結果（`T12`–`T13`）
- **專案步驟證據與個資閘門（`T12`）**：`project.py done --apply` 正確攔截含學生資料（`學號: 12345`）、空白證據與跳步回報（均 exit `1`）。
- **交付清單實體檔案驗證缺口（`T13`，推測／已觀察風險）**：
  - 使用 `jsonschema.Draft202012Validator` 實測 `vmax-teaching-skills/core/schemas/vmax/output-manifest.schema.json`：將 `status` 設為 `APPROVED`、`outputs[0].status` 設為 `RENDER_VERIFIED`，並填入不存在的 `asset_ref: "nonexistent/phantom.png"` 與 `verification_report_ref: "nonexistent/phantom-qa.json"`，**Schema 驗證仍通過（`SCHEMA_PASSED`）**。
  - 目前倉庫僅有 `validate_presentation.py` 驗證簡報結構，尚無 CLI 工具檢查 `OUTPUT_MANIFEST` 中 `RENDER_VERIFIED` 指向的實體圖檔與報告是否存在。

### 4.2 最小可行改善
- 在 `vmax-teaching-skills/scripts/` 新增輕量 `verify_output_manifest.py`（或擴充現有驗證腳本），當 `status == RENDER_VERIFIED` 時檢查 `asset_ref` 與 `verification_report_ref` 實體檔案存在且非空。

---

## 5. 跨 Agent 任務交接與重複執行風險

### 5.1 實測結果（`T10`, `T14`–`T15`）
- **並行重複完成同一步驟（`T10`）**：同時啟動兩個 `done "P01｜1｜..." --apply` 子程序，受 `memory_access` 序列化保護，實測**恰好 1 個成功（`rc=0`）、1 個被拒（`rc=1`，`請依序提供目前步驟編號與成果證據`）**，未發生覆寫或重複計步。
- **跨專案交接規則衝突（`T14`）**：`proj_a` 匯出 `偏好:語言=英文` 並 `sync` 至已有 `VMAX-RULE 全域｜語言=繁體中文` 的 `proj_b`，`sync --apply` 正確偵測衝突並整批取消（`proj_b/vmax-notes/ledger.md` 未建立，零部分寫入）。
- **多平台 Launcher 共存無告警（`T15`，推測／已觀察風險）**：同時將 `vmax-teaching-skills-antigravity` 與 `vmax-teaching-skills-codex` 放入 `.agents/skills/` 執行 `vmax.py health`，僅輸出 `已掃描`，未提示跨平台同用途入口重複註冊風險。

### 5.2 最小可行改善
- 在 `core.py:health()` 對 `vmax-teaching-skills-*` 多重入口共存輸出警告，提醒單一工作區僅保留一個平台入口。

---

## 6. 可自動執行的回歸測試案例

已建立獨立可執行的 `unittest` 回歸套件：[`test_regression_2027.py`](test_regression_2027.py)。

執行方式（於 `vmax-ai-os` 根目錄）：
```bash
python -m unittest docs/reliability-2027/antigravity/test_regression_2027.py -v
```
- 涵蓋 7 個自動化案例：殘留鎖復原與未知鎖拒絕、活體鎖阻斷 `unlock`、並行 `done` 防重複、學生個資與空證據攔截、`sync` 規則衝突原子中止，以及 2 個標記 `@unittest.expectedFailure` 的已重現缺陷護欄（`T04`、`T05`）。
- 實測結果：`Ran 7 tests in 4.5s -> OK (expected failures=2)`。

---

## 7. 未來導入 Muse 或其他調度工具的必要條件（本階段不安裝、不串接）

1. **平台感知的技能路由**：修正 `routing.py:15` 硬編碼，讓調度器依目標環境實際安裝的 Launcher 或 `vmax-teaching-skills` 規範名稱分派，避免跨 Agent 必報缺件。
2. **結構化 CLI 輸出（`--json`）與明確結束碼**：目前 `vmax.py` 多數指令僅輸出中文人類可讀文字；未來由 Muse 調度時，建議為 `route`、`health`、`resume`、`unlock`、`done` 提供 `--json` 模式，避免解析脆弱的中文訊息。
3. **唯讀查詢免寫入鎖**：`search` 與 `resume` 應可不依賴 `.write.lock` 執行，防止單一寫入異常阻斷調度器查詢任務狀態。
4. **交付物實體存在性閘門**：Muse 判定任務完成前，必須有確定性腳本驗證 `output-manifest.json` 內 `RENDER_VERIFIED` 指向的實體檔案存在，不能僅依賴 JSON Schema 字串檢查或 Agent 口頭回報。
5. **單一寫入者與樂觀鎖版本號（`runtime_revision`）**：若未來 Muse 與其他 Agent 共用 `vmax-notes/` 或 Google Drive `00_Runtime_State`，需確保寫入端檢查單一活躍 Launcher 並核對 `runtime_revision`，避免舊狀態覆蓋新核准。
