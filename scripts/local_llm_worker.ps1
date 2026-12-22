# Starts the unattended background jobs that need no Claude usage. Each runs in its own hidden process and keeps going
# after Claude Code closes or hits its usage limit. Safe to rerun: a job already running is left alone, and every job
# resumes from its cache.
#   powershell -File scripts/local_llm_worker.ps1
# Logs: data/raw/aibriefs/local_llm.log, data/raw/fulltext/fetch.log, reread.log, llm_cites.log
$repo = Split-Path $PSScriptRoot -Parent
$env:PYTHONIOENCODING = 'utf-8'
$py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
$ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Get-Process ollama -ErrorAction SilentlyContinue)) { Start-Process $ollama serve -WindowStyle Hidden; Start-Sleep 5 }
New-Item -ItemType Directory -Force "$repo\data\raw\aibriefs", "$repo\data\raw\fulltext" | Out-Null
$running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"

function Start-Job2($match, $pyargs, $log, $donePat) {
  if ($running -match "(?m)$match") { "already running: $match"; return }
  # a job whose log ends with its completion line stays stopped (delete the log or rerun it by hand to force a pass)
  if ($donePat -and (Test-Path "$repo\$log")) {
    $tail = [IO.File]::ReadAllBytes("$repo\$log"); $tail = $tail[([Math]::Max(0, $tail.Length - 600))..($tail.Length - 1)]
    $txt = ([Text.Encoding]::UTF8.GetString($tail) -replace "`0", '')
    if ($txt -match $donePat) { "finished, skipped: $match"; return }
  }
  Start-Process powershell -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList @('-NoProfile', '-Command',
    "& '$py' -u $pyargs *>> $log")
  "started: $match"
}

# 1. AI case briefs: moved into the local-model chain at 17 (article work first, then briefs).
# 2. Full-text fetch for "Works cited": direct hosts, then Digital Commons PDFs through the Wayback Machine
Start-Job2 'fulltext_cites.py fetch\s*$' 'scripts/fulltext_cites.py fetch' 'data/raw/fulltext/fetch.log' '(?<!\d)0 articles to read'
# 3. Re-read the texts fetched before the OCR-snippet capture existed (ids in data/raw/fulltext/_reread.txt)
if (Test-Path "$repo\data\raw\fulltext\_reread.txt") {
  Start-Job2 'ids=' 'scripts/fulltext_cites.py fetch ids=data/raw/fulltext/_reread.txt' 'data/raw/fulltext/reread.log'
}
# 4. Local model reads the citation fragments the patterns could not parse
# Paused by the owner (Nov 30): low yield (~1 extra citation per article); delete data/raw/fulltext/PAUSED_CITES to resume.
if (Test-Path "$repo\data\raw\fulltext\PAUSED_CITES") { 'paused by owner: local_llm_cites.py' } else {
  Start-Job2 'local_llm_cites\.py' 'scripts/local_llm_cites.py' 'data/raw/fulltext/llm_cites.log'
}
# 5. CORE harvest (key active to ~Dec 29, 2026): 4 shards, resumable. Output in data/raw/core/
New-Item -ItemType Directory -Force "$repo\data\raw\core" | Out-Null
foreach ($i in 0..3) { Start-Job2 "core_harvest\.py 100000 $i 4" "scripts/core_harvest.py 100000 $i 4" "data/raw/core/harvest$i.log" "finished \d+" }
# 6. Caselaw Access Project opinion texts (U.S. Reports 150-572, S. Ct. 134-140) for the case citations pipeline
Start-Job2 'cap_text_fetch\.py' 'scripts/cap_text_fetch.py' 'data/raw/cap/text_fetch.log' 'done\s*$'
# 7. Case citations: opinion PDFs for cases CAP does not cover (needs case_cites.py cap to have run first)
Start-Job2 'case_cites\.py pdf' 'scripts/case_cites.py pdf' 'data/raw/casecites/pdf.log' 'pdf cases to read 0\s*$'
# 8. Resolve the Court's law review citations to real articles (Crossref, OpenAlex); rerun after case_cites.py pdf adds more
Start-Job2 'case_cites_resolve\.py' 'scripts/case_cites_resolve.py' 'data/raw/casecites/resolve.log' 'finished \d+'
# 9. CourtListener (about 125 requests a day): citation counts after 2019, then summaries; stops when the quota is gone and is restarted by the next run
Start-Job2 'courtlistener_daily\.py' 'scripts/courtlistener_daily.py' 'data/raw/courtlistener_daily.log'
# 10. Local model parses author/title of the Court's unresolved law review citations (rerun after case_cites_resolve.py progresses)
Start-Job2 'case_cites_parse\.py' 'scripts/case_cites_parse.py' 'data/raw/casecites/parse.log' '(?<!\d)0 to parse'
# 11. Book candidates from Open Library subject searches (phase 6)
Start-Job2 'books_harvest\.py' 'scripts/books_harvest.py' 'data/raw/books_cands/harvest.log' 'finished \d+'
# 12. Local model sorts the book candidates into the Books sections (phase 6)
Start-Job2 'books_classify\.py' 'scripts/books_classify.py' 'data/raw/books_cands/classify.log' 'finished \d+'
# 13. Citation extraction from CORE texts (polls for new texts)
Start-Job2 'core_cites\.py' 'scripts/core_cites.py --loop' 'data/raw/core/cites.log'
# 14. Strict yes/no check of added books (phase 6); then run books_verify.py --prune
Start-Job2 'books_verify\.py' 'scripts/books_verify.py' 'data/raw/books_cands/verify.log' 'finished \d+'
# 15. Local-model tags for articles with CORE texts: moved into the local-model chain at 17.
# 16. CORE repository identity per hit, for free-copy landing URLs (phase 4); then build free-copy links from repo_urls.jsonl
Start-Job2 'core_repo_urls\.py' 'scripts/core_repo_urls.py' 'data/raw/core/repo_urls.log' 'finished'
# 17. Local-model chain (owner, Dec 15 2026): article work first, then the AI case briefs, so the GPU never sits idle at a cap.
#   a. abstracts for articles with no real abstract (review store data/raw/abstracts/local_abstracts.json, not live;
#      publish with local_llm_abstracts.py --publish after a spot-check)
#   b. subject tags for articles with CORE texts (review store data/raw/enrich/tags.json, not live)
#   b2. 50-state survey issues (17b below)
#   c. AI case briefs (review store data/raw/aibriefs/local_briefs.json ONLY: nothing reaches the site until the briefs are
#      reviewed). No per-run cap that matters (100000); the job stops for good only when a pass writes 0 briefs.
# A finished article job runs again when site-data/articles/articles.js is newer than its log (new journals or articles were added), so
# new articles get abstracts and tags before more briefs are written; a rerun skips everything already in its store.
# Flags that stop a step: data/raw/abstracts/PAUSED, data/raw/enrich/TAGS_PAUSED, data/raw/aibriefs/PAUSED.
$artJs = "$repo\site-data\articles\articles.js"
function Get-DonePat($log, $pat) {
  if ((Test-Path "$repo\$log") -and (Test-Path $artJs) -and ((Get-Item $artJs).LastWriteTime -gt (Get-Item "$repo\$log").LastWriteTime)) { '' } else { $pat }
}
New-Item -ItemType Directory -Force "$repo\data\raw\abstracts", "$repo\data\raw\enrich" | Out-Null
if (Test-Path "$repo\data\raw\abstracts\PAUSED") { 'paused by flag: local_llm_abstracts.py' }
else { Start-Job2 'local_llm_abstracts\.py' 'scripts/local_llm_abstracts.py --generate 100000' 'data/raw/abstracts/run.log' (Get-DonePat 'data/raw/abstracts/run.log' 'finished \d+ abstracts this run') }
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if (Test-Path "$repo\data\raw\enrich\TAGS_PAUSED") { 'paused by flag: enrich_tags.py' }
elseif ($running -match 'local_llm_abstracts\.py') { 'waiting for the abstracts job: enrich_tags.py' }
else { Start-Job2 'enrich_tags\.py' 'scripts/enrich_tags.py' 'data/raw/enrich/tags.log' (Get-DonePat 'data/raw/enrich/tags.log' 'finished \d+') }
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
# 17b. (owner, Dec 17 2026) more 50-state survey issues, after the article work and before the briefs: the local model sorts each
# state into a stance on the issues in data/state_issues_queue.json (review store data/raw/state_issues_llm/results.jsonl, NOT live;
# a session spot-checks it and moves checked rows into data/state_issues.json). Flag data/raw/state_issues_llm/PAUSED stops it.
if (Test-Path "$repo\data\raw\state_issues_llm\PAUSED") { 'paused by flag: local_llm_state_issues.py' }
elseif ($running -match 'local_llm_abstracts\.py|enrich_tags\.py') { 'waiting for article work: local_llm_state_issues.py' }
else { New-Item -ItemType Directory -Force "$repo\data\raw\state_issues_llm" | Out-Null
  Start-Job2 'local_llm_state_issues\.py' 'scripts/local_llm_state_issues.py' 'data/raw/state_issues_llm/run.log' 'finished all issues' }
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
# 17c. (owner, Dec 21 2026) structured article summaries (scripts/local_llm_summaries.py), then interpretive-method tags on
# opinions (scripts/local_llm_methods.py), both ahead of the AI briefs. Review stores only, NOT live: data/raw/summaries,
# data/raw/methods. While either is unfinished the briefs are held with PAUSED + PAUSED_FOR_ARTICLES in data/raw/aibriefs; both
# flags are lifted here when the two logs say finished, and the briefs start again. A PAUSED flag set by hand (without
# PAUSED_FOR_ARTICLES) is never touched. (Since Dec 21, 2026 the briefs are held that way until the brief review has a new method.) data/raw/summaries/PAUSED or data/raw/methods/PAUSED stops a step and lets the next go.
New-Item -ItemType Directory -Force "$repo\data\raw\summaries", "$repo\data\raw\methods", "$repo\data\raw\aibriefs" | Out-Null
$bp = "$repo\data\raw\aibriefs\PAUSED"; $bm = "$repo\data\raw\aibriefs\PAUSED_FOR_ARTICLES"
$held = $false
# the new journals' relevance check (25) goes first: delete data/raw/lrc/relevance.log to run it again after build_new_openalex.py
if (Test-Path "$repo\data\raw\lrc\PAUSED") { 'paused by flag: local_llm_relevance.py' }
else { Start-Job2 'local_llm_relevance\.py' 'scripts/local_llm_relevance.py' 'data/raw/lrc/relevance.log' 'finished \d+' }
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if ($running -match 'local_llm_relevance\.py|local_llm_abstracts\.py|enrich_tags\.py|local_llm_state_issues\.py') { 'waiting for article work: local_llm_summaries.py, local_llm_methods.py'; $held = $true }
else {
  if (Test-Path "$repo\data\raw\summaries\PAUSED") { 'paused by flag: local_llm_summaries.py' }
  else { $r = Start-Job2 'local_llm_summaries\.py' 'scripts/local_llm_summaries.py --generate 100000' 'data/raw/summaries/run.log' 'finished \d+ summaries'; $r; if ($r -notmatch '^finished') { $held = $true } }
  if ($held) { 'waiting for the summaries: local_llm_methods.py' }
  elseif (Test-Path "$repo\data\raw\methods\PAUSED") { 'paused by flag: local_llm_methods.py' }
  else { $r = Start-Job2 'local_llm_methods\.py' 'scripts/local_llm_methods.py --generate 100000' 'data/raw/methods/run.log' 'finished \d+ cases'; $r; if ($r -notmatch '^finished') { $held = $true } }
}
if ($held) { if (-not (Test-Path $bp)) { New-Item -ItemType File $bp, $bm | Out-Null } }
elseif (Test-Path $bm) { Remove-Item $bp, $bm -Force -ErrorAction SilentlyContinue }
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if (Test-Path "$repo\data\raw\aibriefs\PAUSED") { 'paused by flag: local_llm_briefs.py' }
elseif ($running -match 'local_llm_abstracts\.py|enrich_tags\.py|local_llm_state_issues\.py') { 'waiting for article work and state issues: local_llm_briefs.py' }
else { New-Item -ItemType Directory -Force "$repo\data\raw\aibriefs" | Out-Null
  Start-Job2 'local_llm_briefs\.py' 'scripts/local_llm_briefs.py --generate 100000' 'data/raw/aibriefs/local_llm.log' 'DONE 0 briefs this run' }
# 18. Local-model tags for Supreme Court cases (phase 5 for cases; review store data/raw/enrich/case_tags.json, not live). Starts only
# after the abstracts job (17) is no longer running; data/raw/enrich/CASE_TAGS_PAUSED stops it at the next case and keeps it from starting.
# re-read the process list: job 17 may have been started a moment ago by this same run
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if (Test-Path "$repo\data\raw\enrich\CASE_TAGS_PAUSED") { 'paused by flag: enrich_case_tags.py' }
elseif ($running -match 'local_llm_abstracts\.py') { 'waiting for the abstracts job: enrich_case_tags.py' }
else { Start-Job2 'enrich_case_tags\.py' 'scripts/enrich_case_tags.py' 'data/raw/enrich/case_tags.log' 'finished \d+' }
# 19. Circuit courts (PLANS/circuit-courts.md): CourtListener quarterly bulk dumps (no API quota) downloaded with resume, then filtered
# to published court of appeals opinions 2010+. No GPU. The filter process waits for each download to complete.
New-Item -ItemType Directory -Force "$repo\data\raw\circuits" | Out-Null
Start-Job2 'circuit_bulk\.py download' 'scripts/circuit_bulk.py download' 'data/raw/circuits/download.log' 'finished downloads'
Start-Job2 'circuit_bulk\.py all' 'scripts/circuit_bulk.py all' 'data/raw/circuits/bulk.log' 'finished all'
# 20. Circuit courts, full rebuild once the opinions filter has finished (--force completes shards built from partial files): flag constitutional
# cases, 200-case sample (data/raw/circuits/flag_sample.md), reader shards, docs/data/circuit-index + circuits.js, R2 upload. A session then
# spot-checks the sample, verifies the pages and commits docs/data/circuit* (PLANS/circuit-courts.md, Status).
if (Test-Path "$repo\data\raw\circuits\op\DONE") {
  Start-Job2 'build_circuits\.py' 'scripts/build_circuits.py --sample 200 --all --force --workers 3' 'data/raw/circuits/build.log' 'finished build_circuits'
}
# 21. Circuit courts daily refresh from the courts' RSS feeds (scripts/circuit_daily.ps1): at most once a day, after noon, hidden.
$cdLast = "$repo/data/raw/circuits/daily/LAST_RUN"
$cdToday = Get-Date -Format yyyy-MM-dd
$cdRunning = (Get-CimInstance Win32_Process -Filter "name='powershell.exe'").CommandLine -join "`n"
if ((Get-Date).Hour -lt 12) { 'not yet (after noon): circuit_daily.ps1' }
elseif ((Test-Path $cdLast) -and ((Get-Content $cdLast -TotalCount 1) -eq $cdToday)) { 'done today: circuit_daily.ps1' }
elseif ($cdRunning -match 'circuit_daily\.ps1') { 'already running: circuit_daily.ps1' }
else { Start-Process powershell -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command',
    "& '$repo/scripts/circuit_daily.ps1' *>> data/raw/circuits/daily/run.log"); 'started: circuit_daily.ps1' }
# 22. Circuit splits (PLANS/circuit-courts.md phase 3): the local model checks each decision build_splits.py --scan flagged
# (review store data/raw/splits/llm.json, not live). Queued behind the case tags job (18): starts only once case_tags.log says
# finished and that job is not running, and only after data/raw/splits/hits.jsonl exists. data/raw/splits/PAUSED stops it.
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
$ctLog = "$repo\data\raw\enrich\case_tags.log"
# Read with shared access: the running job keeps the log open, and a plain ReadAllText then throws.
$ctText = ''
if (Test-Path $ctLog) { try { $fs = [IO.File]::Open($ctLog, 'Open', 'Read', 'ReadWrite'); $sr = New-Object IO.StreamReader($fs); $ctText = $sr.ReadToEnd(); $sr.Close() } catch { $ctText = '' } }
$ctDone = ($ctText -replace "`0", '') -match 'finished \d+'
# The phrase scan (a few minutes, no GPU) reruns whenever the circuit index is newer than its last report; the model job waits for it.
$spReport = "$repo\data\raw\splits\report.md"; $spIndex = "$repo\docs\data\circuits.js"
$spStale = -not (Test-Path $spReport) -or ((Get-Item $spIndex).LastWriteTime -gt (Get-Item $spReport).LastWriteTime)
if (Test-Path "$repo\data\raw\splits\PAUSED") { 'paused by flag: local_llm_splits.py' }
elseif ($running -match 'build_splits\.py') { 'phrase scan running: local_llm_splits.py waits' }
elseif ($spStale) { New-Item -ItemType Directory -Force "$repo\data\raw\splits" | Out-Null
  Start-Job2 'build_splits\.py' 'scripts/build_splits.py --all' 'data/raw/splits/run.log'; 'local_llm_splits.py waits for the scan' }
elseif ($running -match 'enrich_case_tags\.py' -or -not $ctDone) { 'waiting for the case tags job: local_llm_splits.py' }
else { Start-Job2 'local_llm_splits\.py' 'scripts/local_llm_splits.py' 'data/raw/splits/llm2.log' 'finished \d+' }
# 23. Doctrine pages, stance sorting (PLANS/doctrines.md): the local model sorts each doctrine page's cases and articles into
# its camps (review store data/raw/doctrine_stances/, published by build_doctrines.py after a spot-check). Same model as the
# case tags job; queued behind it. data/raw/doctrine_stances/PAUSED stops it.
New-Item -ItemType Directory -Force "$repo\data\raw\doctrine_stances" | Out-Null
if (Test-Path "$repo\data\raw\doctrine_stances\PAUSED") { 'paused by flag: doctrine_stances.py' }
elseif ($running -match 'enrich_case_tags\.py' -or -not $ctDone) { 'waiting for the case tags job: doctrine_stances.py' }
else { Start-Job2 'doctrine_stances\.py' 'scripts/doctrine_stances.py' 'data/raw/doctrine_stances/run.log' 'finished \d+' }

# Illinois Compiled Statutes mirror from ftp.ilga.gov (no GPU; robots crawl-delay 10 s, about 8 days from Dec 8).
# data/raw/statecodes/il/PAUSED pauses it; DONE means finished; STOPPED means the server refused (read it, don't retry).
if ((Test-Path "$repo\data\raw\statecodes\il\DONE") -or (Test-Path "$repo\data\raw\statecodes\il\STOPPED")) { 'finished or stopped: fetch_illinois_code.py' }
else { Start-Job2 'fetch_illinois_code\.py' 'scripts/fetch_illinois_code.py' 'data/raw/statecodes/il/run.log' '' }

# 24. Lower-court direction second opinion (build_models.lc_estimates): the local model reads each test-era decided case and each
# pending case, says who won below and the SCDB direction (review store data/raw/lcdir/llm.json). It waits itself while another
# local-model job holds the GPU. data/raw/lcdir/PAUSED stops it; `python scripts/local_llm_lcdir.py --eval` scores it.
New-Item -ItemType Directory -Force "$repo\data\raw\lcdir" | Out-Null
if (Test-Path "$repo\data\raw\lcdir\PAUSED") { 'paused by flag: local_llm_lcdir.py' }
else {
  # needs pandas and scikit-learn (build_models.py), which only Python 3.10 has here
  $py = "$env:LOCALAPPDATA\Programs\Python\Python310\python.exe"
  Start-Job2 'local_llm_lcdir\.py' 'scripts/local_llm_lcdir.py' 'data/raw/lcdir/run.log' 'finished \d+'
  $py = "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe"
}

# 25. More journals (PLANS/more-journals.md): the local model checks whether each additional-journal article that matched
# only on abstract keywords is really about constitutional law (review store data/raw/lrc/relevance.json; merge_new.py adds
# only "yes" answers). data/raw/lrc/PAUSED stops it.
# (started at 17c, before the summaries)
# The owner paused the briefs job (1) on Dec 14 until this check is done: once relevance.log says finished, lift the pause.
if ((Test-Path "$repo\data\raw\lrc\BRIEFS_PAUSED_FOR_RELEVANCE") -and (Test-Path "$repo\data\raw\lrc\relevance.log")) {
  $rt = ''
  try { $fs = [IO.File]::Open("$repo\data\raw\lrc\relevance.log", 'Open', 'Read', 'ReadWrite'); $sr = New-Object IO.StreamReader($fs, [Text.Encoding]::Unicode); $rt = $sr.ReadToEnd() -replace "`0", ''; $sr.Close() } catch { $rt = '' }
  if ($rt -match 'finished \d+ articles') {
    Remove-Item "$repo\data\raw\aibriefs\PAUSED", "$repo\data\raw\lrc\BRIEFS_PAUSED_FOR_RELEVANCE" -Force
    Start-Job2 'local_llm_briefs\.py' 'scripts/local_llm_briefs.py --generate 100000' 'data/raw/aibriefs/local_llm.log' 'DONE 0 briefs this run'
  }
}

# 26. Cert watch (scripts/cert_watch.py, PLANS/circuit-courts.md phase 4): first walk of every Supreme Court docket page for
# October Terms 2024-2026 plus the order lists, at most one request every 1.5 s. No GPU. Daily top-ups run from scotus_daily.py.
New-Item -ItemType Directory -Force "$repo\data\raw\certwatch" | Out-Null
Start-Job2 'cert_watch\.py' 'scripts/cert_watch.py --orders --fetch --terms 26 25 24' 'data/raw/certwatch/backfill.log' 'fetch done'

# 27. Statutes cited by law review articles (scripts/article_statutes.py scan): regex only, no GPU, no network. Reads the CORE
# full texts for code citations into data/raw/statute_art/hits.jsonl, skipping articles already scanned; runs again once a
# day so texts the CORE harvest adds are picked up. `python scripts/article_statutes.py build` publishes docs/data/stat-art/.
# data/raw/statute_art/PAUSED stops it.
New-Item -ItemType Directory -Force "$repo\data\raw\statute_art" | Out-Null
$saLog = "$repo\data\raw\statute_art\scan.log"
if (Test-Path "$repo\data\raw\statute_art\PAUSED") { 'paused by flag: article_statutes.py' }
elseif ((Test-Path $saLog) -and (Get-Item $saLog).LastWriteTime -gt (Get-Date).AddHours(-24)) { 'ran in the last day: article_statutes.py' }
else { Start-Job2 'article_statutes\.py' 'scripts/article_statutes.py scan' 'data/raw/statute_art/scan.log' }

# 28. Good-law status for circuit decisions (scripts/build_circuit_citator.py): the first full read of every court of appeals
# opinion from the public R2 mirror (network and CPU only, no GPU), resumable; it writes data/raw/citator_circuit/FULL when no
# opinion failed, and from then on the daily circuit refresh (item 21) reads only new opinions and rebuilds docs/data/ccit.
# data/raw/citator_circuit/PAUSED stops it.
New-Item -ItemType Directory -Force "$repo\data\raw\citator_circuit" | Out-Null
if (Test-Path "$repo\data\raw\citator_circuit\PAUSED") { 'paused by flag: build_circuit_citator.py' }
elseif (Test-Path "$repo\data\raw\citator_circuit\FULL") { 'first read done: build_circuit_citator.py (daily refresh keeps it current)' }
else { Start-Job2 'build_circuit_citator\.py' 'scripts/build_circuit_citator.py --fetch --workers 6' 'data/raw/citator_circuit/fetch.log' }

# 29. Good-law candidates for circuit decisions (scripts/local_llm_ccit.py): the local model checks each sentence that a word
# search flagged as limiting, questioning or declining to follow an earlier decision (data/raw/citator_circuit/candidates.jsonl,
# rewritten by each build). Confirmed ones appear after the next daily circuit refresh, as AI-checked orange or yellow signals.
# Waits for the first full read (28) and for article work (17a, 17b); runs again when the candidates file is newer than its log.
# data/raw/citator_circuit/LLM_PAUSED stops it.
$ccC = "$repo\data\raw\citator_circuit\candidates.jsonl"; $ccL = "$repo\data\raw\citator_circuit\llm.log"
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if (Test-Path "$repo\data\raw\citator_circuit\LLM_PAUSED") { 'paused by flag: local_llm_ccit.py' }
elseif (-not (Test-Path "$repo\data\raw\citator_circuit\FULL") -or -not (Test-Path $ccC)) { 'waiting for the first full read: local_llm_ccit.py' }
elseif ($running -match 'local_llm_abstracts\.py|enrich_tags\.py') { 'waiting for article work: local_llm_ccit.py' }
else {
  $pat = if ((Test-Path $ccL) -and (Get-Item $ccC).LastWriteTime -gt (Get-Item $ccL).LastWriteTime) { '' } else { 'finished \d+ confirmed' }
  Start-Job2 'local_llm_ccit\.py' 'scripts/local_llm_ccit.py' 'data/raw/citator_circuit/llm.log' $pat
}

# 31. Courts of appeals treatment of Supreme Court cases (scripts/local_llm_csc.py): the local model checks each sentence of a
# court of appeals majority that a word search flagged as questioning or limiting a Supreme Court decision
# (data/raw/citator_csc/candidates.jsonl, rewritten by each build_circuit_sc_citator.py build). Confirmed ones appear on the
# case page's "Courts of appeals" list after the Monday circuit refresh, labelled AI-checked. Waits for article work (17a, 17b)
# and the circuit good-law check (29); runs again when the candidates file is newer than its log. data/raw/citator_csc/LLM_PAUSED stops it.
$cscC = "$repo\data\raw\citator_csc\candidates.jsonl"; $cscL = "$repo\data\raw\citator_csc\llm.log"
Start-Sleep 3; $running = (Get-CimInstance Win32_Process -Filter "name='python.exe'").CommandLine -join "`n"
if (Test-Path "$repo\data\raw\citator_csc\LLM_PAUSED") { 'paused by flag: local_llm_csc.py' }
elseif (-not (Test-Path $cscC)) { 'waiting for candidates: local_llm_csc.py' }
elseif ($running -match 'local_llm_abstracts\.py|enrich_tags\.py|local_llm_ccit\.py') { 'waiting for article work or the circuit check: local_llm_csc.py' }
else {
  $pat = if ((Test-Path $cscL) -and (Get-Item $cscC).LastWriteTime -gt (Get-Item $cscL).LastWriteTime) { '' } else { 'finished \d+ confirmed' }
  Start-Job2 'local_llm_csc\.py' 'scripts/local_llm_csc.py' 'data/raw/citator_csc/llm.log' $pat
}

# 30. Retired Dec 18, 2026: the azleg.gov crawl (scripts/fetch_arizona_code.py) is replaced by AZLex (scripts/azlex_adapter.py),
# which already holds azleg.gov's 2026 compilation. Not started any more; its partial cache stays in data/raw/statecodes/az/.
