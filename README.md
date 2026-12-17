# VMAX 1.9.2 ｜ 快速開始

## 從復盤建立方法紀錄

1. 在既有工作資料夾執行下列指令。把 PROJECT 換成該資料夾路徑。請先用去識別的測試資料練習。

       python vmax.py retro "PROJECT" "地理｜地圖講義｜圖例過小｜成功:試印清晰" --apply
       python vmax.py journal "PROJECT"

2. 從日誌複製實際復盤代號，替換下例的 20261216-R01。方法名稱和任務代號要固定，同一份講義重測時沿用原代號。不同範圍的同名方法若要分開統計，請在名稱加上範圍。

       python vmax.py learn "PROJECT" "20261216-R01｜圖例檢查｜T01｜試印一頁核對圖例｜增加留白"

3. 確認預覽後在同一行加 --apply。五欄依序是復盤代號、方法、任務代號、可重現步驟、實際改進，沒有改進填 -。來源必須是有日期與證據的成功或失敗歷史復盤。請先移除個資，learn 沿用敏感資料檢查。

       python vmax.py stats "PROJECT"
       python vmax.py score "PROJECT"

4. 同一來源重送會略過，改配另一任務會被拒絕。新的復盤要更新同方法同任務，先加 --retest 預覽，核對後再加 --apply。禁止以更早日期重測，同日以追加順序為準。原紀錄保留。統計只計最後有效結果，不同任務的連敗與草稿範例按日期排序，同日按檔案順序，未知日期排在已知日期之前。
5. learn 單向追加到 methods.md，新紀錄將 [vmax-retro:代號] 存在第六欄的證據前。仍讀取 1.9 的 # vmax-retro 註解，請保留舊註解及其下一行。既有 ledger.md 不改寫。舊資料缺少來源時無法自動辨別不同代號是否同一任務。請單人依序操作，先備份再大量匯入。
6. stats、score、weekly、dashboard、draft 共用方法統計。recommend 分列流程初篩與方法統計，正式資格以方法統計為準。草稿可用 --slug map-legend 指定英文短名，仍須人工核對改進與測試結果。匯入後週報會分列經驗與方法成效，不應相加為工作量。沒有自動安裝或背景同步。

[第二套系統獨立檢查說明](REVIEW-1.9.md)

此版更新離線 Python 工具，沿用 1.8 的十一個技能和原資料格式。更新時請一併更新根目錄的 Python 檔案。執行 `python test.py` 可在暫存專案驗證。

## 1.9.2 協作與查詢

- 同專案寫入與索引共用作業系統鎖，等待最多八秒。常駐的 .write.guard 是鎖定用檔案，請保留。強制終止後先用 python vmax.py unlock "PROJECT" 檢查，再加 --apply 清除已驗證的 .write.lock。使用中、舊版空檔或未知鎖檔會拒絕復原。其他編輯器與舊版工具不受保護。
- list、find、search、journal、recall 預設遮罩疑似敏感輸出。只在有權查看且環境安全時才加 --reveal。panel、graph、dashboard、weekly、draft、resume、maintain 預設遮罩疑似敏感欄位或整行。export 遇敏感資料會停止，避免交接格式被破壞。確認需要原文才加 --reveal。舊檔、索引與備份仍含原文。索引按有效資料內容更新，index 可強制重建。
- 請在專案根目錄下使用實際子目錄。專案外的輸出仍檢查完整路徑。Windows 接合點檢查使用 Python 3.12 以上的 is_junction。

## 寫入記憶前

- `add`、`receive`、`sync`、`interview` 和轉交給 `add` 的流程會檢查新增內容。先省略 `--apply` 預覽。疑似敏感紀錄會整筆遮罩，批次內有未通過檢查的資料就取消整批寫入。
- 疑似臺灣身分證字號或常見金鑰須先移除。電話或 Email 僅在確認有權保存時使用 `--apply --confirm-contact`，會以明文保存。偵測到學號、學生代號、學生姓名、班級、座號等標記會阻止寫入，含 plan、done 和 learn。確認聯絡資訊不能解除此限制。
- 格式比對可能誤判或漏判。舊檔、回讀、匯出、備份與終端機指令歷程仍可能包含原文。請勿將真實金鑰貼到命令列。
- `ledger.md` 每行七欄，`methods.md` 每行八欄。欄內請改用半形 |。輸出位置請使用實際目錄，避開符號連結與 Windows 目錄接合點。
- 訪談以最後一個提及訪談的子句為準。「不用找盲點，但請訪談我」會先訪談，等確認後再製作。

## 技能安裝
主入口沿用 vmax-router。已有 1.7 的使用者只需更新這個技能及完整版的工具程式。完整包保留歷代原始技能比對檔，不要安裝 baseline。首次使用請依下方 check、install 說明操作。
## Muse
上傳 Muse 包後貼上「請先比對我的自訂技能目錄。安裝缺少的技能，備份原版 vmax-router 再升級，遇到自訂內容先給差異。使用 vmax-router 作為主入口，先測試分流，不改動系統記憶。無法安裝就讀取本次需要的 SKILL.md 並說明限制。」
## 可以直接說
- VMAX 快速，只檢查這份高中地理簡報的圖例。預期只選 vmax-review。
- VMAX 深度，製作高中地理講義與簡報，不要訪談。預期先規劃，再做社會科內容、講義、簡報和驗收。
- VMAX 請訪談我，釐清簡報目標。預期只啟動 vmax-grill，等答覆。
## 完整版預覽
    python3 vmax.py route "PROJECT" "高中地理講義與簡報" --mode deep
    python3 vmax.py route "PROJECT" "只檢查簡報" --mode quick
    python3 vmax.py route "PROJECT" "需求訪談"

省略 --mode 時自動判斷。route 使用關鍵字和單行技能標頭，只列建議與缺件，不呼叫模型或生成教材。plan 沿用製作技能對應表。專業教學、設計技能沒有隨包提供。主入口指引助手按需讀取規則，實際載入量取決於平台。
# VMAX 1.8｜先試一次訪談
只要訪談功能時，將 skills/vmax-grill/SKILL.md 單獨交給 AI，直接貼「使用 vmax-grill 的 Challenge 模式，挑戰我把整學期地理課都做成短影片的計畫。先問第一輪，等我回答。」不必安裝原作者的 grilling。若已有舊 grill-me，請點名 vmax-grill 避免誤用。Muse 可只讀本檔與技能原文，無須 Python。
## 完整版新指令
在解壓目錄執行，PROJECT 換成既有工作專案。先按下方安裝說明完成 check 和 install。

    python3 vmax.py discover "PROJECT"
    python3 vmax.py doctor "PROJECT"
    python3 vmax.py route "PROJECT" "請訪談我，規劃高一地理簡報"
    python3 vmax.py interview "PROJECT" "G01｜Standard，已定高一，待查課綱，待決授課時間，下一輪確認時間，尚未確認摘要" --apply
    python3 vmax.py recall "PROJECT" G01
    python3 vmax.py backup "PROJECT" --output notes.zip
    python3 vmax.py recover "PROJECT" notes.zip --output restored-notes

訪談由助手依技能文字進行。interview 只追加提供的摘要，省略 --apply 可預覽。接續時交給助手 recall 的結果。Muse 無持久權限時複製交接單即可。discover 支援一層目錄與單行標頭。route 只推薦，不執行。doctor 查核核心檔、明文 Skill 呼叫、經驗簿及舊錯誤修正參考，不會自動修復。以上掃描指令可加 --skills-dir 指定目錄。
備份涵蓋 vmax-notes 內的 Markdown、JSON 和 TXT，包含訪談及專案進度。SQLite 索引可重建。備份未加密，請妥善保管。recover 只解開至不存在的目錄（解壓上限 100 MB），核對後可將該目錄改名為新專案的 vmax-notes，不覆寫舊資料。技能版本還原仍用 restore。
# VMAX 1.7｜十一個共用技能
## Muse 快速開始
上傳 Muse 壓縮包並貼下段。若不能解壓，個別提供 skills 下的 SKILL.md。

請檢查自訂技能目錄，安裝 skills 內十一個技能。遇同名先備份並比對，保留自訂內容，經我確認再合併。不要修改系統記憶。列出實際可讀路徑。若不能安裝，就在本次對話讀取規則，說明限制。請用 vmax-router 處理「檢查試題並記住錯誤原因」，只說明流程，不寫檔。

預期先由 vmax-review 審題，接著 vmax-ledger 預覽錯誤紀錄。vmax-learning 累積方法，vmax-memory 整理偏好，vmax-health 檢查技能。無法自動觸發時可直接指定技能名稱。交接時請助手依 ledger 規則輸出核准行，存成 UTF-8 純文字。
## 完整版
使用 Python 3.9+。在解壓後的資料夾執行，將 PROJECT 換成工作專案實際路徑。Windows 可用 py -3。預設安裝到 PROJECT/.agents/skills，亦可在 check、install、health 加 --skills-dir "既有技能目錄"。
    
    python3 vmax.py check "PROJECT"
    python3 vmax.py install "PROJECT"
    python3 vmax.py health "PROJECT"
    python3 vmax.py route "PROJECT" "檢查試題並記住錯誤原因"

check 預覽。install 新增缺項，只升級與 1.0 至 1.7 原版逐位元一致的技能。還原時將專案 vmax-backup-* 下對應 txt 複製回各技能的 SKILL.md。健檢支援簡單單行標頭、同名、相同描述、缺檔及已知舊版。語意衝突與實際觸發須由助手複查。route 依關鍵字建議順序，不代為執行。
## 試用經驗簿
    python3 vmax.py add "PROJECT" "E01｜錯誤｜地理｜-｜圖例被裁切｜縮小圖框｜PDF 複驗通過"
    python3 vmax.py list "PROJECT" 地理
    python3 vmax.py export "PROJECT" E01 --output handoff.txt
    python3 vmax.py receive "PROJECT" handoff.txt

add 與 receive 預設預覽，確認後在同一行末尾加 --apply 才寫入。先保存再查詢。export 只匯出指定代號，多筆以半形逗號連接，輸出檔須不存在。接收時指定另一個專案。短期紀錄依執行電腦日期過濾。完整七欄規則見 skills/vmax-ledger/SKILL.md。
舊版 methods.md、preferences.md 仍用 find "PROJECT" 關鍵字與 stats "PROJECT"。新版 ledger.md 獨立存放，不自動搬移舊紀錄。所有資料位於專案 vmax-notes/，本機明文保存。請單人依序寫入，排除版本控制，交接前人工移除個資。無背景同步。

## 1.3 成效與還原
Muse 可說「使用 vmax-insights，根據我提供的紀錄整理近七日週報與成效表，只預覽」。完整版指令如下，輸出請指定尚不存在的檔名。

    python3 vmax.py dashboard "PROJECT" --output dashboard.html
    python3 vmax.py weekly "PROJECT" --output week.md
    python3 vmax.py score "PROJECT"
    python3 vmax.py draft "PROJECT" "圖例檢查" --output draft.md
    python3 vmax.py restore "PROJECT" "PROJECT/vmax-backup-實際代號"

還原先預覽，確認後同指令加 --apply。只處理備份內可辨識的原版技能，不移除新增技能、不還原記憶或工具程式。自訂安裝位置請加 --skills-dir。還原前也會保留現況。
儀表板是離線快照。週報按執行日往前含當天七日，依 ledger 代號的 YYYYMMDD- 日期認定新增。舊代號無日期時另列。重複錯誤按內容完全一致計算。未設定背景排程。
成效取自 vmax-notes/methods.md，記錄技能時請把技能名稱填在方法代號欄。每行八欄，例
2026-12-13｜圖例檢查｜T01｜地理課｜試排一頁｜圖例完整｜成功｜增加留白
同任務按最後有效行計算。五次成功、兩種不同改進且最近兩項未連敗才產生草稿。核實草稿與改進內容後再決定是否安裝。報表和草稿包含本機紀錄，請勿直接公開。

## 1.4 快速開始
完整版在有 Python 3.9+ 和 Tk 的桌面執行 python3 install.py，選工作專案根目錄，查看預覽再按確認。無 Tk 請用前述 check 和 install。工具請留在解壓目錄執行。Muse 只需十一個技能資料夾，可要求「使用 vmax-bridge 比對這兩份經驗簿和偏好，先列衝突，不要寫入」。

    python3 vmax.py add "PROJECT" "20261213-P01｜永久｜全域｜-｜偏好:語言=繁體中文｜-｜-"
    python3 vmax.py profile "PROJECT"
    python3 vmax.py index "PROJECT"
    python3 vmax.py search "PROJECT" "地理 圖例"
    python3 vmax.py conflicts "PROJECT"
    python3 vmax.py sync "PROJECT" handoff.txt

第一行預覽，確認後加 --apply 才能用 profile 查看。profile 只列上述格式的永久和專案偏好。舊 preferences.md 可搜尋，未自動轉換。index 強制重建，search 比對三份 Markdown 的有效內容，僅變更時更新明文 vmax-notes/vmax-index.sqlite3，僅作快取。搜尋以空格分詞，按命中不同詞數排列，最多 30 筆。請將整個 vmax-notes 排除版本控制。
要比對技能偏好，在 SKILL.md 獨立一行寫 VMAX-RULE 全域｜語言=繁體中文。conflicts 僅辨識明確標記的相同範圍同鍵不同值，其他條款交助手複核。使用自訂目錄時 conflicts、sync 要加 --skills-dir。
用 export 產生 handoff.txt 後，在接收端執行 sync。無衝突且確認內容才加 --apply，單向追加有效新項。反向交換請另行匯出。只交換 ledger 紀錄，技能版本用 check。舊 add、receive 不檢查跨技能偏好，跨平台請用 sync。

## 1.5 工作回顧
Muse 可貼「請用 vmax-evolve 根據已核准紀錄列出偏好摘要、工作流程、改善日誌、記憶排序與技能建議。只預覽，無資料請明說。」完整版在解壓目錄執行，PROJECT 改為既有專案路徑。

    python3 vmax.py flow "PROJECT" "地理｜地圖講義｜選圖→補圖例→試印｜圖例完整"
    python3 vmax.py retro "PROJECT" "地理｜地圖講義｜圖例過小，改用滿版｜成功:試印可讀"
    python3 vmax.py workflows "PROJECT"
    python3 vmax.py use "PROJECT" "已使用的代號"
    python3 vmax.py portrait "PROJECT"
    python3 vmax.py journal "PROJECT"
    python3 vmax.py rank "PROJECT"
    python3 vmax.py recommend "PROJECT"
    python3 vmax.py panel "PROJECT" --output panel.html

flow、retro、use 預設只預覽。核對後在同一行末加 --apply 才保存，每次產生新代號。每一任務只記一次，use 只記真實引用。復盤結果可用成功:、失敗:、待驗: 加證據。偏好沿用 1.4 明確確認內容，不推測個性。流程以範圍和名稱配對，改版請用新名稱。三筆成功可推薦，最後一次未通過則先複驗。同日以檔案順序為準。不同代號可能屬同一任務，須人工核對。草稿仍需 1.3 的方法紀錄。
排序基分：永久 60、專案 45、錯誤 40、短期 30、歷史 20，每筆明確引用加 10，最多加 40。低分不會自動刪除。
面板是可搜尋的本機 HTML 快照，顯示十一個核心技能的檔案狀態。非預設安裝目錄請加 --skills-dir。內容含明文資料，請勿公開；資料變更後另選新檔名重新產生。版本更新用 install，回復用 restore。新增技能不會因回復舊檔而移除。

## 1.6 專案接續
Muse 上傳後可貼「請讀取 vmax-project，規劃高中地理講義與簡報。列出實際可用技能和缺件，產生可貼回的交接單，不要標記尚未完成的步驟。」下次貼回交接單及必要素材，要求核對後繼續。
完整版範例（PROJECT 換成既有工作資料夾）：

    python3 vmax.py plan "PROJECT" "G01｜高中地理講義與簡報" --apply
    python3 vmax.py resume "PROJECT" G01
    python3 vmax.py done "PROJECT" "G01｜1｜高一，依課本第 3 章，已核對課綱目標" --apply
    python3 vmax.py resume "PROJECT" G01 --output handoff.md
    python3 vmax.py graph "PROJECT" G01 --output map.html
    python3 vmax.py maintain "PROJECT" --output maintenance.md

plan 和 done 移除 --apply 可預覽。只在確認實際成果後才回報完成，程式依序紀錄，不驗證成果真偽。可在目標後另加全形｜及有效經驗代號（多筆用半形逗號）。每案使用獨立英數代號，進度存於 vmax-notes/projects/，跨對話需能讀取同一工作區。一次只由一人寫入。輸出檔請用新檔名，交接前審核個資。
技能對應以專案 .agents/skills 或 --skills-dir 為準，僅檢查檔案存在。四個教學技能需另外安裝，實際執行由所在平台的助手負責。maintain 建議每週執行一次，省略 --output 可直接輸出供自有排程收集。未啟用背景排程。
