# Circuit courts daily refresh (PLANS/circuit-courts.md, Phase 2): new published opinions from the courts' RSS feeds
# (circuit_daily.py; no CourtListener API calls, never the Fourth Circuit's site), then the site index, the R2 upload of new
# reader shards, and a commit of docs/data/circuit* only. Started by scripts/local_llm_worker.ps1 (item 21) at most once a day.
#   powershell -ExecutionPolicy Bypass -File scripts/circuit_daily.ps1
$repo = Split-Path $PSScriptRoot -Parent
Set-Location $repo
$env:PYTHONIOENCODING = 'utf-8'
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$sh = 'C:\Program Files\Git\bin\sh.exe'
$stamp = "$repo\data\raw\circuits\daily\LAST_RUN"
New-Item -ItemType Directory -Force "$repo\data\raw\circuits\daily" | Out-Null
"$(Get-Date -Format s) start"
# The feed refresh can run on GitHub Actions instead (.github/workflows/circuit-refresh.yml). Once that is switched on, create
# data/raw/circuits/daily/ON_ACTIONS: this script then leaves the feeds and the index to it and only runs the Monday citators.
$actions = Test-Path "$repo\data\raw\circuits\daily\ON_ACTIONS"
$busy = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if ($actions) { 'feeds and index: on GitHub Actions (ON_ACTIONS); Monday citators only'; git pull -q --rebase --autostash origin main }
else {
& $py -u scripts/circuit_daily.py
if ($LASTEXITCODE -ne 0) { "circuit_daily.py failed ($LASTEXITCODE)"; exit 1 }
# a full rebuild (launcher item 20) owns the index while it runs
$busy = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if ($busy -match 'build_circuits\.py') { 'build_circuits.py is running; index left to it'; Get-Date -Format yyyy-MM-dd | Set-Content $stamp; exit 0 }
& $py -u scripts/build_circuits.py --index --upload
if ($LASTEXITCODE -ne 0) { "build_circuits.py failed ($LASTEXITCODE)"; exit 1 }
& $py -u scripts/build_circuit_judges.py   # judge pages follow the index
if ($LASTEXITCODE -ne 0) { "build_circuit_judges.py failed ($LASTEXITCODE)" }
}
# The citing lists and good-law records (site-data/ccit, site-data/csc) are rebuilt on GitHub every Monday from the opinions themselves
# (.github/workflows/citators.yml); a build here would use an old cache.
$cc = @()
# new decisions must reach the header search too (docs/data/sx is built from circuit-index and circuit-judges)
$sx = @()   # empty array: no extra path for git
& $py -u scripts/build_search_v2.py | Select-Object -Last 1
if ($LASTEXITCODE -ne 0) { "build_search_v2.py failed ($LASTEXITCODE)" } else { $sx = @('docs/data/sx') }
git add docs/data/circuit-index docs/data/circuits.js docs/data/circuit-sc-cites.js docs/data/circuit-judges.js docs/data/circuit-judges-info.js docs/data/circuit-judge $sx $cc
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
  & $sh scripts/stamp.sh | Out-Null
  & $py scripts/fix_text.py | Out-Null
  git add docs/index.html docs/data/circuit-index docs/data/circuits.js docs/data/circuit-sc-cites.js docs/data/circuit-judges.js docs/data/circuit-judges-info.js docs/data/circuit-judge $sx $cc
  # commit only these paths (other sessions share the checkout and may have their own staged files)
  git commit -q -m "Circuit courts: daily refresh from the courts' opinion feeds`n`nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -- docs/index.html docs/data/circuit-index docs/data/circuits.js docs/data/circuit-sc-cites.js docs/data/circuit-judges.js docs/data/circuit-judges-info.js docs/data/circuit-judge $sx $cc
  git push -q origin main
  if ($LASTEXITCODE -ne 0) {
    git pull -q --rebase --autostash origin main
    if ($LASTEXITCODE -ne 0) {   # nearly always the version stamps in index.html: take the pulled copy; anything else is undone, never left half-merged
      git checkout --ours docs/index.html; git add docs/index.html; git -c core.editor=true rebase --continue
      if ($LASTEXITCODE -ne 0) { git rebase --abort; 'pull failed: the commit stays local until the next run' }
    }
    git push -q origin main
  }
  if ($LASTEXITCODE -eq 0) { 'committed and pushed' } else { 'committed, not pushed' }
} else { 'no index changes' }
Get-Date -Format yyyy-MM-dd | Set-Content $stamp
"$(Get-Date -Format s) finished circuit_daily"
