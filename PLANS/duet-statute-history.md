# Statute history and legislative history (Duet stream, Dec 19, 2026)

Storyboard items: features track 7 (statute history: older U.S. Code versions with dates, a compare view, and the version
in force when a case was decided) and content track 2 (bills, public laws, Statutes at Large, committee reports and the
Congressional Record, linked to U.S. Code sections). Both come from GovInfo only; congress.gov is not used. Branch
`duet/statute-history` (code), data on `duet/statute-history-data`.

## What a reader sees

Two new tabs on a U.S. Code section page, shown only for sections in `docs/data/usc/hist-index.js`:

- **Earlier versions** (`#/code/42/1983?tab=versions`, docs/app-usc-history.js). A table of the section's distinct
  versions across every annual edition on GovInfo (1994 edition to 2025), each with the date its editions are current
  through and the law that made the change (the laws a version's source credit adds over the one before). A "Version in
  force on" date field (`&on=1996-10-01`) picks the newest edition current through that date or earlier, and names laws
  approved after that edition and by that date that changed the text next (they may not yet have taken effect). A
  compare view (`&a=0&b=1`) shows a word-by-word diff of any two versions, struck words in red and added words in green,
  with side-by-side text when the versions are too different to diff. Below, the decisions on this site that cite the
  section since the first edition (from the existing `usc/cites` files), Supreme Court first, each with the version in
  force on its decision date and any change approved shortly before.
- **Legislative history** (`?tab=leghist&law=104-317`, docs/app-leghist.js). Every law the section's source credits
  name, newest first: what it changed in this section (the Amendments notes), its title and short title, links to the
  public law text (104th Congress on), the Statutes at Large PDF (every volume on GovInfo) and the bill text (103rd on),
  the bill with sponsor, introduction date, cosponsors and committees (bill status, 108th Congress on), committee reports
  (104th on, linked), Congressional Record dates (linked to the daily Record from 1994), major actions, the CRS summary,
  and the other sections the same law changed.
- The History & notes tab links to both tabs when a section has them.

## How it works

1. `scripts/build_usc_history.py --download` saves GovInfo's HTML for each annual edition: whole titles
   (`content/pkg/USCODE-<year>-title<t>/html/...`) or single sections through the link service
   (`link/uscode/<t>/<section>?year=<year>&link-type=html`). The HTML marks every section (`documentid`,
   `currentthrough`) and field (head, statute, sourcecredit, notes) with comments, which the parser reads.
2. `--build` keeps each section's heading, statute paragraphs (with indent levels), source credit, status (repealed,
   omitted, transferred) and Amendments notes per edition; folds editions whose text is the same after normalizing
   quotes, dashes and spacing; follows a renumbering when the Codification note says "formerly classified to section X of
   Title Y" and the old number's editions are on file (the Voting Rights Act, 42 U.S.C. 1973 to 52 U.S.C. 10301 in 2014);
   and writes one file per section plus `pl-map.json`, the public-law-to-section map: every law each section's credits
   name across all editions (including laws named in a repeal heading), keyed `104-186` for public laws and
   `1929-06-18 ch. 28` for older chapter laws, with the Statutes at Large pages.
3. `scripts/build_leg_history.py --fetch` reads the map and saves, for each law: the PLAW package MODS (104th Congress
   on: bill, committees, reports, the printed legislative history with Record dates), the Statutes at Large volume MODS
   (one file per volume: the law's own entry with title, short title, bill, committees, first page and PDF), and for bills
   of the 108th Congress on, the BILLSTATUS bulk XML. All without an API key (the demo key is rate limited; the bulk and
   metadata paths are not). `--build` writes one file per law.
4. The pages load `usc/hist/<t>/<section>.js` and `usc/leg/<law>.js` from the R2 mirror (gzip-encoded, like the other
   statutes files); `window.USC_HIST_BASE` overrides the base for local testing.

## Pilot run in the cloud (data branch `duet/statute-history-data`)

Titles 2 and 3 whole, plus 47 single sections: 42 U.S.C. 1971, 1973, 1973c, 1981, 1982, 1983, 1985, 1986, 1988, 1997e,
2000a, 2000bb, 2000bb-1, 2000cc, 2000d, 2000e-2; 52 U.S.C. 10101, 10301, 10304; 18 U.S.C. 241, 242, 922, 924, 1001,
2383, 2385; 28 U.S.C. 1254, 1257, 1291, 1331, 1343, 1346, 1361, 2201, 2241, 2244, 2254, 2255, 2283; 5 U.S.C. 552, 553,
702, 706; 47 U.S.C. 230; 8 U.S.C. 1182, 1252; 50 U.S.C. 1541 (`PILOT_SECTIONS` in the script). Editions 1994 to 2025.
Results are under "Pilot results" below.

## Pilot results (Dec 19)

- About 2,100 requests to GovInfo (1,568 for the editions), none refused. 1,880 section files (titles 2 and 3 whole and 47 single sections), 792 laws in
  the map, 229 public law records, 121 Statutes at Large volumes, 149 bill status files; 730 laws have a GovInfo title
  (the other 62 are 61 Revised Statutes sections and Pub. L. 93–346, which the Statutes at Large records could not match). Output is 19 MB of section files and 4.2 MB of law files before gzip;
  the cached GovInfo metadata (604 MB, mostly Statutes at Large volume records) and HTML (about 250 MB) stay out of git.
- Editions: 1994 to 2025. The 2025 edition is on GovInfo only for titles 2, 3, 5 and 8 so far, and the 1995 edition
  lacks some titles (title 2 among them); the 1994 edition has no title 28 sections through the link service. A rerun
  asks again for the two newest editions.
- Versions per section: 870 sections have one version, 586 two, 279 three, the rest four to more than ten (18 U.S.C.
  922 has ten). Of 1,649 changes between versions, 353 have no new law in the source credit: editorial changes such as
  agency renamings and cross-reference updates; the table says so. Normalizing quotes, dashes, spacing and the "of this
  section" phrase the Law Revision Counsel stopped printing in 2013 removed the rest of the editorial noise.
- Spot checks against GovInfo and the laws themselves: 42 U.S.C. 1983 changes once, in the 1996 edition, by Pub. L.
  104–317 (the judicial-officer injunction clause), and the compare view shows exactly that clause; 47 U.S.C. 230 starts
  in the 1996 edition, changes in 1998 (Pub. L. 105–277) and 2018 (FOSTA, Pub. L. 115–164, with H.R. 1865, its sponsor,
  H. Rept. 115-572 and the House and Senate passage dates); 52 U.S.C. 10301 carries the 1994–2013 text of 42 U.S.C. 1973
  through the Codification note; 2 U.S.C. 2a's 1929 law links to 46 Stat. 21, where the act begins.

## Checks

- `python3 -m unittest tests.test_usc_history` (parser, folding, source credits, repeal headings, the map, Record dates,
  law file names) and `node tests/usc-history.cjs` (version in force on a date, the laws between versions, the diff, and
  both tabs rendered into a stand-in pane).
- Not checked: the pages in a real browser. This workspace cannot install Chrome (browser downloads are switched off),
  so the tabs were rendered with Node only. Check at 1200 and 360 px, light and dark, on `#/code/42/1983?tab=versions`,
  `?tab=versions&on=1996-10-01`, `?tab=versions&a=0&b=1`, `#/code/2/2a?tab=leghist` and `#/code/42/1983?tab=leghist`.

## Full Code (Dec 22, 2026)

The "Statute history" workflow (`.github/workflows/statute-history.yml`) builds everything on GitHub Actions; no PC step is
left. It runs on the 5th of January, April, July and October, or by hand (`upload: false` only counts what would change).
A first run takes about 75 minutes (1,700 title files, 2,800 law records, 1,900 bills, one request at a time); later runs
start from the Actions cache if it is still there. Upload: `scripts/r2_statute_history.py`, index files last.

- Result: 69,528 sections, 127,386 versions, 11,953 laws (11,459 with a GovInfo title). 1,697 sections continue under an
  earlier number (Title 34 from 42, Title 52 from 42, Title 25, Title 2). About 128 MB on R2.
- Not on GovInfo as HTML: 1994 titles 7, 28, 39; 1995 title 18; 1996 title 28; 1998 title 11; 2001 title 5; 2002 title 10;
  2003 title 50; 2004 titles 10, 26, 46; 2005 title 46; 2010 titles 12, 13, 14, 51 (PDF only). The neighbouring editions
  cover them. The 2025 edition has titles 1 to 9 so far. The title appendices (5a, 11a, 18a, 28a, 50a) are not there at
  all, so former Title 50 Appendix sections start with the 2015 edition or so.
- Parser traps: a repealed section's id has a bracket (`28_[1392`); a combined entry ("§§ 5010 to 5026. Repealed") counts
  for the sections inside the run; tables are `<div>` cells before 2016 or so and `<table>` after; footnote numbers are
  not text; old editions carry printer's codes for accents (`untypeset`).
- Versions: "of this chapter" and table layout differences are folded only when the source credit names no new law. About
  one change in ten still has no new law: corrections, renumbered cross-references, or an earlier law taking effect.
- Checked: the newest version of over 400 sampled sections, eight per title, against the current text built from
  uscode.house.gov. They match apart from footnotes and sections a newer law changed.
- Each different paragraph is stored once per section (`pool`), and section pages load the index of their own title
  (`h<t>.js`). The compare view compares paragraphs, then words, so 42 U.S.C. 1395ww opens in about 30 ms.

## Left to do

- Revised Statutes sections (`R.S. §1979`, 61 in the pilot) have no GovInfo record of their own; the tab lists them
  without links. Volume 18 of the Statutes at Large (the Revised Statutes of 1874) could be linked by page later.
- Sections moved between titles other than by a "formerly classified" note, and combined repeal entries
  (`§§ 44 to 46`) keep only their endpoints.
- Laws that cite a section without amending it (PLAW MODS `USCode` elements) are read but not shown yet.
- The Congressional Record before 1994 is shown as dates only (the bound Record is on GovInfo by volume, not by day).
