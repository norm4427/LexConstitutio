---
name: lex-daily-media
description: Daily YouTube, Guardian and NYT reads for the Lex Constitutio media section
model: sonnet
---

Daily media update for the Lex Constitutio site. Repo: C:\Users\jakbe\Documents\Claude\ConLawReview\LexConstitutio. Keep this run very short: it only starts a background script and checks yesterday's result.

1. Read the last 15 lines of data/raw/media/daily.log (if it exists) and note yesterday's outcome (pushed or not, any errors such as quota or 429).
2. Check that no media_daily.ps1 is already running (Get-CimInstance Win32_Process for powershell with "media_daily" in its command line). If one is running, stop here and say so.
3. Start it detached so it keeps running after this session ends: Start-Process powershell -WindowStyle Hidden -WorkingDirectory <repo> -ArgumentList '-NoProfile','-ExecutionPolicy','Bypass','-File','scripts/media_daily.ps1'
4. Don't wait for it (NYT reads take over an hour). The script fetches YouTube, Guardian and NYT, rebuilds, stamps, runs fix_text, commits only the media files and pushes, logging to data/raw/media/daily.log.

End with one or two lines: that today's run was started, and yesterday's outcome from the log.
Note: the script also continues the author-page refresh each day (scripts/author_openalex.py for OpenAlex affiliations within the day's budget, scripts/author_photos.py for Wikipedia portraits, scripts/build_authors.py to rebuild docs/data/author-info.js) and commits that file. When reading yesterday's log, mention if the "authors" steps errored.