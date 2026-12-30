# 直接相關能力盤點

起點均為 dev/reliability-2027，fetch 後 fast-forward 檢查無更新。AI OS d741f66139927126dcd438cf87f5f9402ba4bdd5、Teaching 8a854c298a93e61f046c35c757606eda2c37c52a，兩庫 porcelain 空白。沿用 [RC1](../closeout/RELEASE-CANDIDATE.md)、[品質規格](../phase5-quality-spec/README.md)、[Phase 4](../phase4/README.md) 與[獨立驗收](../phase4-independent/README.md)。版本識別採提交，不改正式版號。

|能力|判定|依據與界線|
|---|---|---|
|繁中字型管理|REUSE|traditional-chinese-font-safety/scripts/font_policy.py 的 font_metadata、BOPOMOFO。|
|臺灣字形|EXTEND|現有 registry 有 TW 字型；本機測試限定標楷體檔案雜湊、zh-TW 及逐字覆蓋。未將此字型加入全域預設。|
|直式注音|EXTEND|core/ui/text-ui-system-2.md §F 已有適用規則。新增透明局部層。|
|聲調錨點|NEW|在末符右上或首符上方分別定位，不旋轉橫排。|
|部件標色|NEW|以指定渲染器實際墨跡連通域和三個已檢視遮罩匹配。其他字 BLOCKED。|
|局部覆貼|EXTEND|沿用 continuous-batch-repair-policy 的授權與重驗界線，新增有界 PNG 修補。|
|螢光筆|EXTEND|renderer 已要求詞語定位，新增保護文字墨跡的混色。|
|精確 PNG|EXTEND|已有 render_font_qa_page.py 與 Pillow，補局部透明文字層。|
|OCR／疑點|REUSE|沿用 VISUAL-QA 人眼核對，OCR 未啟用。|
|區域差異|NEW|逐通道解碼差異及遮罩外零差驗證。|
|雜湊、版本|REUSE|evidence.read、sha、parse、schema，沿用 Phase 4 安全讀取。|
|QA、修訂及交付|EXTEND|revision-event、output-manifest、既有 QA 綁定，候選不得直接通過。|
|原生 P32 背景|BLOCKED|沒有核准原圖及可驗證底圖。不拿其他頁或全頁重繪補缺。|
