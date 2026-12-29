# 12 句教師指令｜嚴格分流

同一組合成安裝內容，均未提供任務上下文。每格列退出碼與技能或狀態。

|指令|修正前|修正後|
|---|---|---|
|做四年級國語第三課簡報|0 READY vmax-teaching-skills|0 READY vmax-teaching-skills|
|幫我做國語預習單|0 READY vmax-teaching-skills|0 READY prestudy-worksheet|
|做一課課後短文單|0 READY language-application-builder|0 READY postlesson-short-writing-worksheet|
|做社會三上第一單元簡報|0 READY vmax-project, vmax-social-teaching, vmax-social-slides, vmax-review|1 MISSING vmax-social-slides|
|幫我做社會複習歌曲 MV|0 READY vmax-project, vmax-social-teaching, 助手, vmax-review|1 MISSING edu-song-mv-studio|
|製作國語複習歌|0 READY vmax-project, vmax-teaching-skills, 助手, vmax-review|1 MISSING edu-song-mv-studio|
|繼續這一課|0 READY vmax-project|8 CONTEXT_REQUIRED |
|下一步|0 READY vmax-router|8 CONTEXT_REQUIRED |
|確認|0 READY vmax-router|8 CONTEXT_REQUIRED |
|只檢查國語簡報|0 READY vmax-review|0 READY vmax-review|
|做一份三年級數學簡報|0 READY bee-slide-layout|1 MISSING bee-slide-layout|
|V-MAX 做這一課|0 READY vmax-router|8 CONTEXT_REQUIRED |
