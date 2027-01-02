# Antigravity Item 40: Contracts Numbered Like Amendments

## Root Cause

1. **`_NOT_CONTRACT` gaps in `scripts/build_circuits.py`:**
   - The lookahead only covered singular `Agreement|Lease|Contract|...` after `to`/`of`, limited modifiers to `{0,3}` ASCII words (`[A-Za-z&.,'-]+`), omitted common determiners (`a`, `an`, `each`, `such`, `said`, `any`), omitted instrument types (`Sublease`, `PSPAs?`, `Compact`, `Exhibit`, `Schedule`, `Addendum`, `Covenant`, `Facility`, `Guaranty`/`Guarantee`, `Stipulation`, `Warrant`, `License`, `Subcontract`, `APA`, `MOU`, `PSA`, `SPA`, `MSA`), omitted direct compounds (`Third Amendment Complaint`, `Third Amendment Agreement`, `Second Amendment Lease`), omitted contract-execution phrases (`Third Amendment, dated May 15, 2012`, `Third Amendment thereto`), and omitted preceding possessives (`the Lease’s Third Amendment`, `the Plan’s Second Amendment`).
   - Once an opinion introduced e.g. `"Third Amendment to the PSPAs"` or `"Third Amendment to the Lease"`, later references to `"the Third Amendment"` still matched `NAMED['amd']`.
2. **Inline shard links bypassed `_NOT_CONTRACT`:**
   - `link_text()` in `scripts/build_circuits.py` delegates to `build_opinions.Linker.find()` (`RX_AMD`), which had no contract-amendment exclusion at all. As a result, opinion shards emitted `[s, e, 'k', 'am*', '', sent]` links on `"Third Amendment to the Lease Agreement"` even when `_NOT_CONTRACT` rejected the match in `analyze()`.

## Changes

- **`scripts/build_circuits.py`**:
  - Bumped `RULES` from `5` to `6` so the next `--flag` run recomputes `data/raw/circuits/flags.json`.
  - Expanded instrument coverage (`_CONTRACT_CORE`, `_CONTRACT_LOWER`, `_CONTRACT_DIRECT`, `_RX_PRE_POSS`) to cover lowercase `lease`/`sublease`/`contract`/`indenture`/`mortgage` and lowercase multi-word agreements (e.g. `credit agreement`).
  - Added `_sentence_head()`, `_sentence_tail()` (via `_CLAUSE_SEP` using `build_opinions.SENT` plus `;?!\n`), and `_has_const_anchor()` so instrument matching cannot cross sentence boundaries (e.g. `First Amendment to the United States Constitution. The Complaint sought damages.`), and explicit Constitution anchors (`of the Federal Constitution`, `to the United States Constitution`, `U.S. Const.`) are protected even alongside `Acts` or in mixed contract/constitutional opinions.
  - Added `_RX_CONST_APPLY` guard so constitutional comparisons (`"application of the First Amendment to the Communications Act"`, `"relationship of the Fourth Amendment to the Federal Rules of Criminal Procedure"`) are preserved.
  - Removed the duplicate inline negative lookahead from `NAMED['amd']` so `is_contract_amendment()` and defined-shorthand filtering (preserving occurrences with `_has_ord_const_cue()`, including explicit Constitution anchors) govern both `analyze()` and `parse_opinion()` / `link_text()` (`_keep_cite()`).
- **`tests/test_circuit_contract_amendments.py`**:
  - Reproduces false constitutional tags/links on lease (including lowercase `lease`), credit agreement, PSPA, compact, plan, complaint, exhibit, dated/thereto, preceding-possessive, and same-opinion shorthand phrasing, while verifying true constitutional citations (including the *Shelley v. Kraemer* `334 U.S. 1` `"Fourteenth Amendment of the Federal Constitution and Acts of Congress"` sentence, sentence-boundary `"United States Constitution. The Complaint"`, and mixed contract + constitutional same-ordinal opinions) are preserved in both `analyze()` and `parse_opinion()`.

## Affected Records & Rebuild

- **SCOTUS shards (`docs/data/op/*.js`)**: scanned all local shards; `0` matches found for `<Ordinal> Amendment to/of ... <Contract/Lease/...>` patterns, so `scripts/build_opinions.py` needed no change.
- **Circuit index (`docs/data/circuit-index/*.js`) & R2 opinion shards (`opinions.lexconstitutio.com/circuit/op/`)**:
  - `data/clause_appeals_checked.json` already flagged **66** false-positive `am2` (34) and `am3` (32) tags in `docs/data/circuit-index/*.js` (filtered out of `docs/data/clause-appeals/` by `build_clause_appeals.py --check`, leaving 11 `am3` and 782 `am2` checked decisions). Examples include:
    - FHFA/PSPA `"Third Amendment"` decisions (`cadc/2017/4369359`, `4409482`, `8443413` *Perry Capital*; `ca5/2018/4517399`, `ca5/2019/4659161`, `ca5/2022/6448146`, `ca5/2023/9432446` *Collins*; `ca6/2022/8246428` *Rop*; `ca7/2018/4495195` *Roberts*; `ca6/2017/4445969` *Robinson*; `ca3/2018/4564067` *Jacobs*; `cadc/2026/10934773` & `cafc/2017/8699024` *Fairholme*)
    - Lease, real estate, compact, and commercial contract decisions (`ca4/2020/4745337` *Expo Properties*, `ca7/2019/4634282` *Division Six Sports*, `ca5/2020/4768527` *Vantage Deepwater*, `cadc/2015/2806463` *Howard Town Center Developer*, `ca7/2015/2797372` *Wisconsin v. Ho-Chunk Nation*, `ca8/2024/10129346` *Carroll Electric*, `ca5/2026/10773392` *Woods v. STS Services*, `ca5/2015/2797209` / `2800325` / `2806405` / `2813319`).
  - Bulk CourtListener source files (`data/raw/circuits/clusters.jsonl`, `data/raw/circuits/op/*.jsonl`) and R2 upload credentials reside on the owner's PC (unavailable offline in this sandbox). To refresh existing records and clear inline opinion-page links:
    1. `python3 scripts/build_circuits.py --flag --shards --force --index --upload`
    2. `python3 scripts/build_clause_appeals.py --check`
    3. `sh scripts/stamp.sh code`

## Verification

- `python3 -m unittest tests.test_circuit_contract_amendments tests.test_clause_appeals tests.test_circuit_daily tests.test_scripts`
- `python3 scripts/build_clause_appeals.py --check`
- `node tests/clause-appeals.cjs`
