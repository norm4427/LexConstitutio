---
name: lex-scotus-refresh
description: Weekdays 10:20 AM and 4:20 PM ET: argument audio, new decisions and opinion PDFs for the Supreme Court page
model: haiku
---

Supreme Court refresh for the Lex Constitutio site. Repo: C:\Users\jakbe\Documents\Claude\ConLawReview\LexConstitutio. Keep this run very short: the user is on the Pro plan and wants usage conserved. Do not read data files or investigate anything beyond what is below.

1. Run this one command from the repo root (Bash tool; it takes about 1–2 minutes, so give it a 600000 ms timeout):
   "$LOCALAPPDATA/Programs/Python/Python312/python.exe" scripts/scotus_daily.py
   The script does everything itself: refreshes the docket from supremecourt.gov and Oyez, marks cases argued once the Court posts their audio, adds newly decided cases and opinion PDFs to docs/data/scotus.js, runs scripts/stamp.sh then scripts/fix_text.py, and, only if something changed, commits only docs/data/docket.js, docs/data/scotus.js and docs/index.html, runs git pull --rebase and pushes.
2. Reply with the script's output lines (they are short), ending with its RESULT line. If it printed FAILED or PUSH FAILED, quote the error in one or two lines and stop: do not try to fix it, stash, reset or switch branches (other sessions share this checkout).