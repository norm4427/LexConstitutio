# Scholarship map (Duet, Dec 19 2026)

_Written by Claude (AI) in Claude Duet for review. Storyboard: features track item 7 "scholarship maps", roadmap item 8.
Builds on the article-to-article links of PR #49 (merged)._

## What it does

- **#/scholarship**: one map mixing law review articles (circles), Supreme Court cases (squares), scholars (diamonds) and
  clauses (hexagons) around a focus: an article, a case, a scholar, a clause, or **your saved articles**. The focus sits in
  the middle; direct links sit on an inner ring and neighbours or suggestions on an outer ring, grouped by kind. Tap a point
  for its card (Open, Centre the map here); checkboxes hide a kind. The same links are listed under the map with where each
  came from, so phones and screen readers get everything without the drawing.
- **Where a link came from is marked** (roadmap: "mark matches from full text apart from title/abstract matches"): solid =
  full text (footnotes, or a Supreme Court opinion citing the article), dashed = an OpenAlex reference list, dotted = a case
  named only in the title, abstract or keywords. Authorship, clause and shared-citation links are thin grey lines.
- **"Articles its neighbours cite"**: on article pages (Citations tab, loaded only when the tab opens) and in the map.
  Neighbours are the 15 articles citing the most of the same works (bibliographic coupling; each cited article or case is
  weighted by how rare it is, so Marbury counts for little). A suggestion is an article cited by at least two neighbours
  that the article doesn't cite and that isn't newer than it. The article page also lists its nearest neighbours.
- **Your saved articles** (★ My list) as a focus: the map of your list, and the articles your saved articles' neighbours cite
  that aren't on your list.
- Entry points: article pages (Citations tab), author pages, clause annotations ("Scholarship map →" beside "See all N
  articles"), case pages (Citations tab).

## Data (scripts/build_scholar_graph.py, no network)

- Inputs already on the site: `docs/data/ft/art-*.js`, `docs/data/oa-refs.js`, `docs/data/articles.js`,
  `docs/data/constitution.js`. Nothing was fetched from OpenAlex, so the shared daily budget wasn't touched.
- Outputs: `docs/data/snb/art-<decade>.js` (15 files, about 3 MB, the largest 776 KB for the 2010s),
  `docs/data/snb-index.js`, `docs/data/snb-clauses.js` (22 KB: clause names and leading cases, so the map needn't load the
  2 MB constitution.js). Single-line `window.X=` files, like `docs/data/ft/`.
- This run: 19,944 articles with at least 3 cited works; 18,098 have neighbours (cosine at least 0.15, at least 3 shared
  works), 13,743 have suggestions, 47,721 suggestions in all. `--sample N` prints random articles with their neighbours and
  suggestions; the samples read right (a Free Exercise article gets "The Origins and Historical Understanding of Free
  Exercise of Religion" and "In Defense of Smith and Free Exercise Revisionism"; a treaty article gets "Customary
  International Law as Federal Common Law"; a voting-rights article gets "Understanding the Right to an Undiluted Vote").
- Everything else the map shows is read in the browser from existing files: footnote links, OpenAlex lists, title/abstract
  mentions (`docs/data/xl/`), clause lists (`docs/data/clause-articles.js`) and the author index.

## Files

- `scripts/build_scholar_graph.py` (new), `tests/scholar-graph.cjs` (new), README line.
- `docs/app-scholar-map.js` (new) and `docs/styles-scholar-map.css` (new; loaded by the script, so index.html has no new line).
- `docs/app.js`: the route, the header section for the route, the article-page hook, and three links (author, clause, case).
- `docs/data/snb/`, `docs/data/snb-index.js`, `docs/data/snb-clauses.js` (new data).

## Checks

- `node tests/scholar-graph.cjs` and `node tests/oa-refs.cjs` pass.
- jsdom at 1200 and 360 px: maps for an article, a case (Marbury), a scholar (Sunstein, Amar), a clause (Commerce) and a saved
  list render with no script errors and every point inside the drawing; tapping a point opens its card; hiding a kind
  removes it; the article-page block appears when the Citations tab opens.
- The drawings were exported from jsdom and rendered to pictures (light and dark colours, desktop and phone width) to check
  the layout and labels.
- **Not checked:** a real browser. This cloud session can't download Chrome (the hosts are blocked), so fonts, the label halo,
  tooltips and touch were not seen in a browser. Check desktop and phone width, light and dark, before merging.

## Left out

- **"Cases that discuss an article, with the passage"**: needs the article full texts, which are on the PC only. The map shows
  which Supreme Court opinions cite an article (from `docs/data/xl/`), but not the passage.
- Scholar-to-scholar links use the decades of footnote data a scholar wrote in (at most four), plus OpenAlex lists, so very
  long careers are partly counted.
- Clause maps link clauses to articles and leading cases, not article-to-case citations (that would load many decade files).

## Noticed, not changed

- The "Related articles" box on article pages (`app-research.js`, `loadXL`) loads all 490 `docs/data/xl/art/` files at once.
  In jsdom that flood made other scripts time out; real browsers cope, but it is a lot of requests for one page.

## Steps for integration (Claude Code)

- Take main's `docs/index.html` if it conflicts (only the stamp differs), then `sh scripts/stamp.sh` and
  `python scripts/fix_text.py` last.
- Re-run `python scripts/build_scholar_graph.py` and `node tests/scholar-graph.cjs` whenever `docs/data/ft/` or
  `docs/data/oa-refs.js` is rebuilt (for example after journal wave 2).
- If the repo needs room under the 1 GB limit, `docs/data/snb/` (3 MB) can move to R2 with the other data files.
