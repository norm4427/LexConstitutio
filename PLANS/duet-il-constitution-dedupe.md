# One place for the Illinois Constitution

Built in Claude Duet on 2026-12-21, branch `duet/il-constitution-dedupe`. The owner asked why the Statutes menu had a separate
"State constitutions (IL)" item when Illinois's statutes and constitution are already in the state code reader with the
other states. The separate page (PR #64, `docs/app-state-const.js`) was built while Illinois was thought to be blocked;
the state code upload of Dec 17 later added `ilcons` to the reader.

## What changed

- Menu (`docs/index.html`): the "State constitutions (IL)" item is gone from the Statutes dropdown, the phone menu and the
  site map. The dropdown's and phone menu's State law group now opens with "State codes & constitutions" (`#/code/states`),
  since nothing in either menu led to the state statutes page before.
- Old links (`docs/app.js`, route `state-constitution`): no page any more, only a redirect (`location.replace`, so Back
  doesn't loop):
  - `#/state-constitution/il/1970/<art>.<sec>` -> `#/code/ilcons/<Roman art>-<sec>` (`1.6` -> `I-6`, `1.8.1` -> `I-8.1`).
    All 140 sections of the old page exist in the reader (counts per article match).
  - Transition Schedule `ts.5`, `ts.6`, `ts.8`, `ts.9` -> `XIV-5` … `XIV-9` (see "Reader quirk" below).
  - Everything else (`#/state-constitution`, `/il`, the preamble, `ts.0`, `ts.2`, `ts.4`, the 1818/1848/1870 pages)
    -> `#/code/ilcons`; another state -> `#/code/states`.
- Case pages (`docs/app-state-courts.js`): an Illinois Constitution provision links to its section in the reader when it is
  the 1970 constitution (named, or in force on the decision date); earlier constitutions have no text on the site and stay
  plain tags. The court page's "Read the Illinois Constitution" link opens `#/code/ilcons`. `provHref` is in `_test`.
- Removed: `docs/app-state-const.js`, `docs/data/state-const/il-1970.js` (130 KB) and its styles in
  `docs/styles-constitution.css`. Kept: `scripts/build_state_constitution.py`, `data/state-const/il-1970/` and
  `tests/test_state_constitution.py`, for the citing-decision lists if they move into the reader later.

## What the old page had that the reader lacks

- The decisions of the Illinois Supreme Court citing each section (`il-cites.js`, never built: it waited on PR #50's PC run).
  The reader's "Citing references" tab and "Cited by" already list Supreme Court and circuit decisions; the state decisions
  could be added there through the same per-section cites files (`build_usc_cites.py --add-states il` reading the state
  court index) rather than a separate page.
- The preamble and Transition Schedule §§ 2 and 4 (not in the reader's source).
- The table of 26 proposed amendments, 1974–2022, with the vote (`data/state-const/il-1970/conampro.tsv`): could become a
  note on the reader's Constitution of Illinois landing page.
- Pages for the 1818, 1848 and 1870 constitutions listing the decisions that cite them (no text).
- "Amended <year>" marks on the 14 amended sections (the reader's History & notes tab carries the source lines).

## Reader quirk found

The reader's source files Transition Schedule §§ 5–10 as "Art. XIV, §§ 5–10" (Art. XIV has only §§ 1–4), so
`#/code/ilcons/XIV-6` is cited "Ill. Const. art. XIV, § 6" although it is Transition Schedule § 6 ("Authorized Bonds").
Not changed here.

## Checked (cloud)

- `node tests/state-courts.cjs` passes (new `provHref` cases).
- jsdom run of `docs/index.html` from a local server: 12 old addresses land where listed above; no `state-constitution`
  link left in the page; the Statutes dropdown reads U.S. Code, Federal court rules, Federal regulations, Federal Register,
  Major federal statutes, State codes & constitutions, State rules & AG opinions, 50-state surveys.
- The live reader at lexconstitutio.com in a real browser at 1440 px and 500 px: `#/code/ilcons` (14 articles, 146
  sections), `I-6`, `XIV-6`.
- Not checked: this branch in a real browser (the cloud session has no local browser and its remote browser can't open a
  local server). Worth a look on the PC preview: the Statutes dropdown and phone menu.
