# 與既有工作流程整合

[教學 renderer](https://github.com/beyelin6/vmax-teaching-skills/blob/f1096936e97de4401d092dd112603f86c7ae63ab/skills/vmax-image-renderer/SKILL.md) 接續 core/governance/chinese-visual-presentation-workflow.md 和 continuous-batch-repair-policy.md。先檢查字音、來源及當前核准範圍。保留課程內容、視覺設計、代表頁三段確認；已有批次核准且未超出範圍時不重問。

1. 依原生圖像流程取得代表頁。教師決策、待修說明、圖像引用與文字核准依既有記錄。外部工具缺件時交接，不能假造讀取或修補。
2. 已有 output manifest 時以其原始 SHA、課程、版號、唯一單頁 PNG、來源與畫布核對。多重對應或合併 PDF 須先由既有流程分辨影響範圍。無 manifest 可產出測試候選，但不可正式交付。
3. [新 QA](run/samples/patch/qa.json) 綁定實際新檔、output_id、版本與摘要。[revision-event](run/samples/patch/revision.json) 是 OPEN，[候選清單](run/samples/patch/manifest.json) 的修補列 BLOCKED，移除舊教師回條。未改動列保留原值，清單升版後須重新檢查各列回條版本，不能自動宣稱舊回條對應新版。
4. 在原任務系統完成內容、視覺審查與適用核准後，才由既有程序更新頁面 asset_ref、asset_sha256、qa_ref 與適用 QA 摘要，再執行 resume 及 verify-delivery。批次頁面 QA 的 version 以核准母稿修訂為準，正式交付 QA 的 version 則對應輸出清單。不可混用。
5. VP14 以真實 resume 程式和合成 checkpoint 確認 P1 保留、P2 改動列入修復，重跑不重複工作。CLI 不直接改寫生產 checkpoint、不自動簽發 PASS 或批次生成圖像。
