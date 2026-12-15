---
name: lex-cert-watch
description: "Cert watch / Petitions page (circuit phase 4): sources, robots limits, scripts, daily hook, Jack's \"capture everything\" goal"
metadata:
  node_type: memory
  type: project
  originSessionId: 60365505-08b5-4a5c-bf4a-ff1249f1f4f1
  modified: 2026-12-15T01:02:13.221Z
---

Jack approved the cert watch Dec 14, 2026 and said he'd like the site to capture everything the Supreme Court does, cert denials included.

- Sources: supremecourt.gov docket HTML pages (/docket/docketfiles/html/public/) and order lists (/orders/ordersofthecourt/<yy>, PDFs). The Court's /rss/ JSON is **disallowed by robots.txt**: don't use it. Crawl delay 1 s; scripts use 1.5 s. Only reachable from Jack's PC.
- Scripts: scripts/cert_watch.py (fetch, orders, lock file) + scripts/cert_build.py (parse, circuit links, numpy logistic model with Term backtest). Data docs/data/certwatch.js, certwatch-<year>.js, certwatch-links.js. Page #/petitions (docs/app-petitions.js), Supreme Court subtab.
- Daily: scotus_daily.py runs `cert_watch.py --daily` and rebuilds search when the files change. First walk = worker item 26.
- No GPU/Ollama use. Codex's codex-drafts-dec13 branch was reviewed; only its docket-number matching idea was reused.
- Possible next steps: older Terms (pre-2017 docket pages use a different layout), questions presented, applying the score to circuit decisions with no petition yet.

Related: [[lex-circuit-courts-scope]]
