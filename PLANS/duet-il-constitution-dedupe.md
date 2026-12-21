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
  - Transition Schedule `ts.<n>` -> `SCH-<n>` (see "Transition Schedule fix" below).
  - Everything else (`#/state-constitution`, `/il`, the preamble, `ts.0`, the 1818/1848/1870 pages)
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

## Transition Schedule fix (owner, Dec 21: "Fix the mislabel too")

The reader's source (Tocqueville `us-il.sqlite`) nests the 1970 Transition Schedule inside Article XIV, so the build keyed its
sections as "Art. XIV, §§ 5–10" (`XIV-5` … `XIV-10`, cited "Ill. Const. art. XIV, § 6") and dropped its §§ 1–4 as repeats
of Art. XIV, §§ 1–4. The reader data is on R2, so the fix is in the build and needs a PC rebuild:

- `scripts/tocqueville_adapter.py` (`build_cons`, Illinois only): a leaf under Article XIV belongs to the schedule from the
  point where a node names it ("schedule" in its id, level, number, cite or heading) or the numbering restarts or passes
  § 4. Those leaves are keyed `SCH-<n>`, labeled "Transition Schedule, § n." and listed in their own outline group,
  "Transition Schedule", after Article XIV. The state entry gets `sch: "Transition Schedule"`. The build prints the
  schedule's section numbers: compare them with the official copy (§§ 1–10, several of them removed).
- `docs/app-code.js`: `consX` labels `SCH-6` "Transition Schedule, § 6" and cites it "Ill. Const. transition sched. § 6"
  when the state entry has `sch`. Old links keep working both ways: on `ilcons`, a missing `XIV-5` … `XIV-10` goes to
  `SCH-<n>` once rebuilt, and before the rebuild a missing `SCH-<n>` (n ≥ 5) goes to the old `XIV-<n>` (other missing
  schedule sections open the whole constitution).
- `docs/app.js`: the retired page's `ts.<n>` links now go to `SCH-<n>` (the fallback above covers the time before the rebuild).
- `tests/test_il_transition_schedule.py`: both shapes (a "Transition Schedule" node, and flat numbering that restarts).

### PC steps for Claude Code

1. `python scripts/build_state_codes.py il` and check the printed line "il: Transition Schedule …": it should list the
   schedule's sections (§§ 1–10 as the dataset has them), and Article XIV should keep §§ 1–4 only.
2. `python scripts/build_uscode.py --refresh-headings`, `python scripts/build_usc_cites.py --add-states il`,
   `python scripts/check_code_release.py`, then publish the reader files as usual (`python scripts/r2_statutes_sync.py`).
3. Open `#/code/ilcons/XIV-6` (should land on Transition Schedule, § 6, "Authorized Bonds") and `#/code/ilcons/XIV-4`.

Opinions that cite the schedule by name ("Transition Schedule, sec. 9") are still not matched by the citation scan.

## Checked (cloud)

- `node tests/state-courts.cjs` passes (new `provHref` cases).
- jsdom run of `docs/index.html` from a local server: 12 old addresses land where listed above; no `state-constitution`
  link left in the page; the Statutes dropdown reads U.S. Code, Federal court rules, Federal regulations, Federal Register,
  Major federal statutes, State codes & constitutions, State rules & AG opinions, 50-state surveys.
- The live reader at lexconstitutio.com in a real browser at 1440 px and 500 px: `#/code/ilcons` (14 articles, 146
  sections), `I-6`, `XIV-6`.
- Transition Schedule: `python -m unittest tests/test_il_transition_schedule.py` passes; jsdom with small fixture files for the
  reader data, before and after the rebuild: `XIV-6` -> `SCH-6`, `SCH-6` -> `XIV-6`, `SCH-2` -> the whole constitution, and
  the outline shows the "Transition Schedule" group. The rebuilt data itself is not checked (the dataset is on the PC).
- Not checked: this branch in a real browser (the cloud session has no local browser and its remote browser can't open a
  local server). Worth a look on the PC preview: the Statutes dropdown and phone menu.
