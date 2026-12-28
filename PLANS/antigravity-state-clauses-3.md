# Item 34, Batch 3: Current State Constitutions (`MO`–`OK`)

Branch: `antigravity/state-clauses-3` (stacked on `antigravity/state-clauses-2` / PR #537, which is stacked on PR #533)

## Summary
Added 10 current state constitutions in `data/state-const/reader-keys.json` order after Batch 2:
- **MO** (Missouri Constitution of 1945, as amended) — 56 checked matches
- **MT** (Montana Constitution of 1972, as amended) — 48 checked matches
- **NE** (Nebraska Constitution of 1875, as amended) — 47 checked matches
- **NV** (Nevada Constitution of 1864, as amended) — 48 checked matches
- **NM** (New Mexico Constitution of 1912, as amended) — 43 checked matches
- **NY** (New York Constitution of 1894, revised 1938, as amended) — 35 checked matches
- **NC** (North Carolina Constitution of 1971, as amended) — 38 checked matches
- **ND** (North Dakota Constitution of 1889, as amended) — 47 checked matches
- **OH** (Ohio Constitution of 1851, as amended) — 48 checked matches
- **OK** (Oklahoma Constitution of 1907, as amended) — 54 checked matches

Total after Batch 3: **52 federal clauses**, **1,854 checked matches** (0 keyword-only), **1,310 state provisions** across **39 states**.
- `docs/data/state-federal-clauses.js`: 754,887 B
- `docs/data/clause-parts/`: 149 files (1,737 KB)

## Notable state-specific details verified against official text
- **Impeachment trial bodies differ**:
  - **MO `VII-2`**: Supreme Court tries impeachments (special commission of 7 jurists for Governor/Supreme Court), convicting by five-sevenths.
  - **NE `III-17`**: unicameral Legislature impeaches; Supreme Court tries (7 district judges if a Supreme Court judge is impeached).
  - **NY `VI-24`**: Court for the Trial of Impeachments combines Senators and Court of Appeals judges.
- **Veto overrides**: **NE `IV-15`**, **NC `II-22`**, and **OH `II-16`** use **three-fifths** overrides (not two-thirds).
- **Modern digital privacy / search clauses**: **MO `I-15`** (`electronic communications and data`), **MT `II-110`** (`electronic data and communications`), **NY `I-12`** (`telephone and telegraph communications`).
- **Slavery without crime exception**: **NE `I-2`** and **NV `I-17`** (amended 2024).
- **Pardon boards**: **NE `IV-13`**, **NV `V-14`**, and **OK `VI-10`**.
- **Notable omissions confirmed**: **NC** has no express Establishment Clause, Fourth Amendment clause, Double Jeopardy Clause, or Takings Clause; **NY** has no Second or Third Amendment clause or Contract Clause.

## Upstream data finding (New Mexico R2 copy truncated)
In `data/raw/state-const-text/nm.json` (fetched from the site's R2 copy), several sections end mid-sentence or mid-word: `II-5`, `II-11`, `II-14`, `II-15` (`"jeop-"`), `II-17`, `III-1`, `IV-1`, `IV-30`, `IV-36`, `XIX-1`, `XIX-2`, and `XX-20`. Quotations in Batch 3 stay faithful to the R2 reader copy and notes flag the truncation. Re-fetching New Mexico from the official source is recommended as a separate data task (not changed here).

## Editor notes stripped
Added `EDITOR_NOTES` patterns for `mo`, `nm`, `ny`, `nc`, `oh` (strips concatenated neighbor sections appended in `oh.json`), and `ok`.

## Verification
- `python3 scripts/build_state_federal_clauses.py --check`: passed (1,854 checked, 0 keyword-only).
- `node tests/state-federal-clauses.cjs`: passed (52 federal clauses, 39 states).
- `node tests/clause-data.cjs`: passed.
- `sh scripts/stamp.sh code`: stamped `v=202612281955`.
- Real-browser check (`http://localhost:8090`, 1280x900 desktop & 390x844 mobile, light & dark): passed on `second-amendment`, `fourth-amendment`, `impeachment-trials`, `thirteenth-amendment`, `presentment` — 0 console errors, 0 horizontal overflow, all `#/code/...` links valid, all AI-checked labels present, 0 leaked editor notes.

## Official sources added
- MO: https://revisor.mo.gov/main/Home.aspx?constit=y
- MT: https://mca.legmt.gov/bills/mca/title_0000/chapters_index.html
- NE: https://nebraskalegislature.gov/laws/browse-constitution.php
- NV: https://www.leg.state.nv.us/const/nvconst.html
- NM: https://www.sos.nm.gov/legislation-and-lobbying/legal-resources/nm-constitution/
- NY: https://dos.ny.gov/new-york-state-constitution-0
- NC: https://www.ncleg.gov/Laws/Constitution
- ND: https://ndlegis.gov/constitution
- OH: https://codes.ohio.gov/ohio-constitution
- OK: https://oklahoma.gov/sos/executive-legislative-records/legislative-branch/official-oklahoma-statutes-session-laws.html
