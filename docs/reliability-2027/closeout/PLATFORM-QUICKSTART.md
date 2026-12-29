# 平台最短啟動

先依 [安裝更新](INSTALL-UPDATE.md) 確認來源。現有遠端 launcher 可能讀取 main，試行固定用 8a854c2 快照，或 Codex 隔離同步。每個平台只啟用一個同用途入口，保留上一版備份。

|平台|更新方式|啟動句（先附授權教材）|
|---|---|---|
|ChatGPT Work|在獨立試行工作區匯入 chatgpt 版套件，更新時換用新驗證包|用 vmax-chinese-teaching 做本課國語簡報。|
|Codex|開啟隔離同步的 sandbox 專案，更新時重建並核對管理清單|用 vmax-teaching-skills 做本課國語簡報。|
|Gemini|技能 → 建立 → 上傳 gemini ZIP，更新時重匯，勿多包一層|用 vmax-chinese-teaching 做本課預習單。|
|Antigravity|將 antigravity 包的 vmax-chinese-teaching 完整資料夾放進獨立試行專案技能目錄，重新載入技能清單|用 vmax-chinese-teaching 做本課課後短文單。|

首次先說「讀取版本與入口，只回報可驗證項目」。完整包查 VERSION、Manifest、bundle-manifest.json 和 SKILL.md，核對目標平台與來源 SHA。缺少讀檔工具時交接待驗，不能宣稱更新成功。上述為試行指引，平台實際匯入 NOT_RUN。

續作用「依本課 checkpoint 繼續」。先提供有效課程狀態，缺件只補受影響頁。短句「確認」限於當下明確審核包。
