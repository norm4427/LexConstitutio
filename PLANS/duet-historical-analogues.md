# Historical analogue finder (Duet stream, branch duet/historical-analogues)

Storyboard item (ops/Storyboard.txt, NEXT): "historical-analogue finder: early statutes in the library sorted by subject
for Bruen-style history tests; link out to Duke's gun-law repository rather than copy it (M)".

## What it is

`#/analogues` sorts the early enactments already in the library into 22 subjects, so a reader building or checking a
history-and-tradition argument (Bruen, Rahimi, Kennedy v. Bremerton, Jarkesy, the removal cases) can find the federal
acts of the founding decade on a subject in one place.

- Source texts: the 461 acts of the First through Fifth Congresses (`docs/data/library-statutes.js`, Statutes at Large
  vol. 1 on Wikisource) and three earlier enactments from the founding-documents shelf (English Bill of Rights 1689,
  Virginia Statute for Religious Freedom 1786, Northwest Ordinance 1787). 394 of the 464 fall under at least one subject.
- Subjects, in two groups. Rights: militia; arms, ammunition and military stores; aliens, enemies and people treated as
  dangerous; keeping the peace and sureties; crimes and punishments; speech, press and sedition; religion; searches and
  seizures; juries, trials and bail; slavery; Indian affairs. Government: offices and removal; federal courts; Congress,
  elections and census; army, navy and war; taxes and spending; trade and navigation; money and banks; post office;
  patents and copyrights; territories; public health and quarantine.
- Each subject page: an AI-written note (labelled, from Claude), links to the matching clauses in the Annotated
  Constitution, the Originalist's Corner topics and the leading cases on the site; then every act with its matching
  sections, each a short excerpt linked to its paragraph in the reader (`#/library/statute/<id>?p=N`), with filters by
  Congress and title and an order by number of matching sections.
- Full-text search (`#/analogues?q=`) over every paragraph of the early enactments, loading the library texts on demand.
- Duke's Repository of Historical Gun Laws is linked, not copied: each gun-related subject names the Duke subject to
  search (Militia Regulations; Purchase or Sale of Weapons; Manufacture, Inspection, or Repair of Weapons; Taxation;
  Storage; Felons, Foreigners and Others Deemed Dangerous By the State; Race and Slavery Based; Sentence Enhancement for
  Use of Weapon; Transportation). Links: https://firearmslaw.duke.edu/repository-of-historical-gun-laws and
  .../advanced-search (both confirmed by web search on Dec 19; the cloud session could not open firearmslaw.duke.edu).

## How it works

`scripts/build_analogues.py` holds each subject's keyword pattern for a section, an optional title pattern and the
number of matching sections needed when the title doesn't match. Editorial notes inside the Wikisource text (later case
citations, "Ibid.") are skipped. Each listing keeps up to three excerpts, cut at word boundaries; the build checks every
excerpt word for word against the paragraph and stops on a miss. Leading cases are looked up in caseindex.js by citation.

Output: `docs/data/analogues.js` (130 KB: subjects, acts, lists) and `docs/data/analogues/<subject>.js` (excerpts,
loaded when a subject opens; 432 KB for all files together). `docs/app-analogues.js` renders the page and injects
`styles-analogues.css` itself. `tests/analogues.cjs` checks the data (every excerpt verbatim, counts, files) and renders
the index, a subject, the Congress filter and a search with a stand-in DOM.

Known limits: keyword rules, not a reading of the law. Broad subjects (taxes, trade, war) catch appropriation lines;
the page says the sorting is by keywords. Subject notes were written by Claude and should get a read before launch.

## Wiring (done on this branch after PRs #36–#51 merged via #52)

- `docs/app.js`: `case 'analogues'` in the route switch (loads `app-analogues.js`), `analogues: 'corner'` in the nav map,
  a "Historical analogue finder" card beside "Acts of the First Congresses" on the library's early-practice shelf, a link
  on the `#/library/statutes` list page and an "Early statutes by subject →" link in the Annotated Constitution panel.
- `docs/index.html`: "Historical analogues" in the Originalist's Corner menu and in the site map; stamped.
- `README.md`: feature line, build command and test line.
- `sh scripts/stamp.sh` and `python scripts/fix_text.py` run (0 repairs). `docs/data/asof.js` was left as on main: in a
  shallow cloud clone `build_asof.py` dates files from the clone's cut-off commit, which would have moved eight dates back.

## Still open

1. Browser check, not done in the cloud (no headless browser could be started there): `#/analogues`,
   `#/analogues?s=militia`, `#/analogues?s=taxes&c=3&sort=hits`, `#/analogues?q=gunpowder`, the library home and
   `#/library/statutes`, at 1200 and 360 px, light and dark. Check that the Duke box sits beside the list at 1200 and
   above it at 360, and that the AI note box reads well in dark mode.
2. Optional: an entry in `build_search_index.py` so the smart search finds the page, and a static page in `build_seo.py`.
3. Read the 22 AI-written subject notes before launch.
