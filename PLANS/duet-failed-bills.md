# Bills that did not become law (Duet stream, Dec 22, 2026)

Storyboard: New feature ideas 3, "bills that did not become law (M-L, Duet build from GovInfo bulk, PC upload): bill
versions, amendments, committee reports and hearings by topic, linked to the act pages, marked as proposals". Owner's
go-ahead Dec 22. Code on `duet/failed-bills` (merged to main by Duet on the owner's word, Dec 22); the built data on
`duet/failed-bills-data` for the PC to upload to R2.

**Live since Dec 22:** the PC uploaded the data, compared a random sample with GovInfo's own records, and checked the pages
at desktop and phone width.

## What a reader sees

- **Bills that did not become law** (`#/bills`, Statutes menu after Acts of Congress; docs/app-failed-bills.js). Every
  bill (H.R., S.) and joint resolution (H.J.Res., S.J.Res.) of the 108th to 119th Congresses, 2003-2026, that never
  became a public or private law: 142,570 proposals. Search by words in the title, bill number or sponsor; filter by
  Congress (or all), how far it got, the CRS policy area, the constitutional clause the sponsor's authority statement
  cites, and a CRS subject term; order by furthest along, newest or most cosponsors. A table gives each Congress's
  count of bills introduced, enacted and not, and how far the rest got.
- **A bill's page** (`#/bill/118/hr/21`). Marked as a proposal: whether it died with its Congress or is still pending
  (the 119th sits until Jan. 3, 2027), the furthest step it reached, its last action, and flags for proposed
  constitutional amendments and failed votes. Then: the enacted law, where CRS marks a related or identical bill that
  passed (linked to the act page, `#/act/pl-…`); what it would have done (the latest CRS summary); every text version
  (GovInfo); the Library of Congress's steps; amendments offered (Congress.gov); committee reports (GovInfo, 104th
  Congress on); CBO cost estimates; the sponsor's constitutional authority statement with the clauses it names (linked to
  the Annotated Constitution and to other bills citing them); related bills; and in the side panel the sponsor,
  cosponsors, committees, policy area and CRS subjects (each a link to the other bills with it), and the sources.
- **Act pages** get a side panel, "Bills that did not pass" (`app-acts.js` mounts it for `pl-` laws): the bills CRS
  marks as related or identical to the bill that became the law, which did not pass themselves (2,730 laws have some).

Until the upload, `docs/data/failed-bills.js` says `live: false`: the menu has no link, the act panel shows nothing,
and `#/bills` says the collection is not ready yet. `--upload` sets `live: true` and adds the menu line.

## How it works

`scripts/build_failed_bills.py`:

1. `--fetch` downloads GovInfo's BILLSTATUS zips (`bulkdata/BILLSTATUS/<c>/<type>/BILLSTATUS-<c>-<type>.zip`, no key;
   about 480 MB for 48 zips) into `data/raw/billstatus/`, the same cache `build_authority_statements.py` uses. The 119th
   Congress's zips are fetched again each run, since that Congress is still sitting.
2. `--build` reads every record. A bill with any `<laws>` entry became law and is left out (and remembered, so related
   bills can link to it). For the rest it keeps titles, sponsor, cosponsor count, committees, policy area, subjects,
   the Library of Congress's own action lines (the chambers' floor-by-floor lines only where the Library has none),
   text versions, amendments, committee reports, CBO estimates, the latest CRS summary, related bills (with the law a
   related bill became), and the clauses its constitutional authority statement names (the parser of
   `build_authority_statements.py`, so the two features agree). Some records wrap fields in `<cdata>`; the build unwraps
   them first.
3. **Stage** is read from every action line and the text version names: vetoed (a veto message or "Vetoed by
   President"), passed both chambers, passed one chamber ("Passed/agreed to in House/Senate", engrossed or received
   versions), committee action (reported, placed on a calendar, hearings, markup, a motion to report), else introduced.
   Spot check of 16 random bills across the four upper stages (Dec 22): all right, including the 13 vetoes of the 118th
   Congress (Biden) and 9 of the 116th (Trump, one overridden and so enacted).
4. Outputs: `data/raw/uscode/bills/idx/<c>.js` (one row per bill: 450-770 KB gzipped per Congress, loaded one Congress
   at a time), `rec/<c>/<n>.js` (64 files per Congress, fnv1a(id) % 64), `bylaw/<n>.js` (64 files) and the small summary
   `docs/data/failed-bills.js` (7 KB). About 308 MB before gzip, all on R2 (`r2:statutes/usc/bills/`, served from
   statutes.lexconstitutio.com/usc/bills/, gzip-encoded by `r2_statutes_sync.py bills`). Nothing large is in docs/.

## Counts (build of Dec 22, 2026)

| Congress | introduced | enacted | not enacted | committee action | passed one chamber | passed both | vetoed |
|---|---|---|---|---|---|---|---|
| 108th | 8,621 | 504 | 8,117 | 745 | 518 | 21 | 0 |
| 113th | 9,083 | 296 | 8,787 | 1,003 | 464 | 2 | 0 |
| 118th | 16,565 | 274 | 16,291 | 1,418 | 672 | 3 | 13 |
| 119th (sitting) | 18,113 | 167 | 17,946 | 1,468 | 810 | 203 | 2 |

All twelve Congresses: 142,570 not enacted, 4,334 enacted. 4,014 bills of the 114th-118th Congresses link to an enacted
related bill. Authority statements: on House bills since 2011; 39% of them name a clause by number that the site's
clause list holds.

## Not done, and why

- **Hearings.** BILLSTATUS does not list hearings, and GovInfo's hearing records (CHRG) don't name the bills they
  covered in a field the build can match. A later step could match hearing titles to bill titles; left out rather than
  guessed.
- **Before 2003.** BILLSTATUS starts with the 108th Congress. Older bills are on GovInfo only as text (103rd on) and on
  Congress.gov (not reachable from the cloud).
- **Simple and concurrent resolutions** are left out on purpose: they never go to the President.
- **"Related bill"** is CRS's broad label (shared provisions, a companion, a later version). The pages say so and show the
  label; only "Identical bill" means the same text.
- **Browser check.** The cloud has no browser for the site; the pages were checked with `node tests/failed-bills.cjs`
  against stand-in data and the real record shapes. The PC checks them in the preview right after the upload (below).

## PC steps

1. Get the data, either from the branch:
   `git fetch origin duet/failed-bills-data` then
   `git archive origin/duet/failed-bills-data bills-data | tar -x` and
   `for f in bills-data/*.tar.gz; do tar -xzf "$f" -C data/raw/uscode; done` (creates `data/raw/uscode/bills/`), then
   delete `bills-data/`; or rebuild it: `python scripts/build_failed_bills.py --fetch --build` (about 5 minutes).
2. `python scripts/build_failed_bills.py --upload` (gzips and copies to `r2:statutes/usc/bills/`, sets `live: true`
   in docs/data/failed-bills.js and adds the Statutes menu line).
3. Preview (`lexconstitutio`, port 8090): `#/bills`, `#/bills?c=all&q=term limits`, `#/bill/118/hjres/11`,
   `#/bill/118/hr/21`, and an act page such as `#/act/pl-118-31` (side panel), at desktop and phone width, light and dark.
4. `sh scripts/stamp.sh code`, commit docs/data/failed-bills.js, docs/site-menu.js and docs/index.html, push.

Later refreshes: `--fetch --build --upload` (the 119th Congress's bills move to "died" after Jan. 3, 2027; set
`CURRENT = 120` in the script when the 120th Congress's zips appear).

## Tests

`python3 -m unittest tests.test_failed_bills` (record parsing on two real trimmed records in
`tests/fixtures/billstatus/`, stage words, file numbers, the menu line) and `node tests/failed-bills.cjs` (links,
filters, both pages and the act panel, and the pages staying hidden until live).
