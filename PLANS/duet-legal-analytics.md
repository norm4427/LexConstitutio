# Legal analytics: opinion length and citation patterns (Duet, storyboard stream 9)

Branch `duet/legal-analytics`, PR against main. Written by Claude in Duet on 18 Dec 2026 for review; not merged.

## What it adds

A new page at `#/analytics`, reached from the Supreme Court Statistics tab ("Length and citations" next to its other views).

- **By Term**: four line charts, 1791 to 2025, with a range switch (all Terms, since 1900, since 1946):
  1. median U.S. Reports pages per decision, with the middle half shaded and a dashed line for decisions with no separate opinion;
  2. dissents and concurrences per decision;
  3. median Supreme Court precedents cited per decision;
  4. median later Supreme Court decisions citing each decision (with a note that recent Terms have had less time to be cited).
  A "Numbers by Term" table sits under the charts.
- **By justice**: a bar list of every justice with at least N opinions of the Court (10, 25, 50 or 100), on one of seven measures (median pages, median pages with no separate opinion, median precedents cited, median later citations, opinions of the Court, dissents, concurrences), sorted by time or by value. Each bar links to the justice page. A "Numbers by justice" table and a methods note follow.
- Three headline figures compare the latest Term with complete data (2015) against 1965.

## Files

- `scripts/build_analytics.py` (new, stdlib only, about 2 s) writes `docs/data/analytics.js` (new, 24 KB, one line).
- `docs/app-analytics.js` and `docs/styles-analytics.css` (new) draw the page; charts are plain SVG drawn at the real width.
- `docs/app.js`: one `case 'analytics'` added to the route switch, before `case 'stats'`.
- `docs/app-stats.js`: one link added to the view switch in the Statistics and Trends headers.
- `README.md`: one line for the new script.
- `docs/index.html`, `docs/data/asof.js`: restamped by `scripts/stamp.sh` (integrator re-stamps).

## Data and measures

All from files already in the repo (the cloud could not reach the opinion text on R2):

- Decisions: `docs/data/stcases-*.js` (SCDB full-opinion cases), 27,706 decisions.
- Length: pages from a decision's first U.S. Reports page to the next decision's first page in the same volume. The last decision in a volume, and any gap over 250 pages before something that is not a full-opinion decision (the orders section), get no length. 26,643 decisions have a length. Checked against the 763 opinion files in `docs/data/op/` that carry star pages: 705 of 744 within one page.
- Citations: `docs/data/precedents/<year>.js` (`cn` precedents cited, `bn` later decisions citing; one-line orders excluded). 21,772 decisions have citation data.
- Opinions of the Court, concurrences, dissents and per curiam counts: `docs/data/stats.js`, so this page's numbers match the Statistics tab exactly. Per-decision writer and "no separate opinion" come from `docs/data/votes.js`; it names a different writer from stats.js for 86 of 26,881 opinions (0.3%), almost all before 1900, and the page says so.
- A Term's median is shown only when at least half its decisions have the measure.

The build stops if a consistency check fails: Term counts sum to the total; justice counts of opinions, concurrences and dissents sum to the Term totals; page counts reconcile; writer difference at most 2%; page check at least 90%.

## Checked

- `node --check` on the three JS files.
- Functional run in jsdom (not a real browser): every view and option draws 4 charts with the expected series, the justice list (95 bars at the default, 73 to 107 on other measures), keyboard tooltips, headline figures and axis labels at 280 px.

## Not checked

- No real browser: headless Chrome could not be installed in the cloud, so layout at 1200 px and 360 px and light/dark colours were not looked at. Please open `#/analytics` in both widths and both themes.
- The opinion text on R2 was unreachable, so length is measured in U.S. Reports pages, not words.

## Known gaps in the data

- Most 2016 to 2025 decisions have no U.S. Reports page yet (2018 to 2021 none), so length stops at 2017.
- Citation data is thin from the 2020 Term on.
- Early volumes (1790s to about 1830s) print the lawyers' arguments, which inflates their page counts; the methods note says so.

## Integration notes

- No changes to files touched by PRs #36 to #46 beyond the one-line route hook and the one link in `app-stats.js`.
- Re-run `python scripts/build_analytics.py` after `build_stats.py`, or after `stcases-*.js`, `votes.js` or `precedents/` change.
- Optional: add `#/analytics` to the sitemap and to any home-page nav.
