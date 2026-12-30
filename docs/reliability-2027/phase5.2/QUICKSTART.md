# 最短試行

在 AI OS 根目錄，使用 Python 3.12、對應教學 checkout 與已授權安裝的標楷體。下列為 PowerShell，使用新建測試目錄，不寫入正式技能或工作狀態。

~~~powershell
$env:VMAX_TEACHING_ROOT = (Resolve-Path ../lab27-skills).Path
$env:VMAX_TW_FONT = 'C:/Windows/Fonts/kaiu.ttf'
$env:PYTHONUTF8 = '1'
py -3.12 -m venv ../vp-env
$py = '../vp-env/Scripts/python.exe'
& $py -m pip install -r requirements-phase4.txt -r "$env:VMAX_TEACHING_ROOT/requirements-dev.txt"
& $py benchmarks/reliability/visual_benchmark.py ../vp-trial
& $py visual_precision.py ../vp-trial patch.json patch-scope.json ../vp-trial/replay
~~~

開啟 ../vp-trial/replay/compare.png。重跑時換新目的目錄。Linux 使用同一原始碼、對應 Python 及合法來源的相同字型檔，設定 VMAX_TW_FONT；未提供時阻擋。不得從其他設備任意搬移授權字型。

真實試行由操作端依[契約](PATCH-CONTRACT.md)準備授權範圍、底圖和遮罩。教師只需先提供核准原圖並指認錯處，無須手算座標、雜湊或編輯 JSON。資料備妥後執行：

~~~powershell
& $py visual_precision.py ../L08 request.json approval.json ../L08/P32-candidate-01
~~~

只接受原圖與實際請求相符的既有授權，不可使用測試事件。
