# Phase 4 實作規格與驗收案例（REL-005 至 REL-008）

本文件依 Phase 3 授權範圍整理 REL-005 至 REL-008 之最小可行實作規格與可自動化驗收案例，供下一階段實作；本階段不全面修改相關模組。

---

## REL-005｜實際交付成果與證據驗證

### 問題與缺口
- `vmax-teaching-skills/core/schemas/vmax/output-manifest.schema.json` 目前僅驗證 `RENDER_VERIFIED` 條目的 `asset_ref` 與 `verification_report_ref` 為非空字串（`minLength: 1`），未驗證實體檔案是否存在、非空及 SHA-256 是否與紀錄一致。
- `vmax-ai-os/project.py` `done` 僅保存純文字證據字串，未核對引用之本地產出檔存在性。

### 最小實作規格
1. 在 `vmax-teaching-skills/scripts/` 新增 `verify_output_manifest.py`（單檔無外部重依賴，或僅用 `jsonschema`）：
   - 讀取 `output-manifest.json` 並先通過 Schema 驗證。
   - 若 `status == "APPROVED"` 或任一 `outputs[i].status == "RENDER_VERIFIED"`：
     - 驗證 `asset_ref` 與 `verification_report_ref` 解析後位於允許之輸出目錄內（無路徑穿越）。
     - 驗證實體檔案存在、大小 `> 0`；若 manifest 含 `sha256`，比對實際雜湊。
   - 回傳結構化 JSON 與明確退出碼（`0` 通過、`1` 缺檔或雜湊不符）。
2. 不強制修改舊版純文字 `project.py done`，僅於正式交付包驗證入口呼叫。

### 驗收案例
- `RENDER_VERIFIED` 指向不存在的 `phantom.png` → 必須失敗（exit `1`、`ASSET_MISSING`）。
- `RENDER_VERIFIED` 指向存在且雜湊相符的圖檔與 QA 報告 → 通過（exit `0`）。
- `HANDOFF_READY` 允許無實體圖檔（exit `0`）。

---

## REL-006｜`resume` 與教學 Checkpoint、核准版本整合

### 問題與缺口
- `vmax-ai-os/project.py` `resume` 僅顯示 `vmax-notes/projects/<ID>.json` 的文字步驟，未與 `vmax-teaching-skills/schemas/portable-checkpoint.schema.json`、`hold-event.schema.json` 及 `approval_scope` 版本比對連動。

### 最小實作規格
1. 於 `project.py` 新增選配參數 `--checkpoint <path>`（不改變未傳此參數時的原有行為）：
   - 驗證 checkpoint JSON 符合 `portable-checkpoint.schema.json`。
   - 檢查 `approval_scope` 指向的教材檔案與 `revision`／`sha256` 是否一致；若遺失或雜湊不符，將 `resume` 狀態標為 `BLOCKED` 並回傳非零退出碼。
   - 若存在未決 `HOLD`（`hold-event.schema.json`），阻止自動推進下一階段。

### 驗收案例
- 核准檔案 `LKB.md` 被修改導致 SHA-256 與 `approval_scope` 不符 → `resume --checkpoint` 輸出 `BLOCKED` 並退出 `1`。
- `HOLD` 處於 `OPEN` 狀態 → `resume --checkpoint` 標示等待教師決定，不得進入下一步。

---

## REL-007｜專門技能自然語言分流

### 問題與缺口
- 目前 `routing.py` 僅針對少數固定關鍵字（如「親師手冊 + 美化」、「國語」、「社會」、「家長日」）分流，其餘多數專門技能（如 `prestudy-worksheet`、`postlesson-short-writing-worksheet`、`character-group-visual-comparison`）未納入規則或只能靠 3 字元 description 模糊比對。

### 最小實作規格
1. 在 `routing.py` 建立資料驅動的意圖對照表（映射關鍵詞組 → 專門技能名稱），優先從已安裝技能清單驗證存在性。
2. 維持明確語意優先於模糊 3 字元比對，並對未安裝的選配專門技能保留降級提示。

### 驗收案例
- 「製作課前預習單」→ 優先對應 `prestudy-worksheet`（若已安裝）。
- 「製作課後短文學習單」→ 對應 `postlesson-short-writing-worksheet`。
- 「形近字與多音字比較頁」→ 對應 `character-group-visual-comparison`。

---

## REL-008｜Windows CI、版本辨識及其他工程風險

### 問題與缺口
1. `vmax-teaching-skills/.github/workflows/validate-repository.yml` 僅於 `ubuntu-latest` 執行，未涵蓋 `windows-latest`（無法自動驗證 `.ps1` 與 Windows 路徑／編碼行為）。
2. `vmax-ai-os/vmax.py:55` 顯示技能升級目標為 `1.8`，與 OS／鎖檔／README 的 `1.9.2` 並存，缺少機器可讀的技能版本標記。
3. `vmax-ai-os/core.py:48` 將唯讀 `search` 納入 `.write.lock` 保護，殘留鎖檔會連帶阻斷查詢。

### 最小實作規格
1. 於 `vmax-teaching-skills/.github/workflows/validate-repository.yml` 新增 `os: [ubuntu-latest, windows-latest]` matrix，並在 Windows runner 執行 `pwsh -NoProfile -File scripts/sync_codex_skills.ps1 -DryRun` 煙霧測試。
2. 為 `vmax-ai-os/core.py` 補上唯讀查詢路徑（`search` 僅在索引需重建時取寫入鎖）。
3. 統一版本標記說明文件或於 `vmax-ai-os` 根目錄補上機器可讀 `VERSION` 檔。

### 驗收案例
- Windows CI runner 成功執行 `validate_repository.py`、`unittest` 與 `sync_codex_skills.ps1 -DryRun`。
- 存在殘留 `.write.lock` 時，`vmax.py search`（索引未過期情況下）仍可正常讀取結果，而 `add --apply` 仍被阻斷。
