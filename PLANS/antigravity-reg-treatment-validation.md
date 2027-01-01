# Antigravity Item 42: Harden `scripts/reg_treatment.py` Lookup & Validation (`antigravity/reg-treatment-validation`)

Scope: prepare `scripts/reg_treatment.py` for additional court rulings on regulations (`Administrative law #4`) by resolving moved circuit IDs via `docs/data/circuit-moved.js` at opinion lookup and closing two validation gaps in `problems()`. No edits were made to `data/reg_treatment.json`, lower-court mappings, `docs/data/reg-treatment.js`, or any site page/style files.

## Changes Made
1. **Moved circuit ID resolution at opinion lookup (`load_circuit_moved`, `resolve_opinion_target`, `opinion` in `scripts/reg_treatment.py`):**
   - Resolves moved circuit IDs strictly through `docs/data/circuit-moved.js` (`window.CIRCUIT_MOVED`), with no speculative fallback or name/date guessing.
   - Confirmed the three moved entries currently in `data/reg_treatment.json` resolve to their canonical targets in `docs/data/circuit-index/`:
     - `ca5/2780541` (`2015-02-19`, *Contender Farms*) -> `ca5/2015/8442127`
     - `cadc/3066450` (`2012-08-24`, *R.J. Reynolds*) -> `cadc/2012/807354`
     - `ca7/4316875` (`2016-10-31`, *Owner-Operator*) -> `ca7/2016/8443010`
   - **Fail-closed guards:** rejects conflicting duplicate keys in `circuit-moved.js`, malformed target strings, court mismatches, year mismatches, non-self chained redirects, missing `circuit-index` targets, or date mismatches against the canonical `circuit-index` record.
   - **Preserved invariants:** Supreme Court lookups (`court == 'sc'`) bypass `circuit-moved.js` and keep `scotus/op/{id}.js`; `build()` keeps each entry's existing publication ID (`e['case']`) unchanged in `docs/data/reg-treatment.js`.
2. **Validation hardening in `problems()` (`scripts/reg_treatment.py`):**
   - **Outcome check:** replaced `e['outcome'] not in 'vpu'` (which previously accepted `""`, `"vp"`, `"pu"`, and `"vpu"` as substrings) with `not isinstance(e.get('outcome'), str) or e['outcome'] not in ('v', 'p', 'u')`.
   - **Ordered, non-overlapping ellipsis pieces:** advanced the search cursor to `at = i + len(p_piece)` (and rejected whitespace-only pieces with empty `plain(piece)`) so the same occurrence or overlapping slice of text can no longer satisfy multiple `' … '`-separated quotation pieces.

## Checks & 140-Entry Comparison
- `python3 -m unittest -v tests.test_reg_treatment_validation tests.test_reg_treatment tests.test_scripts`
- `node tests/admin-search.cjs`
- **Comparison against local `140` entries (`data/reg_treatment.json`):** `resolve_opinion_target()` succeeded for all `140 / 140` rows (`5` Supreme Court, `132` direct circuit, `3` moved circuit), and `problems()` passed `140 / 140` using synthetic opinion text matching each entry's quotation pieces (`0` false rejections from the stricter non-overlapping ellipsis rule or exact `('v', 'p', 'u')` outcome check).

## Unresolved Inputs / Deferred Steps
- **Remote R2 inputs unavailable offline:** full opinion texts (`https://opinions.lexconstitutio.com/circuit/op/...` and `scotus/op/...`) and current CFR section inventories (`statutes/cfr/part/{title}/{part}.js`) are hosted on R2 and were not fetched in this sandbox. `tests/test_reg_treatment_validation.py` verifies `opinion()`, `build()`, and `problems()` using synthetic text and mocked HTTP/CFR responses; `python scripts/reg_treatment.py build` should still be run in an environment with R2 access before publishing new entries.
- **Data cleanup left separate:** migrating the three moved cluster IDs in `data/reg_treatment.json` or fixing any misattributed lower-court `rv`/`ccit` mappings remains outside this PR.
