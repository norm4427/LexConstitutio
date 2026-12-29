# Antigravity item 34, batch 1: "How the states word this" (AL–ID)

Branch: `antigravity/state-clauses-1`  
States added (10, in the order of `data/state-const/reader-keys.json`): **AL, AK, AZ, AR, CA, CO, CT, FL, HI, ID**.  
Total now mapped: **19 states** (the original 9 plus batch 1), **51 federal clauses**, **900 matches**, **629 state provisions** (`docs/data/state-federal-clauses.js`, 371,945 B; `docs/data/clause-parts/`, 149 files, 1,142 KB total).

Per the storyboard instructions, the state picker in `docs/app-clause-hub.js` is left for the last PR (batch 4, OR–WY).

## Per-state counts

| State | Constitution | Matches | Keyword-only |
| --- | --- | ---: | ---: |
| AL | Constitution of Alabama of 2022 (as amended) | 53 | 0 |
| AK | Alaska Constitution of 1956 (as amended) | 47 | 0 |
| AZ | Arizona Constitution of 1912 (as amended) | 50 | 0 |
| AR | Arkansas Constitution of 1874 (as amended) | 56 | 0 |
| CA | California Constitution of 1879 (as amended) | 51 | 0 |
| CO | Colorado Constitution of 1876 (as amended) | 52 | 0 |
| CT | Connecticut Constitution of 1965 (as amended) | 44 | 0 |
| FL | Florida Constitution of 1968 (as amended) | 44 | 0 |
| HI | Hawaii Constitution of 1959 (as amended) | 43 | 0 |
| ID | Idaho Constitution of 1890 (as amended) | 52 | 0 |

## Notable details and review checks

- **Alabama (`al`)**: Recompiled as the Constitution of Alabama of 2022. `V-125` veto override requires a **majority of the whole number elected** (not two-thirds). `V-124` limits the Governor's clemency power to reprieves and commutations of death sentences (the legislature regulates pardons). `I-32` bars slavery and involuntary servitude with **no crime exception**. Added `I-3.01` (Alabama RFRA), `I-3.02` (worship and Ten Commandments display clause), and `XIV-263` (no public school funds for sectarian schools). `I-16` includes the June 2026 bail amendment text.
- **Alaska (`ak`)**: `II-20` **reverses the federal impeachment chambers** (Senate impeaches by two-thirds; House tries by two-thirds; judgment limited to removal). `II-16` requires **three-fourths** to override revenue/appropriation vetoes and two-thirds for others. Added `I-22` (right of privacy), `III-27` (recess appointments), and `VII-1` (no public funds for religious or other private educational institutions). Source text of `XIII-3` contains a literal typo `"Shshall"` in the state's copy; left verbatim.
- **Arizona (`az`)**: Added `II-3` (supremacy), `II-8` (privacy), `IX-10` (no aid to churches/private or sectarian schools), `XI-7` (no sectarian instruction or religious test in public schools), and `XX` (irrevocable religious toleration ordinance). `V-1` shows two competing 1992 proposition versions in the source and is not mapped. `V-7` notes `IX-22`'s three-fourths override for net revenue increases.
- **Arkansas (`ar`)**: `VI-15` veto override requires a **majority of the whole number elected** (not two-thirds). `XIX-1` disqualifies atheists from office and testifying (noted alongside *Torcaso v. Watkins* (1961), matching the site's treatment of `SC VI-2`). `AM21-1` permits prosecution by information alongside `II-8`'s grand jury clause. `AM51-17` repeals Amendment 8's poll tax. `AM80-1` vests judicial power (replacing `VII-1`).
- **California (`ca`)**: Reader copy has no official headings (truncated first words), so `TITLE_OVERRIDES` supplies plain topic headings for all mapped sections. Added `I-1` (privacy), `I-24` (unenumerated rights plus lockstep criminal-procedure construction), `I-31` (anti-discrimination/no preference), `V-5` (90-day confirmation rule extended past recess), `IX-8` and `XVI-5` (bars on public money/aid for sectarian schools). California has no state Second Amendment, Speech or Debate, or religious-test clause.
- **Colorado (`co`)**: `II-26` bars slavery and involuntary servitude with **no crime exception**. `II-23` allows the legislature to regulate or abolish the grand jury system. `IV-6` includes recess appointments; `IX-7` and `IX-8` cover sectarian aid and public-school religious tests. `XIX-2` requires 55% voter approval for amendments except pure repeals. **`II-30b` (held unconstitutional in *Romer v. Evans*, 1996) is intentionally omitted.**
- **Connecticut (`ct`)**: `I-8` replaces grand jury indictment for death/life crimes with a probable-cause hearing. `IV-13` limits the Governor's clemency power to reprieves until the end of the next legislative session. `VII-1` bars compelled support or sectarian preference. `XII-1` requires three-fourths in one session or majority in two successive assemblies.
- **Florida (`fl`)**: Added `I-23` (right to be let alone / privacy), `I-12` and `I-17` (noting their federal lockstep-construction clauses), `I-3` (no-aid clause), `III-17` (two-thirds House vote to impeach), `IV-8` (pardons/commutations require approval of two cabinet members), `VII-1` (subsection `(c)` appropriations), and `X-6` (eminent domain / private-transfer restriction).
- **Hawaii (`hi`)**: Added `I-6` (privacy — compelling state interest), `I-7` (invasions of privacy / intercepted communications), `V-6` (recess appointments), `VII-5` (appropriations), and `X-1` (no public funds for sectarian or private schools, noting the special purpose revenue bond exception).
- **Idaho (`id`)**: Added `I-3` (supremacy), `I-11` (arms), `I-13` (notes omission of an express confrontation clause), `IV-6` (recess appointments), `IV-7` (Board of Pardons holds pardon/commutation power; Governor only grants reprieves), `V-5` (treason), `IX-5` (no sectarian aid, noting the health-facilities authority exception), and `IX-6` (no religious test or sectarian instruction in public schools).

## Editor-note stripping and skipped keyword hits

Added `EDITOR_NOTES` patterns for `al` (`(Proposed by ...)` / `(Amended by ...)`), `ak` (`[Amended ...]` and trailing `B` artifact), `ar` (`[As amended by ...]`), and `hi` (`[Am ...]` / `[Ren ...]` / `[Add ...]`, which also drops the law-review citation appended to `I-6`).

Four keyword-only cross-reference hits were reviewed and added to `KEYWORD_SKIP`:
- `('due-process-14', 'ca', 'I-3')`: cross-reference to Art. I, § 7 in the public-records clause.
- `('establishment', 'al', 'I-3.01')`: legislative finding quoting the U.S. First Amendment.
- `('fourth-amendment', 'ca', 'I-24')`: lockstep-construction cross-reference.
- `('second-amendment', 'ak', 'XV-2')`: amendment-summary table scraped after the ordinance text.

## Checks run

- `python3 scripts/build_state_federal_clauses.py --check`: passed (51 clauses, 900 matches, 629 provisions, 19 states, 0 keyword-only).
- `node tests/state-federal-clauses.cjs`: passed (extended with AL–ID states, `MUST` assertions, editor-note regex checks, `CO II-30b` omission, and `CA I-3` exclusion).
- `node tests/clause-data.cjs`: passed.
- Local browser check at `http://localhost:8090` (1280px and 390px, light and dark mode) passed with zero console errors, zero horizontal overflow, clean AI-checked labels/notes, no editor notes, and valid `#/code/...` links across all five pages:
  - `#/corner/constitution?c=second-amendment` (17 states; no CA entry)
  - `#/corner/constitution?c=fourth-amendment` (CA I-1, FL I-23, AK I-22, HI I-6 & I-7)
  - `#/corner/constitution?c=establishment` (CA XVI-5 & IX-8, AL XIV-263, AK VII-1, CO IX-7, HI X-1, ID IX-5)
  - `#/corner/constitution?c=impeachment-trials` (AK II-20, AZ VIIIP2-1, FL III-17)
  - `#/corner/constitution?c=recess-appointments` (AK III-27, CA V-5, CO IV-6, HI V-6, ID IV-6)

### Pre-existing UI observations noted (not changed in this data PR; for item 35 / batch 4)

- Clicking the "States today" jump pill at 1280px scrolls the top half of the `#acs-states-today` heading under the sticky jump-pill bar.
- Clicking "▼ Show N more" expands extra entries below the button while leaving the button visible in the middle of the list with the same label.
- At 390px, the fixed bottom-right "Companion" button overlaps scrolled card content.

## Unsure / left for later

- Confirm whether `al I-13.5` (Foreign Law Amendment) or `al IV-73` (two-thirds vote for non-state charitable/educational appropriations) should also be linked to federal clauses.
- Remaining batches for item 34: batch 2 (`in`–`ms`), batch 3 (`mo`–`ok`), batch 4 (`or`–`wy` plus the state picker in `docs/app-clause-hub.js` and `docs/styles-constitution.css`).
- Before merge, run `python scripts/fix_text.py` if needed (none of the files changed here needed non-ASCII rewrites).
