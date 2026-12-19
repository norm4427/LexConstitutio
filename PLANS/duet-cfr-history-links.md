# CFR history, versions and links (Duet stream duet/cfr-history-links)

Dec 19, 2026. Storyboard: ADMINISTRATIVE LAW EXPANSION, "lower effort / higher value" items 2 (historical annual CFR
editions), 3 (two-way statute/regulation and case/regulation links, Federal Register amendment citations) and 4
(version comparison, effective-date filtering, change history and alerts through the follow system). Builds on
PLANS/duet-admin-law.md (#44) and PLANS/duet-follow-alerts.md (#37). The harder admin items (state codes and registers,
agency adjudications, dockets, guidance) are out of scope.

## What a reader sees

- **Part pages** (`#/code/cfr/<title>/<part>`):
  - a link "History, earlier versions and annual editions of this part →" and a **Follow this regulation** box under
    the eCFR link;
  - **Statutes it is issued under**: the U.S. Code sections whose Parallel Table of Authorities entry names the part
    (the U.S. Code pages already listed the other direction, "Regulations issued under it");
  - **Decisions citing it**: Supreme Court decisions on the site that cite the part, with the sections cited (only
    sections today's part still has), mentions, whether the cite is in a dissent or concurrence, and the citing sentence;
  - Federal Register citations in the text ("36 FR 22384", the amendment notes after each section) now link to that
    page of the Federal Register on GovInfo (`https://www.govinfo.gov/link/fr/<volume>/<page>`, every volume since 1936).
- **History page** (`#/code/cfr/<title>/<part>/history`):
  1. *Changes since January 2017*: the eCFR's version history for the part, grouped by the date each change took
     effect, newest first, with the sections changed, editorial-only changes hidden unless asked, removed sections
     counted, and changes published but not yet in effect called out ("Takes effect ..."). Filters: effective from / to
     and "include editorial changes" (kept in the address: `?from=&to=&all=1`). Each row has "Compare with the day
     before" and "This version on ecfr.gov".
  2. *Compare two versions*: any two dates from January 3, 2017 (the eCFR's first point-in-time date) to the eCFR's
     current date, the whole part or one section (`?a=&b=&s=`). Sections are matched by number: changed (paragraphs
     folded when unchanged, words marked when a paragraph was edited, whole paragraphs shown when it was rewritten),
     added, removed. Before an amendment takes effect the eCFR shows a placeholder for a section it will add ("§ 50.20
     xxx") and a note "Link to an amendment published at 89 FR 16380"; the compare leaves the placeholder out and shows
     the note, linked to the Federal Register page. Parts with more than 600 sections (26 CFR Part 1, 40 CFR Part 52)
     ask for a section; a text over 9 MB is refused the same way.
  3. *Annual editions, 1996 on*: every GovInfo annual edition holding the part, newest first, with its "revised as
     of" date, "reprint of the YYYY text" when the volume wasn't revised that year (GovInfo reissues it with the old
     date), and the part's PDF, XML and GovInfo page for that year (several volumes when a part spans them, e.g. 40 CFR
     Part 52).
  - A "Which date is which" note: effective (the eCFR's amendment date), published (the Federal Register's date; shown
    for significant rules on the part page, and "posted to the eCFR" when the eCFR's own date differs), compliance
    (in each rule's preamble, not recorded here) and "revised as of" (the staggered annual dates). The page says the
    annual editions are one date a year and that nothing shows text before 2017 except them.
- **Following a regulation**: `#/following` gets a "Regulations" group. A followed part's signature is
  `[latest effective date, latest eCFR posting date, number of change dates]` from the eCFR's version history, asked
  by the browser at most every six hours per part (localStorage `cl-follow-cfr`). New changes show as "2 new changes in
  the eCFR; latest effective ..." or "the latest takes effect ..." and link to the history page; the visit notice and
  the dot on My list work as for doctrines. If the eCFR can't be reached, nothing is reported (no false "changed").
- **Case pages**: "Federal regulations cited" chips under the statutes, from `bycase.json`.

## How it works

- `scripts/build_cfr_editions.py`: GovInfo bulk data listings (`/bulkdata/json/CFR/<year>/title-<n>`), then an HTTP
  range request for the first 4 KB of each volume's XML (24 KB if the title page isn't in it). From the title page:
  `<PARTS>` ("Parts 50 to 51", "Part 52 (§§ 52.01 to 52.1018)", "§§ 1.0-1 to 1.60" for title 26, "Chapters 3 to 6" for
  title 48 = parts 300-699, title 41 chapters = the part number's prefix) and `<DATE>` ("As of July 1, 2019").
  A title printed in one volume with no parts line covers every part. 6,610 volumes, 1996 to 2025 (1996 covers 10
  titles; 2026 editions of titles revised after January aren't out yet); 2 volumes from 1997 have no readable title page.
  About 8,000 small requests, cached in `data/raw/cfr_editions/` (heads and listings), so reruns fetch only new years.
- `scripts/build_cfr_links.py --statutes`: reads `usc/data/r<title>.js` from the R2 mirror (or `docs/data/usc/` when
  built locally) and inverts it: 7,980 CFR parts in 49 titles, 848 KB.
- `scripts/build_cfr_links.py --cases`: the 2,972 Supreme Court opinions on the site decided 1936 or later (R2 opinion
  mirror plus `docs/data/op/`, footnotes included), scanned for "40 CFR 50.1", "40 C.F.R. § 52.21(b)", "29 C. F. R.
  pt. 1910", "40 CFR Part 50" and lists/ranges ("§§ 3.21–3.56"). Title and part must exist in today's outline
  (R2 `cfr/data/t<title>.js`); sections are kept only when today's part lists them (R2 `cfr/part/...`). 534 decisions,
  874 decision-part links, 454 parts, 388 KB. Sections like "1.167(a)-3" (title 26) keep only the part. Hand-checked
  sample: Scarborough v. Principi's footnote list of agency EAJA rules (49, 40, 15, 34, 24, 39 CFR), Cleavinger v.
  Saxner (28 CFR 541.20), Perez v. Mortgage Bankers (29 CFR 541.203), SEC v. Cochran (16 CFR 3.21-3.56), all correct.
- `docs/app-cfr-history.js` (new, loaded on demand by `app-cfr.js`): the history page, the part-page blocks and
  `signature()` for the follow box. The eCFR versioner API sends `Access-Control-Allow-Origin: *`, so the browser asks it
  directly (versions, titles, `full/<date>/title-N.xml?part=P[&section=S]`). GovInfo content does not allow browser
  requests, so annual editions are links only.

## Files

- New: `scripts/build_cfr_editions.py`, `scripts/build_cfr_links.py`, `docs/app-cfr-history.js`,
  `docs/data/cfr/editions/` (51 files, 460 KB), `docs/data/cfr/auth/` (49 files, 848 KB), `docs/data/cfr/cites/`
  (titles with cites, `bycase.json`, `index.json`; 388 KB), `tests/cfr-history.cjs`, `tests/test_cfr_links.py`.
  About 1.7 MB of new data under `docs/`; small enough for the repo, but it can move to R2 with the rest (`local()` in
  `app-cfr.js` reads `docs/data/<name>.json`).
- Changed: `docs/app-cfr.js` (loader, two slots on the part page, the history route, FR citation links),
  `docs/app-alerts.js` (kind `r:` in LexFollow: KINDS, digest via the eCFR, changes text, Regulations group),
  `docs/app-code.js` (case pages: `cfrCited()`, called from the first line of `mountCase`), `docs/styles-code.css`
  (`.cfrh-*`), `README.md`, `docs/index.html` (stamp).

## Possible conflicts

- `docs/app-code.js`: this stream adds one line at the top of `mountCase` (`cfrCited(el, id);`) and a new function just
  before the comment "on article pages: the code sections an article cites". The statute-history stream also edits
  this file; keep both.
- `docs/app-alerts.js`: the LexFollow part only (KINDS, digest, changes, withChanges, section).
- `docs/index.html`: version stamps only.

## Checked

- `node tests/cfr-history.cjs` (with jsdom also the XML reading): grouping versions by effective date (baseline,
  editorial, removed, future), LCS and word marks (escaped), paragraph folding, rewritten paragraphs shown whole,
  section matching, placeholder sections and pending-amendment notes, annual edition lookup (split parts, "to End",
  unparsed volumes).
- `python -m unittest discover -s tests -p "test_cfr_links.py"`: part ranges (titles 26, 41, 48, "End", chapters),
  dates, title page tags, citation forms, lists and ranges, reserved title / unknown part / U.S.C. not counted,
  sentence, opinion years. `test_cfr.py`, `test_fedreg.py`, `tests/fedreg.cjs` still pass.
- A jsdom run with the real data and the live eCFR (not committed): 40 CFR Part 50 shows 15 change dates (latest
  effective Jan 27, 2025), the comparison May 5 to May 6, 2024 shows § 50.20 added (the 9.0 µg/m³ PM2.5 standard) and
  Appendices K, L, N changed with the 89 FR 16380 note; January 3, 2017 to December 17, 2026 compares in about 8
  seconds; 30 annual editions with 2020 marked "reprint of the 2019 text"; statutes (42 U.S.C. 7401) and Union
  Electric v. EPA under "Decisions citing it"; 26 CFR Part 1 asks for a section. The follow box: follow, the
  stored baseline, "Changed in the eCFR; latest effective ..." on `#/following`, "Mark these as seen".

## Not checked

- Headless Chrome at 1200 and 360 px, light and dark: Playwright's browser download is blocked in the cloud session
  and no Chrome is installed. The history page, the new part-page blocks, the case-page chips and the follow box need
  a look at both widths and in dark mode (`ins`/`del` colours have dark variants).
- The case-page chips and the part-page FR links were checked as code and patterns, not in a rendered page.
- Courts of appeals decisions: their text is only on the PC (`data/raw/circuits/op`).

## To run on the PC (Claude Code)

1. Merge. Nothing needs R2: the data is in `docs/data/cfr/` and the eCFR is asked by the browser.
2. Optional, adds courts of appeals decisions to "Decisions citing it": `python scripts/build_cfr_links.py --cases
   --circuits` (reads `data/raw/circuits/op/*.jsonl` and the circuit index, about the same scan as
   `build_usc_cites.py`), then check the size of `docs/data/cfr/cites/` (if it grows past a few MB, serve it from R2
   and point `casesBlock()` there), `sh scripts/stamp.sh`, `python scripts/fix_text.py`, commit. Case pages for circuit
   decisions don't show the chips yet (`mountCase` is called for Supreme Court cases only).
3. Optional, yearly: `python scripts/build_cfr_editions.py --years <new year>` after GovInfo posts an edition, and
   `python scripts/build_cfr_links.py --statutes` after `build_usc_regs.py` rebuilds the authorities table.
4. Look at the pages listed under "Not checked" in Chrome at both widths, light and dark.

## Left

- Text of the annual editions in the reader itself (a compare before 2017): GovInfo blocks browser requests, so this
  needs a build that downloads each year's title zip (about 250 MB a year) and keeps per-part text or hashes; a PC job.
- Circuit decisions (above) and a "regulations cited" list on circuit case pages.
- Federal Register significant rules on the history timeline (the part page already lists them with published and
  effective dates); all non-significant rules stay a federalregister.gov link.
- Compliance dates: not in any structured source used here.
