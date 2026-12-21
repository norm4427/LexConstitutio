# Review of Antigravity's Dec 21 work (Claude Duet, Dec 21 2026)

## What arrived

Only one Antigravity branch was not yet on main: `antigravity/timelines` (storyboard item 30, one commit, 92df8e6).
Every other `antigravity/*` branch (items 11, 15, 20, 23, 25, 26, 27, 28, the free copies and the UI branch) was
already merged into main earlier on Dec 21. Items 29 and 31-33 have no branch on GitHub, so they are either not started
or still only on the Antigravity machine.

## Item 30: clause and doctrine timelines

What it does: `scripts/build_timelines.py` merges, by year, the site's drafting history, proposed amendments and
ratification, early laws, statutes, Supreme Court decisions, confirmed overrulings, doctrine test changes, circuit
splits and article counts into 274 small files (`docs/data/timelines/c/<clause>.js`, `d/<doctrine>.js`, 0.91 MB in
all, largest 15 KB). The clause panel gets a Timeline section (with an articles-by-year chart, kind filters and
"Show all"); the doctrine page's Timeline tab merges the extra kinds into its existing list and overview.

Checked: matches the storyboard item (read only, sharded, both pages, each entry links to its record); every link
target exists; dates sort; offline fallback kept; tests pass.

Fixed in this PR:
1. Merge conflicts with main (only the version stamps in `docs/index.html` and `docs/data/asof.js`); restamped.
2. Rebuilt the shards on today's main data: article counts changed by up to 9 on 64 doctrines after today's article additions.
3. Broken link: Obergefell's overruling of Baker v. Nelson pointed to `#/case/None` on three doctrine timelines
   (Baker has no case page). The build now leaves the link off when the overruled case has no page.
4. Duplicate entries: the doctrine Timeline already shows a confirmed overruling under the deciding case (for example
   "Chevron is overruled" under Loper Bright), and the merged data listed it again as its own Overruled entry. The
   doctrine page now skips an overruling it already shows.
5. AI label: circuit split questions are written by the local model (see `splits.js` src) but showed unlabelled. Split
   entries now carry the AI mark on both pages.
6. The AI mark on clause panels had no style there (`.dc-ai` lives in the doctrine stylesheet); styled it in
   `styles-constitution.css`.
7. Tests: `tests/timelines.cjs` now fails on a `None` link or an unlabelled split; new
   `tests/doctrine-timeline-shards.cjs` loads the shards the way the page does and checks order, links and the
   duplicate fix (the old doctrine test never loaded them). README lists both.

Left (not fixed here):
- Not checked in a browser: the cloud has no browser. Please look at a clause panel (for example
  `#/corner/constitution?c=second-amendment`) and a doctrine Timeline tab (`#/doctrines/chevron?by=timeline`) at
  desktop and phone width, light and dark, before merging.
- The build reads `docs/data/articles.js` for article years. When Claude Code moves articles.js to R2, point
  `build_timelines.py` at the new article list, or the rebuild stops.
- Every rebuild rewrites all 274 files because each stores the build date; harmless but noisy in diffs.
- Pre-existing test failures on main, not from Antigravity: `tests/oa-refs.cjs` and `tests/state-laws.cjs`.

Merge order: this PR replaces `antigravity/timelines` (it contains that commit plus main and the fixes). Merge this
PR, then delete `antigravity/timelines`. No PC run or R2 upload is needed; after later data changes, rerun
`python scripts/build_timelines.py` and the two tests.
