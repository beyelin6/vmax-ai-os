# V-MAX Reliability Lab 2027｜Phase 4 最終獨立工程驗收報告（Antigravity）

- **驗收分支**：`diagnosis/antigravity-phase4-2027`（基於 `dev/reliability-2027` @ `ca5909ebf5a9dd49fbe3807907863527d1cd0f6d`）
- **關聯教學技能庫**：`vmax-teaching-skills` `dev/reliability-2027` @ `8a854c298a93e61f046c35c757606eda2c37c52a`
- **執行環境**：`Windows-11-10.0.26300-SP0`、Python `3.15.2`（乾淨虛擬環境安裝 `requirements-dev.txt` 與 `requirements-phase4.txt`）；未修改核心程式、未合併 `main`、未操作正式 Google Drive、未安裝 Muse。
- **元資料紀錄**：[`repro_meta.json`](repro_meta.json)

---

## 一、驗收結論（Go / No-Go）

- **結論：建議進入 Phase 5（`GO`）**。
- **理由**：Codex 所交付之 Phase 4（REL-005～008）已可在本機獨立完整重現，包含 **Benchmark 1.2 `17/17` 通過**、全部 14 項重現測試退出碼皆為 `0`，且 6 組反向驗收測試（`adversarial_phase4.py`）全數攔截預期缺陷並通過。未發現阻斷進入 Phase 5 之工程缺陷。

---

## 二、獨立重現測試結果（14 項全數 `PASS`）

| 測試項目 | 判定 | 退出碼 | 實測摘要 | 原始紀錄 |
|---|---|---|---|---|
| AI OS 核心測試（`test.py`） | **PASS** | `0` | 13 階段 `OK`～`1.9.2 OK`（Windows 使用模擬連結） | [repro_os_core.txt](repro_os_core.txt) |
| Antigravity 原始回歸（7 項） | **PASS** | `0` | 5 passed, 2 expectedFailure（歷史基線） | [repro_ag_reg.stderr.txt](repro_ag_reg.stderr.txt) |
| Phase 3 回歸測試（8 項） | **PASS** | `0` | 8/8 OK | [repro_phase3_tdd.stderr.txt](repro_phase3_tdd.stderr.txt) |
| Phase 3 基準回歸（7 項） | **PASS** | `0` | 7/7 OK | [repro_phase3_bench.stderr.txt](repro_phase3_bench.stderr.txt) |
| Phase 3.1 回歸測試（4 項） | **PASS** | `0` | 4/4 OK | [repro_phase3_1_tdd.stderr.txt](repro_phase3_1_tdd.stderr.txt) |
| Phase 3.1 基準回歸（7 項） | **PASS** | `0` | 7/7 OK | [repro_phase3_1_bench.stderr.txt](repro_phase3_1_bench.stderr.txt) |
| Benchmark 1.0 | **PASS** | `0` | **12/12 PASS** | [repro_b1_0.jsonl](repro_b1_0.jsonl) |
| Benchmark 1.1（Codex 版） | **PASS** | `0` | **16/16 PASS** | [repro_b1_1_codex.jsonl](repro_b1_1_codex.jsonl) |
| Benchmark 1.1（Antigravity 版） | **PASS** | `0` | **12/12 PASS** | [repro_b1_1_ag.jsonl](repro_b1_1_ag.jsonl) |
| **Benchmark 1.2** | **PASS** | `0` | **17/17 PASS（獨立重現成功）** | [repro_b1_2.jsonl](repro_b1_2.jsonl) |
| 教學庫結構檢查（`validate_repository.py`） | **PASS** | `0` | `Repository validation passed` | [repro_teaching_validate.txt](repro_teaching_validate.txt) |
| 教學庫單元測試（87 項） | **PASS** | `0` | 87/87 OK | [repro_teaching_unittest.stderr.txt](repro_teaching_unittest.stderr.txt) |
| Windows 同步與客製保護（`sync_isolated.py`） | **PASS** | `0` | 9/9 OK | [repro_teaching_sync.stderr.txt](repro_teaching_sync.stderr.txt) |
| Phase 4 遠端證據驗證（`verify_remote.py`） | **PASS** | `0` | `Verified 26 files and 13 runs` | [repro_phase4_verify_remote.txt](repro_phase4_verify_remote.txt) |

---

## 三、REL-005 至 REL-008 反向驗收結果（[`adversarial_phase4.py`](adversarial_phase4.py)）

| 編號 | 反向驗收情境 | 實測結果 | 判定 |
|---|---|---|---|
| **REL-005** | 不存在／0-byte／毀損 PNG 檔 | 依序遭 `ASSET_MISSING`、`ASSET_SIZE`、`FORMAT_INVALID` 攔截；合法 PNG 且 lineage/SHA/回條相符回傳 `VERIFIED` | **PASS** |
| **REL-005** | SHA-256 不符、QA `FAIL`、課次綁定錯誤、教師未核准、`HANDOFF_READY` 冒充交付 | 全數阻斷（exit `1`），`HANDOFF_READY` 不回傳 `VERIFIED` | **PASS** |
| **REL-005** | `drive:` 雲端、`https://` 外部引用、`../` 路徑穿越、Windows 絕對路徑 | 全數遭 `UNVERIFIED_REFERENCE` / `UNSAFE_PATH` 阻斷 | **PASS** |
| **REL-006** | 重複執行 `resume --checkpoint`、核准資產遭竄改、短指令「確認」無確認範圍 | 重複 `resume` 具冪等性；竄改 `LKB.md` 觸發 `APPROVED_ASSET_CHANGED`；無確認範圍輸入「確認」回傳 `CONFIRMATION_SCOPE_REQUIRED` 與 `approval_granted: false`（不跳過教師確認） | **PASS** |
| **REL-007** | Gemini 12 句教師短指令（含國語、預習單、短文單、社會簡報缺件、MV 缺件、數學缺件、無上下文短指令） | 12/12 完全符合預期退出碼（`0`、`1`、`8 CONTEXT_REQUIRED`）與技能分流 | **PASS** |
| **REL-008** | 存在殘留 `.write.lock` 時執行唯讀 `search` | `search` 正常回傳結果（exit `0`），不修改 `vmax-notes/` 目錄檔案亦不移除 `.write.lock` | **PASS** |

---

## 四、Gemini 教材品質規格（8 份文件唯讀審查）

審查對象：`origin/diagnosis/gemini-quality-2027` 根目錄之 `README.md`、`QUALITY-RUBRIC.md`、`TEST-CASES.md`、`VISUAL-QA.md`、`REPAIR-POLICY.md`、`CROSS-MODEL-TEST.md`、`RULE-OPTIMIZATION.md`、`METRICS.md`。

1. **與 Phase 4 機制銜接**：`QUALITY-RUBRIC.md`（G4/G5/G6）與 `VISUAL-QA.md` 的頁級 QA JSON 可直接作為 `evidence.py` `verify-delivery` 的上游人工／VLM 審查輸入；`verify-delivery` 負責確定性的實體檔案與雜湊閘門，Gemini 規格負責 `evidence.py` 無法辨識的「內容正確性、繁體筆畫／直式注音、美感與教學適齡性」。
2. **規則一致性與潛在衝突**：未發現與 Phase 4 互相矛盾之處。惟需注意兩點：
   - `QUALITY-RUBRIC.md` 同時列有「初步權重（15/10）」與「建議微調權重（12/13）」，Phase 5 應**雙欄並列記錄**，實測後再決定基準。
   - `REPAIR-POLICY.md` 第 3 項「AI 插畫底圖＋精確文字層」雖維持滿版 AI 視覺，但在正式工作流中仍屬輸出型態微調，進入自動修復前應取得教師確認，避免誤觸 G7。
3. **未執行測試誠實標記**：所有 8 份文件均明確將未實測項目標為 `NOT_RUN` / `null`，未將未執行測試誤判為通過。
4. **三段式確認與 AI 原生美感**：G5 禁止跳過教師確認、G7 嚴禁擅自退回傳統 PPT，完整保留教師主權與 AI 原生圖像美感。
5. **教師工時與自動修復邊界**：`METRICS.md` 區分「必要教學決策」與「可避免補救介入」，活躍秒數排除等待 AI 時間且計入失敗任務；`REPAIR-POLICY.md` 鎖定 `LOCKED_PASS` 頁與重試上限（2–3 次），防止過度修復。
6. **安全整合方式（不直接合併分支）**：
   - `origin/diagnosis/gemini-quality-2027` 覆寫了倉庫根目錄 `README.md` 且包含舊診斷樹快照，**不可直接 `git merge`**。
   - 建議在 `dev/reliability-2027` 下執行唯讀匯出，將 8 份文件複製至 `docs/reliability-2027/phase5-quality-spec/`（該分支原 `README.md` 改存為 `docs/reliability-2027/phase5-quality-spec/README.md`），完全不影響主倉庫根目錄 `README.md`。

---

## 五、四分類總結與非阻斷待辦

| 分類 | 項目 |
|---|---|
| **PASS** | 14 項獨立重現測試（含 Benchmark 1.2 17/17、教學庫 87/87、同步 9/9、遠端驗證 26 檔）＋ 6 項 REL-005～008 反向驗收測試。 |
| **FAIL** | **0 項阻斷問題**。非阻斷觀察：`verify-delivery` 屬離線確定性契約檢查，無法驗證本機自簽回條的真實簽署人身分或圖像內容錯字（須由 Phase 5 教師抽查與 VLM QA 補足）。 |
| **BLOCKED** | 0 項。 |
| **NOT_RUN** | 真實付費模型端到端生圖、正式 Google Drive `00_Runtime_State` 遠端讀寫、真實授權課本 A/B/C 實測及教師活躍秒數計時（留待 Phase 5）。 |

### Phase 5 前仍需處理之必要依賴
1. 依上述安全整合方式，將 Gemini 8 份規格匯入 `docs/reliability-2027/phase5-quality-spec/`。
2. 於 Phase 5 紀錄表同時保留 `rubric_score_prelim` 與 `rubric_score_adjusted` 兩欄權重。
3. 備妥合法授權之國小國語／社會教材來源與真實教師操作計時工具。
4. 若 Phase 5 納入複習歌 MV 或社會簡報，須預先確認目標環境是否已安裝 `edu-song-mv-studio` 與 `vmax-social-slides`（否則系統將依 `MISSING` 正確阻斷）。
