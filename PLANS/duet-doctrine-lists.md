# Full doctrine lists, article doctrines and new-decision doctrines (Duet stream, branch duet/doctrine-lists)

Ideas 2, 3 and 4 of "Making existing features work better: ranked ideas" (Dec 21 2026), one PR, as the DUET STREAMS
section of ops/Storyboard.txt describes.

## What changed

- **Full lists (idea 3).** `scripts/build_doctrines.py` still writes `doctrines.js` with each doctrine's first view (400
  cases, 300 articles, the same order as before), and now also every doctrine's full membership, no caps, to
  `docs/data/doctrine-lists/<id>.js` (125 small files, 860 KB together; the largest, Free speech, 89 KB). Each file
  has the case rows `[id, source bits]` in page order, compact records for the cases not already in `doctrines.js`, and the
  article rows `[id, bits]` (1 reading list, 2 title match, 4 abstract match). Files are written only when they change.
  `doctrines.js` gains `nSrc`, the count of full-list cases per source bit, for the filter chips.
- **Doctrine page.** The Material tab gets an Order control (Most cited, Newest) and "All N cases" / "All N articles" links
  where a list is capped. Newest, a source filter or All loads the doctrine's full-list file once and draws from it; the
  first view is unchanged and loads nothing extra. Newest sorts cases by year (then PageRank) and articles by year and
  online date, both across the full lists. Source filters now count the whole list, not only the first 400.
- **Case pages.** `build_case_doctrines.py` reads the full lists, so a case past a doctrine's first 400 still names it.
- **Article pages (idea 2).** New `scripts/build_article_doctrines.py` turns the full article lists around into
  `docs/data/art-doctrines/<x>.js` (16 files, 939 KB; the article page loads one, about 60 KB). The article page shows a
  Doctrines section on every listed article, one row per kind of match: Reading list, Title names it, Abstract names it.
  It falls back to the article's own `dj` list if the file can't load.
- **New decisions (idea 4).** A decided case keeps the doctrines matched to it at grant: `data/pending_doctrines.json`
  "cases" by docket number (Claude's assignment from the question presented; source bit 32, "Question presented (AI)",
  with a minor doctrine's parent added as `build_pending.py` does). A case of the 2025 Term on that the file doesn't list
  gets the same strict phrase rules `build_pending.py` uses for granted cases (bit 64, "Question presented names it"). An
  entry of `[]` stops the rules, as it does for pending cases.
- **Daily refresh.** `scotus_daily.py` runs `build_doctrines.py`, `build_case_doctrines.py` and `build_article_doctrines.py`
  after `build_votes.py` whenever scotus.js changes, and commits their outputs, so new decisions reach the doctrine pages
  and panels the same day.
- **Follow alerts and doctrine feeds.** `build_follow.py` takes each doctrine's newest case and article from the full lists.
  Before, it read the capped lists, so the "newest" Free speech case was Moody v. NetChoice (2024) and the newest article
  was from 2021; now they are NRSC v. FEC (2026) and a 2026 article. The feeds and follow files themselves are not rebuilt
  in this PR (that would touch 180 unrelated feed files); the next daily run after a decision rebuilds them. Followers of a
  doctrine may get one "new" alert when that happens.

## Before and after (data on main, Dec 21)

| | Before | After |
|---|---|---|
| Case rows hidden by the caps | 2,457 (in 8 doctrines) | 0 |
| Cases with a Doctrines panel on the case page | 6,047 (8,595 rows) | 7,553 (11,058 rows) |
| Articles with a Doctrines section on the article page | 6 (the `dj` field) | 20,584 (30,056 rows) |
| Free speech: articles from 2020 on reachable on the page | 3 in the first view | 514 in the full list, Newest first |
| Decisions with year 2025 (the brainstorm's count) on any doctrine page | 12 of 65 | 19 of 65 |
| Decisions with year 2026 on any doctrine page | 21 of 58 | 29 of 58 |

The 12,444 articles of the brainstorm were on the capped lists; the uncapped lists hold 20,584 (articles.js has also grown
since doctrines.js was last built on Dec 15: rebuilding alone adds the newer articles, and the case lists come out
identical to main).

The rebuilt `doctrines.js` differs from main only in its article lists (newer articles), `nSrc`, the generated date, and
the 15 question-presented rows below. Size: about 1.9 MB of new files in docs/ (docs/ is 946 MB on this branch).

### The question-presented rows

15 rows, all from the phrase rules (no decided case is in pending_doctrines.json yet; the 38 there are still pending, so
bit 32 starts working as they are decided). Nine mark cases the page already listed by another source (Hemani, B.P.J.,
Chiles v. Salazar, Chatrie, Callais, Montgomery v. Caribe Transport, Landor twice, Pung on Excessive fines). Six put a case
on a page it was missing from: Wolford v. Lopez (Second Amendment), Little v. Hecox (Equal protection), Watson v. RNC,
Monsanto v. Durnell and Hencely v. Fluor (Preemption), Pung v. Isabella County (Cruel and unusual punishment, as the
parent of Excessive fines). I read each question presented: all fit. Landor (RLUIPA damages) reaches Free exercise as the
parent of RFRA, as it would on the pending list.

## For the owner to decide

- **Phrase rules for older decisions.** `QP_RULES_FROM = '2025'` in build_doctrines.py limits the phrase rules to recent
  Terms, because applying them to older decisions is new matching rather than carrying over a grant-stage assignment.
  Setting it lower would add about 196 case rows, many plainly right and missing today (Plyler v. Doe on Equal protection,
  Graham v. Connor and County of Sacramento v. Lewis on the Fourth Amendment, Osborn v. Bank of the United States on State
  sovereign immunity, McConnell v. FEC on Free speech). It overlaps Codex's idea 5, so it is left off.
- **Recent decisions with no doctrine.** Most of the remaining 2025 and 2026 decisions are statutory and belong on no
  doctrine page. The constitutional ones the rules miss would need a Claude assignment from the question presented (the
  method of pending_doctrines.json) or idea 5's citation method; not done here.

## Notes for Codex (idea 5 changes build_doctrines.py after this merges)

- Add a new case source by OR-ing its bit into `src` before `ranked` in both the major and minor loops; the full lists,
  `nSrc`, the case panel and the filters follow. Bit 16 is taken by build_case_doctrines.py, so the next free bit is 128.
  A new bit also needs a label in `SRC` (docs/app-doctrines.js), `DOC_WHY` (docs/app.js), the `src_counts` bit tuple in
  build_doctrines.py, and the sort in build_case_doctrines.py.
- Ranking puts curated cases first and then PageRank, so new sources' cases usually fall past the first 400 on big
  doctrines: they show under Newest, the filters and All, and on case pages, not in the first view.
- Still reading the capped lists in doctrines.js: the Timeline, Doctrine camps, Interpretive method and Justices tabs,
  build_justice_profiles.py, build_doctrine_statutes.py and build_doctrine_learn.py. They want "most important" cases,
  so the caps suit them.
- `question_doctrines()` is a plain function so tests can call it; keep it free of module state.

## Checks

- `python3 -m unittest tests.test_doctrine_lists`: the question-presented carry-over on made-up cases (grant assignment
  with parent, `[]` stops the rules, Term cut-off, reused docket numbers), the article turn-around, and on the committed
  data that each first view is the start of its full list, the counts and `nSrc` agree, and the case and article panel
  files hold exactly the full lists' rows.
- `node tests/doctrine-lists.cjs`: draws the Material tab with stand-ins for Free speech in the first view, Newest, All and
  a source filter (order, counts, links, the spinner while the list loads), a doctrine under its caps, and the article
  page section (an article past the cap, the reading-list group, the `dj` fallback, hash agreement with the build script).
- Existing tests still pass: case-doctrines, doctrine-learn, doctrine-timelines, split-links, clause-xwalk,
  argument-maps, analogue-links.
- Not checked in a real browser: no browser could run in the cloud session (the Chromium download was blocked). Worth a
  look at desktop and phone width: the Order control above the two columns, the "All N" links, and the Doctrines rows on
  an article page.

## Rebuild

`python scripts/build_doctrines.py && python scripts/build_case_doctrines.py && python scripts/build_article_doctrines.py`
(about 40 seconds; runs in the cloud, no PC step, no R2 upload), then `sh scripts/stamp.sh` and `python scripts/fix_text.py`.
