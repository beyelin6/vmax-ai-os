# 外部技能盤點

範圍為兩庫固定提交、可見的 beyelin6 倉庫名稱、本機 D:\beye、Antigravity 工作區及可讀的 Codex、Gemini 等技能目錄。依 SKILL.md 名稱與 frontmatter 查核，未把歷史暫存、路由字串或其他同類產品視為已安裝。MISSING 限本次可見範圍。

## edu-song-mv-studio

三處入口均為 edu-song-mv-studio，未宣告可核實的語意版號，version 記 UNKNOWN。以下 SHA-256 限於 SKILL.md 本身。

|位置|用途與依賴|SHA-256|
|---|---|---|
|%USERPROFILE%\.codex\skills\edu-song-mv-studio\SKILL.md|社會、自然。僅入口文件，依賴授權課程、核准角色、外部音訊及圖像素材，未附本地合成腳本。|2e67f4b04e5450bafa1a4454ba4de380e57909163c464aba8d47c6dd20644fc8|
|%USERPROFILE%\.gemini\config\skills\edu-song-mv-studio\SKILL.md|多學科版。附 styles.json 及 scripts 下 bridge_from_lesson、auto_align_lyrics、render_mindmap、build_mv 四支 Python 程式。需核對角色 registry、授權素材、音檔及 FFmpeg。|e891c2b05e7db10282d18f858b0c26884e043d98ed1e302d534bcf28152a476a|
|D:\beye\edu-song-skills-codex-antigravity\edu-song-mv-studio\SKILL.md|工作區社會、自然版，僅入口，不能據此判定 Antigravity 已啟用。|6b772456d7384920bab687318967a9b47f99ba74c77d0ea2927a363b0ae1bb3b|

[隔離實測](routes.jsonl) 先以純教學同步清單回報 MV 缺件，再逐一只複製入口到不同暫存專案。三次嚴格路由皆 READY，executed=false。未執行外部腳本、未驗證影音工具鏈。實際接入應按平台選一份完整且已核准來源，保留其相依檔，置於該試行專案 .agents/skills/edu-song-mv-studio，再用 route PROJECT "幫我做社會複習歌曲 MV" --strict 檢查，核對原文摘要及素材。不得互相覆寫或把社會自然版視為已支援國語。

## 尚缺入口

|名稱|需要時機|處置|
|---|---|---|
|vmax-social-slides|社會簡報|MISSING，隔離分流退出 1。|
|vmax-social-teaching|社會內容及出處整理|MISSING，依清單及路由原始碼判定，未單獨執行。|
|bee-slide-layout|一般簡報排版，例如數學|MISSING，隔離分流退出 1。|

取得可追溯原件後先核對 name、版本與依賴，再依同名目錄接入隔離專案。沒有證據顯示三者都是 MV 的硬性前置。國語 A、B 的三個入口已分別測得 READY，不受這些缺件阻擋。
