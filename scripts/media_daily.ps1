# Daily media update, run unattended (no Claude session waits on it): YouTube, Guardian, NYT, GNews, newsdata, Event Registry, Google CSE and Chronicling America reads, rebuild,
# stamp, fix_text, then commit only the media files (and books.js, from the book citation refresh, and author-info.js, from the author-page refresh) and push. Started each morning by the "daily media searches" task.
#   powershell -ExecutionPolicy Bypass -File scripts/media_daily.ps1
# Log: data/raw/media/daily.log. NYT paces at ~13 s a request, so a full run can take over an hour.
# The APIs' daily quotas are shared: nothing else should run media_fetch.py the same day.
$ErrorActionPreference = 'Continue'
$repo = Split-Path $PSScriptRoot -Parent
Set-Location $repo
$env:PYTHONIOENCODING = 'utf-8'
$env:PATH = "$env:LOCALAPPDATA\Programs\Python\Python312;$env:PATH"
$log = Join-Path $repo 'data\raw\media\daily.log'
New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
function Log($m) { Add-Content $log ("{0:yyyy-MM-dd HH:mm} {1}" -f (Get-Date), $m) -Encoding utf8 }

Log 'start'
foreach ($step in 'search', 'guardian', 'nyt', 'newsapi', 'gnews', 'newsdata', 'eventregistry', 'cse', 'chronam', 'wayback') {
  $out = python -u scripts/media_fetch.py $step 2>&1 | Out-String
  Add-Content $log $out -Encoding utf8
  Log "media_fetch $step done"
}
# Book citation counts: resumable OpenAlex fetch within the daily free budget (about 1000 calls; media steps don't use OpenAlex).
Log 'books_cites start'
python -u scripts/books_cites.py --fetch 450 2>&1 | Out-String | Add-Content $log -Encoding utf8
python -u scripts/books_citers.py --fetch 120 2>&1 | Out-String | Add-Content $log -Encoding utf8
Log 'books_cites done'
# Author pages: OpenAlex affiliations (resumable within the day's OpenAlex budget, leaving a reserve), Wikipedia portraits, then rebuild author-info.js
# (affiliations, topics, photos, amicus briefs from the latest Parties & advocates data).
Log 'authors start'
# author_openalex.py stops when under 15% of the day's OpenAlex budget remains; it is resumable (cache data/raw/authors/). Rebuild only if something new was cached.
$h0 = (Get-FileHash data/raw/authors/oa_works.json -ErrorAction SilentlyContinue).Hash + (Get-FileHash data/raw/authors/oa_authors.json -ErrorAction SilentlyContinue).Hash + (Get-FileHash data/raw/authors/photos.json -ErrorAction SilentlyContinue).Hash
python -u scripts/author_openalex.py --passes 2 2>&1 | Out-String | Add-Content $log -Encoding utf8
python -u scripts/author_photos.py --max-minutes 40 2>&1 | Out-String | Add-Content $log -Encoding utf8
$h1 = (Get-FileHash data/raw/authors/oa_works.json -ErrorAction SilentlyContinue).Hash + (Get-FileHash data/raw/authors/oa_authors.json -ErrorAction SilentlyContinue).Hash + (Get-FileHash data/raw/authors/photos.json -ErrorAction SilentlyContinue).Hash
if ($h0 -ne $h1 -or -not (Test-Path docs/data/author-info.js)) { python -u scripts/build_authors.py 2>&1 | Out-String | Add-Content $log -Encoding utf8 } else { Log 'authors: nothing new' }
Log 'authors done'
python -u scripts/build_media.py 2>&1 | Out-String | Add-Content $log -Encoding utf8
& 'C:\Program Files\Git\bin\sh.exe' scripts/stamp.sh 2>&1 | Out-String | Add-Content $log -Encoding utf8
python scripts/fix_text.py 2>&1 | Out-String | Add-Content $log -Encoding utf8

$paths = @('docs/data/media-index.js', 'docs/data/media', 'docs/data/books.js', 'docs/data/author-info.js', 'docs/index.html')
git add -- $paths 2>&1 | Out-Null
git diff --cached --quiet -- $paths
if ($LASTEXITCODE -ne 0) {
  git commit -q -m "Media: daily reads ($(Get-Date -Format yyyy-MM-dd))" -m "Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>" -- $paths 2>&1 | Out-String | Add-Content $log -Encoding utf8
  git pull -q --rebase --autostash 2>&1 | Out-String | Add-Content $log -Encoding utf8
  if ($LASTEXITCODE -ne 0) {   # nearly always the version stamps in index.html: take the pulled copy; anything else is undone, never left half-merged
    git checkout --ours docs/index.html 2>&1 | Out-Null; git add docs/index.html 2>&1 | Out-Null
    git -c core.editor=true rebase --continue 2>&1 | Out-String | Add-Content $log -Encoding utf8
    if ($LASTEXITCODE -ne 0) { git rebase --abort 2>&1 | Out-Null; Log 'pull failed: the commit stays local until the next run' }
  }
  git push -q 2>&1 | Out-String | Add-Content $log -Encoding utf8
  Log ('pushed ' + (git log --oneline -1))
} else { Log 'no media changes' }
Log 'end'
