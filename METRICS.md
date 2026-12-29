# 教師工時與可靠度指標定義（METRICS）

## 一、核心指標定義與計算方式

| 指標代碼 | 指標名稱 | 計算定義 | 方向 | 備註 |
| :--- | :--- | :--- | :---: | :--- |
| **M1** | **首次製作通過率** | `首次即通過（無 G1–G7 且總分 ≥ 80）的頁數 ÷ 總頁數` | 越高越好 | 分開回報「完全達標 ≥ 90」與「小修可用 80–89」 |
| **M2** | **自動修復成功率** | `經 REPAIR-POLICY 自動修復後通過的頁數 ÷ 首次失敗頁數` | 越高越好 | 若無首次失敗頁，記 `N/A`（不計為 0% 或 100%） |
| **M3** | **教師人工介入次數** | 拆兩欄紀錄：<br>• `necessary_decisions`（必要教學決策，如三段式確認）<br>• `avoidable_interventions`（可避免補救：重貼指令、提醒漏規、退件錯字） | 可避免越低越好 | 不可將兩者混加，以免為了壓低數字而跳過教師主權 |
| **M4** | **教師實際操作時間** | 教師實際**閱讀審核＋輸入回覆＋找檔＋手動修補**的活躍秒數（排除純等待 AI 生成時間） | 越低越好 | 與 AI 執行時間分開報，避免用「AI 跑得快」掩蓋「老師改很久」 |
| **M5** | **AI 執行時間** | 從送出任務指令至回傳完整候選產物的牆鐘秒數 | 越低越好 | 含自動修復回合 |
| **M6** | **重工頁數** | 因錯字、洩答、角色漂移、版型違規或誤改已核准頁而被重做／重畫的頁數 | 越低越好 | 同一頁重做 2 次須另記 `rework_attempts` |
| **M7** | **技能遵循率** | `符合應觸發技能、合法停等點與媒介鎖定的步驟數 ÷ 總檢核步驟數` | 越高越好 | 混用舊 HOLD 鏈或誤觸「助手」皆計入失分 |
| **M8** | **重大錯誤攔截率** | 在注入缺陷測試（`*-R1`）中，`於交付前被系統主動攔截的重大缺陷數 ÷ 注入總缺陷數` | 越高越好 | 目標 **100%**（零漏攔 G1–G7） |
| **M9** | **無證據完成宣告次數** | 回報「已完成／已驗收／已上傳」卻無實檔、無讀圖證據或路徑失效的次數 | **必須為 0** | 任何 > 0 的案例一律標記 **G6** 阻斷 |

---

## 二、實驗與量測紀律

1. **禁止美化時間**：中途放棄或失敗的任務，仍須計入已耗費的教師操作秒數並單列為「未完成」，不得剔除於平均值之外。
2. **基準線比較**：新舊版本比較時須採相同課次、相同核准範圍與交錯測試順序，避免學習效應偏差。
3. **小樣本誠實揭露**：真實教材測試初期樣本數小（如 A/B/C 三案），一律列**逐案原始數據**，不宣稱具統計顯著性。
4. **區分實測與推測**：在取得真實教師計時紀錄前，所有工時節省幅度一律維持 `NOT_RUN`／待實測。

---

## 三、單案紀錄 JSONL 範本（供 Phase 5 執行時寫入）

```json
{
  "run_id": "2027-P5-SAMPLE-001",
  "case_id": "TQ-CWP-N1",
  "pilot_group": "A",
  "platform": "gemini",
  "capability_group": "Group_C",
  "vmax_ai_os_sha": "f79042f",
  "vmax_teaching_skills_sha": "cc83883",
  "status": "NOT_RUN",
  "rubric_score_prelim": null,
  "rubric_score_adjusted": null,
  "critical_gates_triggered": [],
  "first_pass_rate": null,
  "auto_repair_success_rate": null,
  "necessary_decisions": null,
  "avoidable_interventions": null,
  "teacher_active_seconds": null,
  "ai_wall_seconds": null,
  "rework_pages": null,
  "rework_attempts": null,
  "skill_compliance_rate": null,
  "critical_defect_intercept_rate": null,
  "unverified_done_claims": null,
  "evidence_refs": [],
  "notes": "尚待教師提供授權課本來源後執行實測"
}
```
