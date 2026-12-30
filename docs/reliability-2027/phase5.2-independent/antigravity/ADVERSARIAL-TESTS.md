# 負面測試與安全阻擋驗收（ADVERSARIAL-TESTS）

獨立負面與整合測試位於 [`test_phase5_2_adversarial.py`](test_phase5_2_adversarial.py)，實測結果為 **7/7 測試方法全數通過（`exit 0`）**，原始紀錄見 [`raw/adversarial_5_2.stderr.txt`](raw/adversarial_5_2.stderr.txt)。

## 涵蓋負面情境（共 25+ 個子情境，全數依契約阻斷）

| 類別 | 實測負面案例 | 預期與實測結果 | 判定 |
|---|---|---|---|
| **A. 原始資產與版本** | 原圖不存在、0-byte 空檔、內容損毀、JPEG 偽裝 `.png`、建立請求後修改原圖、`page_id` 與 manifest 不符、過期版本（`version == new_version`） | 全部回傳非零退出碼並輸出 `BLOCKED`，未產生不完整輸出目錄 | **PASS** |
| **B. 修補遮罩與範圍** | 遮罩尺寸不符、全黑空白遮罩、全圖遮罩（`> 1/4` 面積 `NOT_LOCAL`）、負數座標、字級過大超出邊界（`OVERFLOW`／`MASK_CLIPS_TEXT`）、`replace` 模式缺底圖 `plate` | 全部遭契約阻斷（exit `1`） | **PASS** |
| **C. 字型與輸入** | 字型檔不存在、未核准字型（雜湊不符 `FONT_NOT_REVIEWED`）、注音含非法字元（`abc`）、未確認多音字（`polyphonic=["扯"], confirmed=False`）、不支援之部件標色（`甲乙丙`） | 全部阻斷（exit `1`） | **PASS** |
| **D. 路徑與輸出安全** | 輸出目錄已存在、`source` 含 `../` 路徑穿越、`source` 為絕對路徑 | 全部阻斷（exit `1`），不覆寫既有目錄 | **PASS** |
| **八、授權與 QA 綁定** | `WAITING_TEACHER` 未核准、`operation != LOCAL_PAGE_PATCH`、候選輸出直接送交 `verify-delivery` | 前兩者遭 `SCOPE_MISMATCH` 阻斷；合法修補僅產出 `CANDIDATE`（`qa.result=PENDING`、`manifest.outputs[0].status=BLOCKED`），送交 `verify-delivery` 亦遭阻斷 | **PASS** |
| **九／十一、重跑與效能** | 相同原圖／請求／字型連跑兩次 | 兩次皆退出 `0`，原圖 SHA-256 不變，兩次 `patched.png` SHA-256 與像素完全一致（`run1=1.04s`、`run2=0.906s`、`42,635` bytes） | **PASS** |
| **十、批次與 Checkpoint** | P1 已核准、P2 局部修補候選、P4 缺底圖失敗、checkpoint `resume` | P4 失敗未留下殘留目錄，不影響 P1 雜湊與 P2 候選；`resume` 維持 P1 已核准狀態 | **PASS** |
