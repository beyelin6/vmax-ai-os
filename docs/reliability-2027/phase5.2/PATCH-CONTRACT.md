# 局部修補契約

參考 [request](run/samples/patch.json)、[合成授權](run/samples/patch-scope.json)、[來源 manifest](run/samples/source-manifest.json)。fixture 僅供重跑測試，不得當作真實核准。

- root 是可信資料根。source、mask、plate、ink_mask、manifest 使用安全相對路徑，各附同名欄位加 _sha256。PNG 限 8-bit、單張、標準方向，原圖 RGB／RGBA。若有特殊色彩管理、16-bit 或精確印刷要求應先另外檢查。版號 version 與 new_version 不同。
- lesson_id、page_id、old、text、reason、mode 及 box 必填。old 是來源描述，非 OCR 證明。box 按原圖像素 [左,上,右,下)，必須等於同尺寸 8 位灰階二值遮罩非零外框，白色允許，黑色禁止。區域外框最多全圖四分之一。此上限不代表授權，可用範圍以事先核准遮罩為準。所有抗鋸齒皆需事先納入。
- replace 使用與 box 等大的乾淨原背景局部圖 plate。無可靠底圖時不可想像填補。size 以 px 設定，gap、leading、offset=[x,y]、color 及 common 控制字距、行間距、框內起點、墨色及共同部件色。readings 依字序逐項輸入，換行不計。三字以外無可靠部件資料時移除 common，只供一般文字。刻意限制於局部空間。
- highlight 的 old 與 text 相同。須提供已檢查的完整墨跡保護圖 ink_mask，與著色遮罩完全分離。背景不透明，僅在允許處混合 28% 淡黃。自動檢查只能證明給定墨跡未變，不能查出人工漏圈或決定水彩風格適合度。
- 授權事件須有 operation=LOCAL_PAGE_PATCH、result=APPROVED、scope 為完整原請求物件、request_sha256 為實際 request 檔案位元摘要。換行變更亦會使其失效。事件須由已獲授權的流程提供。CLI 不能認證真實簽署者，不能自行授予新權限。
- dest 須是新目錄，附 manifest 時放 root 正下方。產出 [patched.png](run/samples/patch/patched.png)、[mask.png](run/samples/patch/mask.png)、[compare.png](run/samples/patch/compare.png)、[diff.png](run/samples/patch/diff.png)、[patch.json](run/samples/patch/patch.json)、qa.json、revision.json；有清單才輸出候選 manifest.json。compare 左原右新，diff 黑色代表零變化。
- 成功退出 0 只表示 CANDIDATE。重跑從同一原圖到另一新目錄，禁止在候選上層層覆貼。失敗退出非零，不得採用殘留輸出。
