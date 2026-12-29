# RC1 安裝、更新與回滾

在新的空白 PowerShell 工作目錄執行，使用 Python 3.12、Git、PowerShell 7。只建立隔離副本。教學 Git 分支須與固定 SHA 相符，若遠端已前進，改用固定 SHA 的本機分支。下例在新 clone 內建立專用來源分支，避免快取指到 main。

~~~powershell
$ErrorActionPreference = 'Stop'
$os = 'ca5909ebf5a9dd49fbe3807907863527d1cd0f6d'
$teach = '8a854c298a93e61f046c35c757606eda2c37c52a'
git clone -b dev/reliability-2027 https://github.com/beyelin6/vmax-ai-os.git os
git clone -b dev/reliability-2027 https://github.com/beyelin6/vmax-teaching-skills.git teaching
git -C os switch --detach $os
git -C teaching switch -c pilot-rc1 $teach
if ((git -C os rev-parse HEAD) -ne $os -or (git -C teaching rev-parse HEAD) -ne $teach) { throw 'SHA mismatch' }
$env:VMAX_TEACHING_ROOT = (Resolve-Path teaching).Path
$env:PYTHONUTF8 = '1'
py -3.12 -m venv .venv
$py = (Resolve-Path .venv/Scripts/python.exe).Path
& $py -m pip install -r os/requirements-phase4.txt -r teaching/requirements-dev.txt
& $py os/vmax.py version .
& $py teaching/scripts/build_portable_bundle.py --target all --output bundles
foreach ($p in 'chatgpt','codex','gemini','antigravity') {
  & $py teaching/scripts/verify_portable_bundle.py "bundles/$p/vmax-chinese-teaching"
  if ($LASTEXITCODE) { throw $p }
}
~~~

確認 tools、router、lock 為 1.9.2，teaching 為 0.5.16，Manifest 為 3.10.25。各 bundle-manifest.json 須有指定 source_commit 及 source_dirty=false。重建 ZIP 時間戳可能不同，應驗證內部檔案。各平台一次只選快照或同步模式。

## Codex 專案同步模式

接續上例，在空白試行目錄建立專案。快取限專用新目錄，工具更新會重設快取。不可指到原始碼或正式技能目錄。

~~~powershell
$project = (New-Item -ItemType Directory -Path sandbox).FullName
& $py os/vmax.py check $project
& $py os/vmax.py install $project
$argsSync = @('-RepoUrl',$env:VMAX_TEACHING_ROOT,'-Branch','pilot-rc1','-CacheDir',"$PWD/cache-rc1",'-CodexSkillsDir',"$project/.agents/skills")
pwsh -NoProfile -File teaching/scripts/sync_codex_skills.ps1 @argsSync -DryRun
if ($LASTEXITCODE) { throw 'preview failed' }
pwsh -NoProfile -File teaching/scripts/sync_codex_skills.ps1 @argsSync
if ($LASTEXITCODE -or (git -C cache-rc1 rev-parse HEAD) -ne $teach) { throw 'sync mismatch' }
& $py os/vmax.py route $project '幫我做國語預習單' --strict
~~~

確認 READY、prestudy-worksheet 及管理清單 .vmax-managed-skills.json。loaded 僅代表原文載入。遇客製衝突保留原件，不加 Force。試行未啟動常駐同步。

## 備份、換版與退回

保留舊 ZIP、來源 SHA、整個技能目錄含隱藏管理清單、客製檔與 checkpoint 的唯讀副本。更新用另一空白目錄按新核准 SHA 重建，核對後才切換入口。回滾停用新入口、切回上一份快照或原專案，再核對版本與已核准頁。若 AI OS 安裝器曾建立備份，可在確認範圍後用 python os/vmax.py restore PROJECT PROJECT/vmax-backup-實際代號。教學同步的暫存備份不保證成功後保留，須用先前完整副本。不得以回滾覆蓋新版教師成果。
