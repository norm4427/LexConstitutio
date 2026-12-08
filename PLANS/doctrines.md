# Doctrine landing pages (`#/doctrines`)

Owner's ask (Dec 8, 2026): a landing page for every major constitutional law doctrine, linking the Guide sections, cases
and articles already on the site; a clickable grouped chart on the home page; and on each page a way to organize the
material by the stances people take. Claude was given latitude to improve the plan.

## Built (phase 1)
- `scripts/doctrine_taxonomy.py`: 34 doctrines in 8 groups. Each names its Guide topics, Advanced doctrine sections,
  Originalist's Corner topics, case topic tags, Supreme Court Database issue codes, an article-matching pattern, and 2-3
  camps (description written by Claude, leading opinions by citation with the opinion meant, associated names).
- `scripts/build_doctrines.py` → `docs/data/doctrines.js` (pages) and `docs/data/doctrines-index.js` (home map, 6 KB).
  Cases: curated lists first, then tags and SCDB issues ranked by citation PageRank (max 400 per page). Articles: Guide
  reading lists, then title matches, then abstract matches (when the article carries one of the doctrine's topics), by
  citations (max 300). The one "commerce clause" tag is split into Congress's power and the dormant Commerce Clause by
  SCDB issue (state tax/regulation codes go to dormant).
- `docs/app-doctrines.js`, `docs/styles-doctrines.css`: home "Explore by doctrine" map (tiles sized by material, group
  colours from the validated dataviz palette, tooltip beside the pointer), the index page, and each doctrine page with
  an "Organize by" toggle: Material / Doctrine camps / Interpretive method / Justices (SCDB lineups; once camp labels
  exist, each justice's votes split by camp).
- Reachable from the home page, Learning menu and the site map.

## Phase 2: stance labels (local model)
- `scripts/doctrine_stances.py`: qwen3:8b sorts each page's cases (by the camp the holding supports) and articles (camp
  argued for, plus interpretive method) using only the site's summary/abstract text. A label is kept only with high
  confidence and a verbatim quote from the input; everything else is "none". About 2,100 cases and 4,700 articles.
- Labels land in `data/raw/doctrine_stances/labels.json`. Spot-check ~10 per doctrine kind before running
  `build_doctrines.py`, which publishes them; the pages mark them AI-assigned.
- Until then the Interpretive method view says only what an article discusses (keyword topics), not its side.

## Known limits
- The local model's case topic tags are noisy for broad tags (e.g. "commerce clause" on railroad-rate cases); they are
  shown as "Topic tag (AI)" and ranked below the curated cases.
- Camp descriptions are editorial summaries; keep them short and neutral, and name the opinion when it is not the Court's.
