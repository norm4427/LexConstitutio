# Illinois Constitution, linked to the Illinois Supreme Court decisions

> Retired 2026-12-21: the separate `#/state-constitution` page and its menu item are gone; the Illinois Constitution is read in
> the state code reader (`#/code/ilcons`) and the old links redirect there. See `PLANS/duet-il-constitution-dedupe.md`.

Storyboard state-constitutions item, Illinois first. Built in Claude Duet on 2026-12-19; branch `duet/illinois-constitution`,
stacked on `duet/state-cases-pilot` (PR #50), so it merges after #50.

## Source

- Text: the Legislative Reference Bureau's copy of the Constitution of the State of Illinois (1970, as amended) on the
  Illinois General Assembly site: `https://lrb.ilga.gov/Commission/lrb/conmain.htm` (linked from
  `https://www.ilga.gov/legislation/constitution`). One page per article plus the preamble, the transition schedule and
  "Amendments and conventions proposed".
- Reuse: a state constitution is public law and not subject to copyright (government edicts doctrine). ilga.gov's
  robots.txt (checked 2026-12-19) blocks only `/account`, `/admin`, `/search` and `/api` for all bots and asks for a
  10-second crawl delay; lrb.ilga.gov has no robots.txt. The site's "Privacy, Security, and Legal Notices" page
  (`/Disclaimers`) is disclaimers of liability and accuracy only: nothing on reuse or automated access.
- How it was read: ilga.gov's server does not send its intermediate TLS certificate, so scripts in the cloud session
  (curl, Python) could not open it with verification on, and the intermediate's download host is not on the allowed
  list. The pages were read in the cloud browser (which fetches the missing certificate itself) and the text copied into
  `data/state-const/il-1970/*.txt` page by page. `scripts/build_state_constitution.py --check il` fetches the 16 pages
  again (10 s apart) and reports any word that differs; run it on the PC once (PC step 1). On Windows, if Python reports a
  certificate error, `pip install truststore` and run it again: the script then uses the Windows certificate store, which
  fills in the missing certificate.
- Earlier constitutions (1818, 1848, 1870): not on ilga.gov. The 1870 constitution is on Wikisource and in the Illinois
  Blue Books on archive.org; neither was used here. Their pages on this site list the decisions that cite them, without
  the text.

## What the PR holds

- `data/state-const/il-1970/`: `conp.txt`, `con1.txt` … `con14.txt`, `contrans.txt` (each page's text on one line, as
  the bureau prints it, "(Source: …)" notes included) and `conampro.tsv` (26 proposed amendments, 1974–2022, with the
  vote).
- `scripts/build_state_constitution.py`:
  - `--build`: parses the pages into 148 units (preamble, 140 sections in 14 articles, 7 transition schedule units) and
    writes `docs/data/state-const/il-1970.js` (`window.STATE_CONST["il-1970"]`, about 130 KB). A section's title is its
    run of capital words; its text is split into lettered subsections "(a)", "(b)" … in order; the "(Source: …)" note
    says whether it is original 1970 text or as amended (14 sections are amended text).
  - `--cites`: reads `docs/data/state-court-index/il-*.js` (written by `build_state_cases.py --index`, PR #50's PC run)
    and writes `docs/data/state-const/il-cites.js`: for each constitution year and section, the decisions that name it
    (id, date, name, citation), newest first. The case entries' `ik` field gives the provisions ("1970 1.6" = 1970
    constitution, art. I, § 6; "2.2" when the opinion names no year). With no year, the constitution in force on the
    decision date is assumed: 1818 until 1848-04-01, 1848 until 1870-08-08, 1870 until 1971-07-01, then 1970.
  - `--check il` / `--fetch il`: compare with / refresh from the official pages.
- `docs/app-state-const.js` (route in `docs/app.js`, menu item "Illinois Constitution" under Statutes in `docs/index.html`,
  styles at the end of `docs/styles-constitution.css`):
  - `#/state-constitution/il`: the whole constitution, article by article, with a search box, article jump links, a
    count of citing decisions next to each section, an "Amended <year>" mark on amended sections, the table of proposed
    amendments and links to the earlier constitutions.
  - `#/state-constitution/il/1970/1.6`: one section: text, Bluebook citation ("Ill. Const. art. I, § 6") with a copy
    button, amendment note, link to the official copy, previous/next section, and the decisions that cite it (40, then
    "Show all").
  - `#/state-constitution/il/1870` and `#/state-constitution/il/1870/2.2`: an earlier constitution: the sections cited
    and the decisions ("Ill. Const. of 1870, art. II, § 2 (superseded 1970)").
  - Until `il-cites.js` exists the pages say the decisions appear once the state court data is built.
- `docs/app-state-courts.js` (PR #50's file, three small edits): the Illinois Constitution provisions on a case page are
  now links to the section page (same year rule as above), and the court page links to the constitution.
- `tests/test_state_constitution.py`: parsing, subsections, titles, the section count per article, the year rule and
  `--cites` on a sample index.

## Limits

- The word search in `build_state_cases.py` reads "art. I, § 8.1" as § 8, so the § 8 and § 8.1 pages show the same
  decisions (the page says so).
- A decision is listed when the opinion names the section; it may not decide a question under it.
- Numbered items inside a subsection ("(1)", "(2)") stay in one paragraph; only lettered subsections are split.
- The opinion reader does not yet link "Ill. Const., art. I, § 6" inside the opinion text to the section page.

## Checked here (cloud)

- `python -m unittest discover -s tests -p test_state_constitution.py`: 6 tests pass.
- jsdom run of the real `docs/index.html`, with and without a five-decision sample state court index (sample files kept
  outside the repo): the whole text, search ("pension" finds Art. XIII § 5 only), article jumps, a section page with
  its decisions and citation, § 8.1 (subsections, shared-decision note), the 1870 list and a section of it, two case
  pages with linked provisions (1970 and 1870 by date and by stated year), an unknown section (not-found page), and the
  pages before the index exists. No console errors.
- Not checked: a real browser at 1200 and 360 px, light and dark (no browser could be installed in the cloud session);
  the text against a fresh download (PC step 1); real counts (after PR #50's PC run).

## PC steps for Claude Code

1. `python scripts/build_state_constitution.py --check il` (about 3 minutes). Every page should print "same". If a
   page differs, look at the word it prints; if the official text is right, `--fetch il`, then `--build`.
2. After PR #50's PC run has written `docs/data/state-court-index/`: `python scripts/build_state_constitution.py --cites`
   and commit `docs/data/state-const/il-cites.js`.
3. `sh scripts/stamp.sh`, then `python scripts/fix_text.py`.
4. Open `#/state-constitution/il`, a cited section (Art. I, § 6) and a case page's Illinois Constitution tags, at desktop
   and phone width, light and dark.

## Next steps (not started)

- The 1870 constitution's text (most cited before 1971), then 1848 and 1818, from a reusable transcription.
- Link "Ill. Const." citations inside the opinion text (app-opinion.js) to the section pages.
- Other states, as the state courts pilot adds them: a `STATES` entry in the script and the page, and a `CONS` entry in
  `app-state-courts.js`.
