# Runs one of the site's scheduled jobs from Windows Task Scheduler with the same tools a Git Bash shell has (perl, sh, git, pdftotext,
# Python 3.12), so no Claude session (and no permission prompt) is needed. Used by the Windows tasks
# "Lex Constitutio Supreme Court refresh" and "Lex Constitutio daily media" (set up Dec 15, 2026),
# "Lex Constitutio weekly CFR refresh" (Dec 21, 2026) and "Lex Constitutio weekly U.S. Code refresh" (Dec 22, 2026).
#   powershell -File scripts/run_scheduled.ps1 scotus   # scripts/scotus_daily.py, log data/raw/scotus_daily_task.log
#   powershell -File scripts/run_scheduled.ps1 cfr      # weekly: ecfr_refresh.py --update --publish and build_fedreg.py, log data/raw/cfr_weekly.log
#   powershell -File scripts/run_scheduled.ps1 uscode   # weekly: uscode_weekly.py (the U.S. Code and the act pages), log data/raw/uscode_weekly.log
#   powershell -File scripts/run_scheduled.ps1 media    # scripts/media_daily.ps1 (logs to data/raw/media/daily.log itself)
param([Parameter(Mandatory = $true)][ValidateSet('scotus', 'media', 'cfr', 'uscode')][string]$job)
$repo = Split-Path $PSScriptRoot -Parent
Set-Location $repo
$env:PYTHONIOENCODING = 'utf-8'
$env:PATH = "$env:LOCALAPPDATA\Programs\Python\Python312;C:\Program Files\Git\mingw64\bin;C:\Program Files\Git\usr\bin;C:\Program Files\Git\bin;C:\Program Files\Git\cmd;$env:PATH"
if ($job -eq 'scotus') {
  $log = Join-Path $repo 'data\raw\scotus_daily_task.log'
  Add-Content -Encoding utf8 $log ('=== ' + (Get-Date -Format s))
  & "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -u scripts/scotus_daily.py 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
  # Slip opinion vs. print revisions (PR #63): new slips and U.S. Reports prints, then commit only its own files.
  & "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -u scripts/build_revisions.py --all 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
  if (git status --porcelain -- docs/data/revisions-index.js docs/data/revisions) {
    git add -- docs/data/revisions-index.js docs/data/revisions 2>&1 | Out-Null
    git commit -q -m 'Slip-opinion revisions: daily update' -- docs/data/revisions-index.js docs/data/revisions 2>&1 | Add-Content -Encoding utf8 $log
    git pull -q --rebase --autostash origin main 2>&1 | Add-Content -Encoding utf8 $log
    if ($LASTEXITCODE -ne 0) { git rebase --abort 2>&1 | Out-Null; Add-Content -Encoding utf8 $log 'revisions: pull failed, push left for the next run' } else {
    git push -q origin main 2>&1 | Add-Content -Encoding utf8 $log }
  }
} elseif ($job -eq 'cfr') {
  # Weekly: the CFR parts changed since the last run, and the Federal Register section. The text goes to R2; only status.json (and the
  # version stamp, when nobody else has index.html open) is committed.
  $py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
  $log = Join-Path $repo 'data\raw\cfr_weekly.log'
  Add-Content -Encoding utf8 $log ('=== ' + (Get-Date -Format s))
  & $py -u scripts/ecfr_refresh.py --update --publish 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
  if ($LASTEXITCODE -ne 0) { Add-Content -Encoding utf8 $log "ecfr_refresh.py failed ($LASTEXITCODE)" }
  & $py -u scripts/build_fedreg.py 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
  if ($LASTEXITCODE -ne 0) { Add-Content -Encoding utf8 $log "build_fedreg.py failed ($LASTEXITCODE)" }
  if ((git symbolic-ref -q --short HEAD) -ne 'main') { Add-Content -Encoding utf8 $log 'cfr: another session is mid-rebase or on another branch, commit left for the next run' }
  elseif (git status --porcelain -- docs/data/cfr/status.json) {
    $files = @('docs/data/cfr/status.json')
    if (-not (git status --porcelain -- docs/index.html docs/data/asof.js)) {
      sh scripts/stamp.sh 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
      & $py scripts/fix_text.py 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
      $files += 'docs/index.html', 'docs/data/asof.js'
    }
    git add -- $files 2>&1 | Out-Null
    git commit -q -m 'CFR: weekly update' -- $files 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
    git pull -q --rebase --autostash origin main 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
    if ($LASTEXITCODE -ne 0) { git rebase --abort 2>&1 | Out-Null; Add-Content -Encoding utf8 $log 'cfr: pull failed, push left for the next run' } else {
    git push -q origin main 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log }
  }
  Add-Content -Encoding utf8 $log 'done'
} elseif ($job -eq 'uscode') {
  # Weekly: a new release of the U.S. Code when there is one, and the act pages made from it. Nearly everything goes to R2; only the
  # small files in docs/data (and the version stamp, when nobody else has index.html open) are committed.
  $py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
  $log = Join-Path $repo 'data\raw\uscode_weekly.log'
  Add-Content -Encoding utf8 $log ('=== ' + (Get-Date -Format s))
  & $py -u scripts/uscode_weekly.py 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
  $ok = $LASTEXITCODE -eq 0
  $files = @('docs/data/act-names.js', 'docs/data/act-aliases.js', 'docs/data/usctext-meta.js')
  if (-not $ok) { Add-Content -Encoding utf8 $log 'uscode_weekly.py failed; nothing committed' }
  elseif ((git symbolic-ref -q --short HEAD) -ne 'main') { Add-Content -Encoding utf8 $log 'uscode: another session is mid-rebase or on another branch, commit left for the next run' }
  elseif (git status --porcelain -- $files) {
    if (-not (git status --porcelain -- docs/index.html docs/data/asof.js)) {
      sh scripts/stamp.sh code 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
      $files += 'docs/index.html'
    }
    git add -- $files 2>&1 | Out-Null
    git commit -q -m 'U.S. Code and act pages: weekly update' -- $files 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
    git pull -q --rebase --autostash origin main 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
    if ($LASTEXITCODE -ne 0) {   # nearly always the version stamps in index.html: take the pulled copy; anything else is undone
      git checkout --ours docs/index.html 2>&1 | Out-Null; git add docs/index.html 2>&1 | Out-Null
      git -c core.editor=true rebase --continue 2>&1 | Out-Null
    }
    if (Test-Path .git/rebase-merge) { git rebase --abort 2>&1 | Out-Null; Add-Content -Encoding utf8 $log 'uscode: pull failed, push left for the next run' } else {
      git push -q origin main 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log
      if ($LASTEXITCODE -ne 0) {   # someone pushed in between: once more
        git pull -q --rebase --autostash origin main 2>&1 | Out-Null
        if (Test-Path .git/rebase-merge) { git rebase --abort 2>&1 | Out-Null; Add-Content -Encoding utf8 $log 'uscode: second pull failed, push left for the next run' }
        else { git push -q origin main 2>&1 | ForEach-Object { "$_" } | Add-Content -Encoding utf8 $log }
      }
    }
  }
  Add-Content -Encoding utf8 $log 'end'
} else {
  $running = (Get-CimInstance Win32_Process -Filter "name='powershell.exe'").CommandLine -join "`n"
  if (($running -split "`n" | Where-Object { $_ -match 'media_daily\.ps1' }).Count -gt 0) { exit 0 }
  & "$repo\scripts\media_daily.ps1"
}
