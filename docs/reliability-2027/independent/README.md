# V-MAX Reliability Lab 2027｜獨立診斷

**優先修正明確禁止製作卻排入製作的情況。** 第二步讓自動呼叫端在必需技能不可用時停在缺件處。兩項都能用現有入口重現，無須先改課程流程。未量測教師工時，排序依據是可能造成的重工與修正範圍。

## 基準與證據

- [AI OS 24e9db3](https://github.com/beyelin6/vmax-ai-os/tree/24e9db38ea5b30598fbf5b28cc77c9445fb62ab5) 獨立工作樹，未載入其他實驗分支的測試或補丁。
- [Teaching Skills 745ffac](https://github.com/beyelin6/vmax-teaching-skills/tree/745ffac095bd3ce6b2f781b248a5a4f3992b54fe) 乾淨工作樹。Windows 11、CPython 3.12.4、UTF-8，使用既有 requirements-dev 依賴。未改正式安裝、使用者專案或遠端課程。
- [診斷程式](probe.py) 在暫存專案只複製 11＋29＋1 份 SKILL.md，依宣告名安排目錄，support.inventory 辨認 41 項。兩次執行的 [19 筆觀測](probe.jsonl) 一致。這是離線觀測程式，退出成功表示完成採樣。各行包含對照和失敗現象，並非 19 個通過案例。
- 在主庫根目錄設定 PYTHONUTF8=1，以已安裝教學庫開發依賴的 Python 執行下列命令，最後一項參數換成教學庫根目錄。僅對可信任的指定提交執行，程式會匯入該庫測試樣本。

```sh
python docs/reliability-2027/independent/probe.py ../vmax-teaching-skills
```

## 已驗證問題

### P0　「不要製作」反而排入製作

[觀測第 8–10 行](probe.jsonl#L8-L10) 使用相同國語簡報主題。T0「只檢查國語簡報」第二步為只檢查指定內容。T1「檢查國語簡報，不要製作」與 T3「檢查國語簡報，請製作修正版」第二步均為製作國語教材。重現的是計畫錯誤，沒有真的製作教材。

[routing.audit_only](../../../routing.py) 涵蓋「只檢查」「不重製」等固定詞形，未識別「不要製作」。select 又把否定句內的「製作」當成正向要求。[project.steps](../../../project.py) 直接沿用 production。最小修正是共用檢查意圖判定，同時測 route 與 plan。限定同一子句內被否定的動作，保留「不要製作簡報，請製作學習單」的學習單要求。不要增加一次教師確認。

### P0　缺少必要入口時，呼叫端看見成功

[第 7、15 行](probe.jsonl#L7-L15) 同一句「接續上次國語簡報」，先確認完整路由，再只移走 ChatGPT 教學入口。後者列印「未偵測到」，仍 exit 0。routing.show 只提供建議，這個結果對只看退出碼的自動流程有誤放行風險。未證明已有正式流程越權執行。

先讓呼叫端以 support.inventory 比對必要技能，區分可替代、缺件、可用。自動模式缺件時回傳可判讀狀態與缺少的單一名稱，保留互動模式相容性。檔案可見仍須另核對該階段原文及既有載入回條。

### P1　手冊任務需知道技能名稱才能直接命中

[第 5–6 行](probe.jsonl#L5-L6) 「請美化親師手冊」只建議 vmax-router，點名技能才建議 vmax-education-document-design。這與教學庫 AGENTS.md 的獨立文件直接分流要求有落差。只觀察到首跳，後續助手可能補正。先覆測最終委派，若仍漏接，再沿用獨立文件規則補直接映射。

## 已驗證的能力邊界與推測風險

|觀測|可能的教師負擔與最小處理|
|---|---|
|[第 11–14 行](probe.jsonl#L11-L14) 兩步 done 都填入不存在.pdf，獨立程序 resume 仍顯示「全部已回報完成」。project.py 接受非空文字。|若拿進度當交付驗證，教師可能最後才發現缺檔。保留文字回報，僅在要求正式交付時檢查 manifest 和實檔。|
|[第 16 行](probe.jsonl#L16) HANDOFF 標 VERIFIED 而無回讀證據遭 schema 拒絕。補上字串後，即使核准 r1、資產 r2、檔案不存在，結構仍有效。|教學庫 portable-runtime-policy 已要求實際回讀。恢復前只核對本階段必要引用、revision 和摘要，失效時指出單一缺口。此測試未證明正式後端會略過回讀。|
|[第 17–19 行](probe.jsonl#L17-L19) validate_result 拒絕空 review_ref，也攔下資產位元變動。填入無對應檔案的 review.md 則無錯誤。|review_ref 可為外部識別碼。依所屬後端解析必要證據，無法解析時標示待驗，避免要求教師重做已通過的其他頁。合成位元僅測回條，未驗圖片品質。|

## 建議納入既有測試的回歸案例

1. 主庫 test.py 參數化 T0、T1、T3。前兩者不排製作，T3 保留製作。另測同句一項禁止、另一項允許。
2. 同一任務按完整、移走必要入口、復原順序執行。僅中間一次阻擋，不能寫入進度或重問來源。
3. 比較手冊自然語句與點名技能，最終皆走獨立文件流程，不能啟動完整課程。
4. 教學庫 unittest 以同一核准 r1 做對照，依次測可讀同版、資產缺失、不同版、摘要變動。只有第一種可沿用核准。跨程序重讀兩次不得增加輸出數。
5. 交付回條分別測有效本機審查、遺失本機審查、有效外部引用、資產變動。進度回報不能代替交付證據。

## 尚未驗證及暫緩事項

未實測 Drive 斷線重連、跨裝置資產回讀、實際模型是否使用技能原文、最終圖片內容與教師工時。不要從 schema 通過推算跨平台成功率。先用相同任務交錯比較修正前後的教師閱讀、找檔、重述及補救秒數，另記必要核准、等待和未完成數。只在完成率不降且無越權下評估節省時間。

暫不開發第二套狀態庫、自動同步服務、模型評審平台或新儀表板。現有 project、課程 checkpoint、manifest、驗證器與測試入口已足以支援首輪改善。避免全面重讀所有技能或每一步要求教師確認。

## 既有測試實跑

|根目錄與命令|結果|
|---|---|
|AI OS · python test.py|[1.9.2 OK](os.txt)，exit 0。系統未提供符號連結建立權限，該項走模擬。|
|Teaching Skills · python -m unittest discover -s tests -p "test_*.py"|[87 項通過](teaching.txt)，66.574 秒，exit 0。|
|Teaching Skills · python scripts/validate_repository.py|[結構通過](structure.txt)，exit 0。|

主庫連續腳本、教學庫 unittest 與結構檢查分開計算。本次未覆測 Ubuntu 或主庫 CI 的 Python 3.13。
