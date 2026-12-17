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

## Dec 10: camp labels
- The local model's labels failed their spot-check (about 4 of 10 cases, 6 of 10 articles right); the job is paused
  (data/raw/doctrine_stances/PAUSED) and its labels are not used.
- Owner chose Claude labels for the top items: Claude (Sonnet) labelled the 15 most cited cases (with a summary) and 15 most
  cited articles (with an abstract) per doctrine, 868 items; 57 cases and 60 articles placed in a camp, the rest "none".
  Every quote checked verbatim; spot-check about 12/12 cases and 11/12 articles right. Only "argues from original meaning"
  method labels kept (24); the living/other method labels were about half right and were dropped.
- Stored in data/doctrine_labels.json (labels plus the evidence quote), read by build_doctrines.py. The Court's own
  leading opinions in the taxonomy also count as camp labels for the Justices view.

## Narrower doctrines (Dec 12)

- Jack asked for minor doctrine pages like Munsingwear vacatur, kept off the home map.
- `scripts/doctrine_minor.py` lists about 90, each with a parent major doctrine, an AI-written blurb (labelled), leading cases by citation, a case-name/summary regex (kept only within the parent's case set or constitutional cases) and an article title/abstract regex limited to the parent's article topics.
- `build_doctrines.py` builds them into the same data files with `minor: 1` and `parent`. Pages show crumbs to the parent; parent pages show a Narrower doctrines chip row; the index lists them under each parent. No camps for minors.
- Some pages are thin (e.g. Munsingwear: 3 cases, no articles). Grow by adding cites or tightening regexes, then rebuild.

## The text (Dec 17)

- Jack asked for the Constitution's words on each doctrine, plus a U.S. Code quote where a statute applies and a key opinion
  quote where a decision created or heavily shaped the doctrine.
- Picks in `scripts/doctrine_texts.py` (all 125 pages: 34 major, 91 narrower; narrower pages without their own clauses show the
  parent's). `scripts/build_doctrine_texts.py` checks every passage verbatim (Constitution: constitution.js; U.S. Code: R2 section
  text; opinions: the site's opinion text, or the Caselaw Access Project static copy for cases without site text) and writes
  docs/data/doctrine-texts.js. Scanned (OCR) opinions match word for word with stray scan marks ignored; those are listed on each
  run and were checked by hand. Shown as "The text" panel above "Organize by" (open on wide screens, collapsed on phones).
