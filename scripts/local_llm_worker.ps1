# Starts the unattended background jobs that need no Claude usage. Each runs in its own hidden process and keeps going
# after Claude Code closes or hits its usage limit. Safe to rerun: both jobs resume from their caches.
#   powershell -File scripts/local_llm_worker.ps1
# Logs: data/raw/aibriefs/local_llm.log and data/raw/fulltext/fetch.log
$repo = Split-Path $PSScriptRoot -Parent
$env:PYTHONIOENCODING = 'utf-8'
$ollama = "$env:LOCALAPPDATA\Programs\Ollama\ollama.exe"
if (-not (Get-Process ollama -ErrorAction SilentlyContinue)) { Start-Process $ollama serve -WindowStyle Hidden; Start-Sleep 5 }
New-Item -ItemType Directory -Force "$repo\data\raw\aibriefs", "$repo\data\raw\fulltext" | Out-Null

# 1. AI case briefs with the local model (to the review store, not the live site)
Start-Process powershell -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList @('-NoProfile', '-Command',
  "& '$env:LOCALAPPDATA\Programs\Python\Python312\python.exe' -u scripts/local_llm_briefs.py --generate 5000 *>> data/raw/aibriefs/local_llm.log")

# 2. Full-text download for the "Works cited" citation extraction (regex-based; no model needed)
Start-Process powershell -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList @('-NoProfile', '-Command',
  "& '$env:LOCALAPPDATA\Programs\Python\Python312\python.exe' -u scripts/fulltext_cites.py fetch *>> data/raw/fulltext/fetch.log")
"Started. Logs: data/raw/aibriefs/local_llm.log, data/raw/fulltext/fetch.log"

