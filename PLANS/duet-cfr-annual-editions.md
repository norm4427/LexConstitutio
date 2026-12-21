# CFR annual editions before 2017: the text (Duet stream duet/cfr-annual-editions)

Dec 20, 2026. Storyboard: ADMINISTRATIVE LAW EXPANSION, item 4, "Left: annual-edition text before 2017 (PC download of
GovInfo's yearly zips)". GovInfo's bulk data downloads work from the cloud session without a key, so this was done
here. Builds on PLANS/duet-cfr-history-links.md (#62), which added the history page, the eCFR compare from 2017 on and
links to each annual edition's PDF and XML.

## What a reader sees

On a part's history page (`#/code/cfr/<title>/<part>/history`):

- **Compare two versions** now takes a date before 2017 as well. A date before January 3, 2017 means an annual
  edition: the newest edition "as of" that date or earlier. Each date box has an "an edition…" menu listing the part's
  editions with their "as of" dates (a reprint, which repeats an earlier date, isn't listed twice). The page says when
  a date falls between editions ("No text is dated June 1, 2003: the nearest earlier annual edition is the 2003
  edition (as of January 1, 2003). The part may have changed between those dates.").
  - Edition to edition, or edition to an eCFR date (2017 on): sections matched by number as before (changed with
    words marked, added, removed), with links to the editions on GovInfo. Comparisons that involve an edition read
    dashes and quotation marks alike, because the printed edition's XML and the eCFR's differ there.
  - A part whose text is long (26 CFR Part 1, 40 CFR Part 52 and 222 others) is compared whole only between two
    editions, and then as a list of the sections that changed, were added or removed, each linked to its own
    comparison; one section at a time otherwise, as with the eCFR.
  - Every comparison with an edition says: "An annual edition shows the part on one date a year, so a change made and
    undone between two editions doesn't appear." Edition against eCFR adds that the edition is the official text and
    the eCFR an editorial compilation, so a punctuation or table-layout difference may not be a change in the rule.
- **Annual editions**: a line saying how many editions' text is on the site and how many different versions of the
  part they hold. Each edition from 1996 to 2016 gets one more line: "earliest text on this site", "same text as the
  2009 edition", or "Compare with the 2009 edition (3 changed, 1 added)"; the 2016 (last) edition also links "Compare
  with the eCFR on January 3, 2017", which bridges the two sources.
- Nothing claims point-in-time coverage before 2017: the page's closing note says the annual editions are the only
  text before 2017, "each as of its one date". The staggered "as of" dates are shown everywhere a date is named
  (January 1 for titles 1-16, April 1 for 17-27, July 1 for 28-41, October 1 for 42-50).

## Coverage

All 49 titles (title 35 is reserved), every edition GovInfo has from 1996 to 2016: 9,666 parts, 155,594 part-editions,
48,740 distinct versions of a part. 1996 covers titles 21, 40 and 42-50 only; title 2 starts in 2005, title 3 in 2001,
title 6 in 2004; everything else from 1997. A part is listed for a year when that year's XML has it. GovInfo's own XML
lacks a few volumes (29 CFR, 2002: volumes 2 and 5; 28 CFR, 2002 and 2009 are about half size), so those parts skip
that year, as they do in the editions list. Checked against today's outlines: no part that GovInfo's 2016 XML prints
(titles 5, 26 and 45 checked part by part) is missing.

Size: 12,797 script files, 2.4 GB as text, 501 MB gzipped (what R2 stores and serves). 224 parts are long (chunked).

## How it works

- `scripts/build_cfr_annual.py --download`: one zip per title and year from `www.govinfo.gov/bulkdata/CFR/<y>/title-<t>/`
  (about 2.8 GB for 1996-2016, cached in `data/raw/cfr_annual/zip/`; a year with no edition gets a `.none` marker).
- Reading a volume (the CFRMergedXML schema): every `PART` (part number from `EAR` "Pt. 50" or the heading "PART
  50—"), its first Authority and Source notes (a Source note may sit under the first subpart, as the eCFR reader takes
  it), and each `SECTION` and `APPENDIX` as [id, heading, paragraphs] in the shape `sectionsOf()` gives for the eCFR:
  id "50.1" from `SECTNO`, heading "§ 50.1 Definitions.", the appendix id "Appendix A to Part 50" from its heading.
  Tables row by row (title, then cells joined with " | ", header rows and empty cells left out, the same on the eCFR
  side now). Left out: the table of contents, figures, formulas and anything under an "Effective Date Note" (the
  reprinted future or superseded text); "Link to an amendment published at ..." notes are kept as pending notes.
- Two quirks of the older XML:
  - Years before about 2003 are pretty-printed: line breaks inside paragraphs. A whitespace run with a line break
    becomes a space, except before a footnote mark or a sub- or superscript ("SO2"), before closing punctuation and
    after opening punctuation.
  - Title 8, 1999 to 2002: an effective date note's superseded-text block is never closed, so the rest of the volume
    (42 parts) sits inside it. The note's own reprint (same section number, or "* * *") is left out; the sections and
    parts after it are read as the part's own (`unclosed()`).
- Same text: two editions' sections count as the same when their words and punctuation match, ignoring spacing,
  paragraph breaks, the kind of dash and curly or straight quotes (`same()`). Without this, about 45% of the sections
  that "changed" between consecutive editions in titles 8, 28 and 29 differed only in typesetting. The first printing
  of such a text is kept.
- Output per part: `data/raw/cfr_annual/out/cfr/annual/<title>/<part>.js`, `CFR_A["t/p"] = {ed: [[year, as of,
  [volumes], version]], v: [[[section indexes], [pending notes]]], s: [[id, heading, [paragraphs]]]}`. Each distinct
  section text is stored once per part. A part with more than 1.5 million characters of distinct text keeps only
  `sh` (ids and headings) in that file and its texts in `<part>.<i>.js` chunks of about 400 KB (`CFR_AS`), loaded one
  section at a time. Plus `docs/data/cfr/annual/<title>.json` (small, committed: per part first and last year,
  editions, distinct texts, long) and `index.json`.
- Served from R2 as script files, like the CFR reader's text: `https://statutes.lexconstitutio.com/cfr/annual/`
  (`window.CFR_ANNUAL_BASE` overrides it for testing). `docs/app-cfr-history.js` loads the part file when the history
  page opens (only when the title's index lists the part) and chunks on demand.

## Files

- New: `scripts/build_cfr_annual.py`, `tests/test_cfr_annual.py`, `docs/data/cfr/annual/` (index per title),
  this file.
- Changed: `docs/app-cfr-history.js` (compare with annual editions, the edition menus, edition rows, `sectionsOf`
  reads the eCFR's DIV-wrapped tables row by row and drops header rows and empty cells), `docs/styles-code.css`
  (`.cfrh-ed`, `.cfrh-ann`, `.cfrh-secs`), `tests/cfr-history.cjs`, `README.md`, `docs/index.html` (stamp).
- Data branch `duet/cfr-annual-editions-data`: `cfr/annual/<title>/<part>.js.gz` (and chunks), gzipped, for the R2
  upload.

## Checked

- `python -m unittest discover -s tests -p "test_cfr_annual.py"`: pretty-printed and compact text, notes (Authority
  with a pending amendment link, Source under a subpart), tables, effective date notes left out, a section printed
  twice, the title 8 unclosed-note case, part numbers (60-1, 274a), the same-text rule.
- `node tests/cfr-history.cjs` (with jsdom): the edition for a date (a reprint gives way to the first printing),
  sections changed between two editions, typography, a long part needing a section, the eCFR's wrapped tables.
- Against the eCFR on January 3, 2017 (its first date), the 2016 edition matched closely after the typography rule:
  8 CFR Part 1 identical (6 sections); 8 CFR Part 1003, 58 of 64 sections the same and the rest a spacing or
  dash-and-heading style (e.g. "(e) Temporary immigration judges. (1)" printed, "- (1)" in the eCFR); 29 CFR Part 541,
  12 sections changed, all from the 2016 overtime rule (81 FR 32549, May 23, 2016, effective December 1, 2016), which
  the July 1, 2016 edition carries only as a pending note; 28 CFR Part 541, the same except the tables' layout.
- A jsdom run of the history page with the built data and the live eCFR: 40 CFR Part 52 (long; 2000 to 2016 lists 154
  changed, 753 added, 24 removed sections), 26 CFR Part 1 § 1.162-1 (2005 to 2016, one section from its chunk),
  29 CFR Part 541 (5 versions in 20 editions; the 2016 edition already prints § 541.607 of the 2016 overtime rule,
  with its pending-amendment notes), 8 CFR Part 1 (9 versions in 20 editions;
  June 1, 2003 to the 2016 edition shows the June date's nearest edition note, Authority changed, Source and § 1.2-1.4
  added, § 1.1 renamed "Applicability"), 8 CFR Part 214 (long: 1998 to 2016 lists 6 changed and 7 added sections;
  § 214.2 alone shows its words), 8 CFR Part 1003 (2016 edition to January 3, 2017: 4 changed, 60 unchanged, five
  pending amendments of December 19, 2016 noted).

## Not checked

- Headless Chrome at 1200 and 360 px, light and dark: there is no Chrome in the cloud session. Look at the history
  page's compare form (the edition menus next to the date boxes wrap on phones), an edition-to-edition comparison and
  the long-part section list.
- Loading from R2 itself: the files aren't uploaded yet (the cloud session can't write to R2), so the page was checked
  with the files read from disk.
- `tests/cfr.cjs` fails with a missing module before and after this change (not touched here).

## To run on the PC (Claude Code)

1. Fetch the data branch and unpack it into `data/raw/cfr_annual/out`:
   `git fetch origin duet/cfr-annual-editions-data` then
   `git worktree add ../cfr-annual-data origin/duet/cfr-annual-editions-data` and
   `python scripts/build_cfr_annual.py --unpack ../cfr-annual-data`.
   (Or rebuild from GovInfo: `python scripts/build_cfr_annual.py --download`, about 2.8 GB and 30 minutes.)
2. Upload: `python scripts/build_cfr_annual.py --upload` (gzips into `data/raw/cfr_annual/stage` and copies to
   `r2:statutes/cfr/annual/` with `Content-Encoding: gzip`, like `publish_cfr_r2.py`).
3. Check a few: `https://statutes.lexconstitutio.com/cfr/annual/8/1.js`, `.../40/52.js` and a chunk
   `.../40/52.0.js`; open `#/code/cfr/29/541/history` and pick "2003" and "2016" in the edition menus.
4. Merge, `sh scripts/stamp.sh`, `python scripts/fix_text.py`, and the browser checks under "Not checked".
5. The data branch can be deleted once R2 has the files.

## Left

- Editions 2017 on: the eCFR's dated text covers them; their annual text isn't added.
- Figures, formulas and the text under effective date notes.
- Parts renumbered between editions (8 CFR Part 3 became Part 1003 in 2003) are separate parts; the page doesn't
  link the old number to the new.
