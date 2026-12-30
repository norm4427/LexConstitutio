# Item 36: Appeals decisions on clause pages

Branch: `antigravity/clause-appeals` (from `main`, after Item 34 / PR #539 merged)

## Review (Claude Code, Dec 30)
- Every "later citations" count was 0, because the index holds opinion ids as numbers and `site-data/ccit` as text: "Most cited" only repeated
  "Newest". Fixed here and in `build_doctrine_appeals.py`, which had the same fault live.
- The circuit filter often came up empty (50 rows for all circuits). Now the 12 newest and 12 most cited from each circuit.
- 192 of 1,676 decisions filed under a whole section or under the Second or Third Amendment were not about the clause: 32 of 43 "Third
  Amendment" rows were Fannie Mae contracts and complaints, 17 of 18 "Migration or Importation" rows cited only "art. I, § 9".
  `--check` now reads the words around each such citation.
- A docket's decisions more than a year apart are kept as separate decisions. The numbers below are from before the review.

## Summary
- Added `scripts/build_clause_appeals.py`, modelled on `scripts/build_doctrine_appeals.py`, reading each decision's cited constitutional provisions (`"k"` in `docs/data/circuit-index/*.js`) and incoming citation counts from `site-data/ccit/*.js`.
- Eligible clauses: **128 solo-key clauses** in `docs/data/clause-xwalk.js`. Explicitly skips the 6 shared keys (`am1`, `am5`, `am6`, `am14s1`, `a2s2c1`, `a2s2c2`) and any other key mapped to multiple clauses in `CLAUSE_XWALK["u"]` (21 clauses excluded).
- Deduplicates reissued opinions sharing the same court and Federal Reporter citation or docket number (`No. ...`), keeping the higher-cited (or newer) entry.
- Scanned **100,234** circuit decisions; **17,875** cite an eligible solo-key clause.
- Wrote **107 clause shards + `index.js`** in `docs/data/clause-appeals/` (**169,769 B total**, ~166 KB — strictly under the 1 MB budget; cap 50 rows/clause = union of 28 newest + 28 most cited).
- Top clauses: `fourth-amendment` (7,125), `cases-controversies` (3,589), `eighth-amendment` (3,366), `eleventh-amendment` (1,266), `commerce` (1,225), `supremacy` (854), `second-amendment` (800), `attainder-ex-post-facto` (518), `seventh-amendment` (507), `taxing-spending` (359), `tenth-amendment` (286), `contract-clause` (181).

## UI changes
- `docs/app-clause-hub.js`: renders **Appeals decisions** inside the clause page's **Connected** section (creating `#acs-connected` if absent) with **Newest** / **Most cited** segmented sort buttons and a **circuit filter** `<select class="ach-ap-ct">`. Wording uses `"cite this clause"` (never `"turn on"` or `"apply"`). Exported `appealsHtml` on `window.LexClauseHub` for testing.
- `docs/styles-constitution.css`: added `.ach-ap`, `.ach-ap-bar`, `.ach-ap-ct` matching `ops/DESIGN.md` tokens (`--sans`, `--ink`, `--bg`, `--line-2`, `--r`, `--accent`).
- `tests/clause-appeals.cjs`: validates <1 MB size cap, exclusion of shared keys, per-clause schema & deduplication, HTML controls/links, and phrasing rules.
- `README.md`: documented `scripts/build_clause_appeals.py`.

## Verification
- `python3 scripts/build_clause_appeals.py`: 107 shards + `index.js`, 169,769 B total.
- **30-row spot check against live R2 opinion text** (`https://opinions.lexconstitutio.com/circuit/op/...`):
  - **Initial pass (seed 42):** 30/30 confirmed citing the clause; spotted a reissued same-docket duplicate in `contract-clause` (`Pharm Research and Mfr v. Murrill`, `No. 24-30673`). Tightened dedup in `scripts/build_clause_appeals.py` to dedup `(court, docket)` too and rebuilt (removing 125 reissued duplicates).
  - **Post-dedup pass (seed 7):** **30/30 confirmed** across `cases-controversies`, `commerce`, `contract-clause`, `eighth-amendment`, `eleventh-amendment`, `fourth-amendment`, `second-amendment`, `seventh-amendment`, `supremacy`, and `tenth-amendment` (0 misses, 0 duplicates).
- `node tests/clause-appeals.cjs`: passed (`107 clauses, 17875 decisions, 169769 bytes`).
- `node tests/clause-data.cjs`: passed.
- `node tests/state-federal-clauses.cjs`: passed (`52 federal clauses, 50 states`).
- `node tests/style-rules.cjs`: passed (`38 stylesheets, 114 scripts`).
- `sh scripts/stamp.sh code`: stamped `v=202612292306`.
- **Not verified in browser**: local `localhost:8090` hit the sandbox `::1` loopback block during Item 35, so visual/interactive browser verification of the Connected subsection should be done on preview/live after merge.
