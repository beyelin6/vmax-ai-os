# V-MAX Reliability Lab 2027｜Phase 5.2 Gemini 獨立字形、直式注音與視覺品質驗收

**驗收定位**：獨立第三方視覺與教材品質驗收（非 Codex 重跑，非重新開發，未修改核心程式或正式技能）。
**驗收日期**：2026-12-31（UTC+8）
**驗收分支**：`diagnosis/gemini-visual-2027`（基準 `dev/reliability-2027`）

## 一、核對之遠端提交（實際讀取 SHA）

| 倉庫 | 分支 | 實際讀取最新 HEAD | 任務說明之已知實測提交 | 備註 |
| :--- | :--- | :--- | :--- | :--- |
| `beyelin6/vmax-ai-os` | `dev/reliability-2027` | `d1c7d78014f78258c6c06a1098fb63efb73a34b6` | `062ad67acdd43b684058df361b77449063519d2e` | 遠端 HEAD 已前進 1 commit（補齊 Phase 5.2 合成證據、限制與 P32 交接），兩者皆納入追溯 |
| `beyelin6/vmax-teaching-skills` | `dev/reliability-2027` | `f1096936e97de4401d092dd112603f86c7ae63ab` | `f1096936e97de4401d092dd112603f86c7ae63ab` | 與已知實測提交一致 |

## 二、獨立驗收結論（三層放行判定，嚴格區分）

| 關卡 | 判定 | 關鍵依據 |
| :--- | :---: | :--- |
| **1. Phase 5.3 真實單頁試驗（第八課 P32）** | **條件式 GO（待補真實原圖）** | 合成樣本 P0 問題為 **0**，直式注音、聲調與三字臺灣字形／部件標色皆符合規範；惟缺少核准之真實 `L08_P32_native.png`（及可驗證底圖或透明層範圍），須取得原圖後方可執行實測。 |
| **2. 六張獨立代表頁試行** | **NO-GO（暫緩）** | 真實水彩底圖接縫、螢光筆對比（GV-P1-01）、遮罩最小化（GV-P1-02）及標楷體融入水彩畫風之協調性尚未經真實單頁驗證。 |
| **3. 全課批次製作** | **NO-GO（阻擋）** | 須先完成真實 P32 單頁驗收與六張獨立代表頁教師確認，並補齊真實教材評分與工時量測。 |

## 三、已實際檢視圖片與核心發現統計

本次已**實際開啟並目視檢視**全部 8 張指定 PNG，且獨立核對 SHA-256 與 `assets.json` 完全相符（8/8 MATCH）：

1. `sample.png`（1040×264，RGB）— PASS（三字與直式注音、部件標色清晰無誤）
2. `tone-preview.png`（770×338，RGB）— PASS（1–3 符、陰平省略、二三四聲右上、輕聲點置首符正上）
3. `synthetic.png`（2560×1440，RGB）— PASS（修補前刻意置入 `扯 ㄔㄜˋ`）
4. `patch/patched.png`（2560×1440，RGB）— PASS（修補後 `扯 ㄔㄜˇ` 清晰無殘影）
5. `patch/compare.png`（588×192，RGBA）— PASS（獨立核對左圖等於 `synthetic.png` 裁切、右圖等於 `patched.png` 裁切）
6. `patch/diff.png`（2560×1440，L）— PASS（實際變動框 `29×29`，482 px，遮罩外 0 px）
7. `patch/mask.png`（2560×1440，L）— PASS（標記 P1 提醒：允許框 `288×192` 遠大於實際變動區 `29×29`）
8. `highlight-preview.png`（415×210，RGB）— PASS（標記 P1 提醒：文字完全可讀且墨跡零變動，但淡黃底 `#fff0bc` 與米白底 `#fff8e9` 對比僅 **1.08:1**）

**問題分級統計**：**P0：0 件**｜**P1：3 件**｜**P2：4 件**（詳見 [FINDINGS.md](FINDINGS.md)）

## 四、架構與美感保護判定（分開評估）

- **架構合理性：PASS** — 核對 `vmax-teaching-skills`（`f1096936...`）`skills/vmax-image-renderer/SKILL.md` 僅新增局部文字候選接入段，明確要求沿用 AI 原生圖像、三段確認與既有批次授權，禁止將整頁轉為固定排版；`visual_precision.py` 亦不呼叫生成模型、不改寫原檔。
- **實際教材美感：NOT_RUN** — 本次所有樣本皆為素色米白底合成圖（`SYNTHETIC`），**不得**用來宣稱真實水彩教材美感已通過驗收。

## 五、雙權重品質評估適用說明（Phase 5 規格）

保留 `phase5-quality-spec/QUALITY-RUBRIC.md` 之兩套權重（原始：30/20/15/15/10/10；Gemini 建議：30/20/15/12/10/13）及 **G1–G7 重大缺陷一票否決門檻**。因目前無真實完整教材，本次**不計算亦不虛構**完整教材百分制總分，僅就已檢視之單項能力標註 `PASS / FAIL / BLOCKED / NOT_RUN`。

## 六、報告目錄

- [ZHUYIN-AUDIT.md](ZHUYIN-AUDIT.md) — 教育部規範查核、直式注音與聲調／輕聲位置獨立驗收
- [GLYPH-AUDIT.md](GLYPH-AUDIT.md) — 臺灣國字標準字形（DFKai-SB 5.02）與形近字部件標色驗收
- [VISUAL-PATCH-AUDIT.md](VISUAL-PATCH-AUDIT.md) — 局部文字修補視覺品質、螢光筆對比與原生美感保護審查
- [FINDINGS.md](FINDINGS.md) — P0／P1／P2 問題清單與最小修正建議
- [PHASE5.3-CHECKLIST.md](PHASE5.3-CHECKLIST.md) — 真實 P32 最小驗收清單與六類代表頁分工矩陣
- [EVIDENCE.jsonl](EVIDENCE.jsonl) — 機器可讀之逐項檢查紀錄、SHA-256 與判斷證據
