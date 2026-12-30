# Phase 5.2｜原生圖像精確文字修補

**合成驗證通過，可接續真實單頁試驗。第八課原生水彩 P32 為 NOT_RUN。** 本目錄只含合成測試資料，無教材全文、字型或教師核准回條。測試中的 APPROVED 為合成事件。未發布、未更動正式安裝。

|dev/reliability-2027|實測 SHA|
|---|---|
|[AI OS](https://github.com/beyelin6/vmax-ai-os/commit/062ad67acdd43b684058df361b77449063519d2e)|062ad67acdd43b684058df361b77449063519d2e|
|[Teaching](https://github.com/beyelin6/vmax-teaching-skills/commit/f1096936e97de4401d092dd112603f86c7ae63ab)|f1096936e97de4401d092dd112603f86c7ae63ab|

## 合成 P32 測試

![三字與直式注音](run/samples/sample.png)

左為刻意放入的第四聲錯誤，右為依指定讀音修回第三聲。只改了 482 個像素。允許框 288×192，外部 3,631,104 個像素變動 **0**。重跑產物一致。原圖、修補圖與 QA 分開保存，仍為待驗候選。

![左原右新](run/samples/patch/compare.png)

[原圖](run/samples/synthetic.png) · [候選](run/samples/patch/patched.png) · [差異](run/samples/patch/diff.png) · [遮罩](run/samples/patch/mask.png) · [版本及雜湊](run/samples/patch/patch.json) · [樣本檔案摘要](assets.json)

![合成螢光筆](run/samples/highlight-preview.png)

## 判讀與接續

Windows 合成自動驗證 15/15。沒有把機器驗證計入真實教材評分。教師先前回報速度 4、規則 4、自主 5、美感 2、減負 5，工時未量測。原生圖像美感改善是先前試行回饋，本次尚無真實頁面改善分數。

- [重用盤點](REUSE-AUDIT.md) · [架構](ARCHITECTURE.md) · [注音與部件](ZH-TW-ZHUYIN.md)
- [局部修補契約](PATCH-CONTRACT.md) · [流程接入](INTEGRATION.md) · [測試與限制](TEST-REPORT.md)
- [快速執行](QUICKSTART.md) · [Phase 5.3 待辦](PHASE5.3-HANDOFF.md)

缺核准底圖、缺字型、墨跡不可靠或授權不符時不得推進。現階段不支援任意字部件、不自動復原複雜水彩、不替教師選音或簽署驗收。
