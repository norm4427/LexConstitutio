# Antigravity Item 43: Administrative Law #4 — Offline Candidate Scan for Regulation Rulings (`antigravity/reg-candidates`)

## Scope & Method
- **Offline corpus:** `763` local Supreme Court opinion files in `docs/data/op/*.js`, scanned offline with `scripts/check_reg_candidates.py` calling `reg_treatment.passages()` across **all** opinion parts (Court/majority opinions and separate opinions).
- **Cross-checks:**
  - `data/reg_treatment.json` (`140` existing records; `5` Supreme Court `sc` entries: `1980/80-756`, `1987/86-495`, `1997/96-1375`, `2001/00-1937`, `2001/00-6029`).
  - Local CFR part outlines (`docs/data/cfr/t*.json`, eCFR snapshot `2026-12-18` per `docs/data/cfr/status.json`) and case-level CFR mappings (`docs/data/cfr/bycase/*.json`).
  - Local case metadata (`docs/data/scotus.js`) and U.S. Reports page markers inside `docs/data/op/*.js`.
- **Source & data boundaries:** No R2 fetches, no uploads, and no edits to `data/reg_treatment.json`, `docs/data/`, or `scripts/reg_treatment.py`.

## Offline Scan Counts (`763` Local Opinions)
| Metric | Count | Notes |
| --- | ---: | --- |
| Local `docs/data/op/*.js` files scanned | 763 | `docs/data/op-index.js` `ids` |
| Local op files mentioning `C.F.R.` / `CFR` | 66 | Raw text mention |
| Local op files in `docs/data/cfr/bycase/*.json` | 58 | Mapped to current `t*.json` parts (`544` total SC cases in `bycase` across R2 + local) |
| Existing `data/reg_treatment.json` records | 140 | `5` `sc`, `135` circuit |
| Existing `sc` records present in local `docs/data/op/` | 0 | All `5` existing `sc` records reside in `docs/data/op-index.js` `r2` (`27,971` opinions), not local `ids` |
| `reg_treatment.passages()` hits (spans) | 11 | Across `9` distinct cases (`7` spans in majority/Court opinions, `4` in separate opinions) |
| Candidates passing automated filters | 0 | `11 / 11` excluded |
| Qualifying new C.F.R. rulings after hand check | **0** | All `11` hits excluded (details below) |

Automated exclusion tag counts (a hit can carry more than one tag):
- `no_cfr_citation`: `10` *(up from `9` after matching `bycase` entries strictly to `(title, part)` citations in the opinion part under test: `1969/131` dissent has no C.F.R. citation of its own while `bycase` reflects the majority's `45/233`, so `no_cfr_citation` now applies to the dissent and its false `part_only_no_section_pin` flag is gone)*
- `separate_opinion`: `4`
- `non_cfr_rule_or_state_law`: `3`
- `party_or_lower_court_attribution`: `2`
- `sentence_lacks_cfr_or_agency_cue`: `1`

## Hand-Checked Exclusions (`reg_treatment.passages()` Hits, `11` Spans Across `9` Cases)

| Case ID | Case Name & Cite (Date) | Opinion Role & Author | Primary Pinpoint | Local / Raw C.F.R. Refs | Passage Kind & Matched Phrase | Exclusion Reasons |
| --- | --- | --- | --- | --- | --- | --- |
| `1940-1955/319us624` | *West Virginia State Bd. of Ed. v. Barnette*, 319 U.S. 624 (1943-06-14) | Concurrence (Murphy, J.) | 319 U.S. at 645 | None (`[]`) | `bad`: *"It is the claim of appellees that the regulation is invalid..."* | Separate opinion; party attribution (*"claim of appellees"*); state Board of Education flag-salute resolution, no C.F.R. citation |
| `1940-1955/320us591` | *FPC v. Hope Natural Gas Co.*, 320 U.S. 591 (1944-01-03) | Majority (Douglas, J.) | 320 U.S. at 601 | None (`[]`) | `bad`: *"does not mean that the regulation is invalid"* | Background constitutional ratemaking rule (*Block v. Hirsh* / *Nebbia*); no C.F.R. regulation cited or ruled invalid |
| `1940-1955/321us414` | *Yakus v. United States*, 321 U.S. 414 (1944-03-27) | Majority (Stone, C.J.) — 2 spans | 321 U.S. at 447 | None (`[]`) | `bad`: *"may thus be deprived of the defense that the regulation is invalid. There is no contention that the present regulation is void on its face..."* | Procedural EPCA exhaustion ruling, not a substantive ruling on validity; OPA Maximum Price Regulation No. 169 (wartime, no C.F.R. citation) |
| `1940-1955/321us414` | *Yakus v. United States*, 321 U.S. 414 (1944-03-27) | Dissent (Rutledge, J.) | 321 U.S. at 477 | None (`[]`) | `bad`: *"on the ground the regulation is void"* | Separate opinion (dissent); OPA Maximum Price Regulation No. 169, no C.F.R. citation |
| `1962/84` | *Fay v. Noia*, 372 U.S. 391 (1963-03-18) | Dissent (Harlan, J.) | 372 U.S. at 468 | None (`[]`) | `bad`: *"then the rule is invalid in every significant sense"* | Separate opinion (dissent); habeas/state procedural default rule, no C.F.R. citation |
| `1968/5` | *Street v. New York*, 394 U.S. 576 (1969-04-21) | Majority (Harlan, J.) | 394 U.S. at 585 | None (`[]`) | `bad`: *"we conclude that the case is governed by the rule of Stromberg, and that appellant’s conviction must be set aside"* | Judicial doctrine (*"rule of Stromberg"*), not an agency regulation; no C.F.R. citation |
| `1969/131` | *Dandridge v. Williams*, 397 U.S. 471 (1970-04-06) | Dissent (Marshall, J.) | 397 U.S. at 530 | Majority cites `45 C.F.R. § 233.20` (`bycase`: `45/233`); dissent has none | `bad`: *"In my view Maryland’s maximum grant regulation is invalid under the Equal Protection Clause"* | Separate opinion (dissent); challenges a **state** (Maryland) AFDC maximum-grant regulation; no federal C.F.R. citation in dissent |
| `2003/02-1674` | *McConnell v. FEC*, 540 U.S. 93 (2003-12-10) | Majority (Stevens & O'Connor, JJ.) | 540 U.S. at 224 | Valid: `47/73`, `47/3`, `11/300`, `11/109`, `11/106`, `11/102`, `11/100`, `5/2635`; Unmatched: `47/36a` (1938 historical `47 CFR §36a4`, flagged `raw_cfr_absent_from_local_t_json`) | `good`: *"we uphold BCRA’s two principal, complementary features: the control of soft money and the regulation of electioneering communications"* | Statutory ruling on BCRA (not a C.F.R. rule); at 540 U.S. at 203 (`p[213]`), the Court explicitly declines to decide challenges to `11 C.F.R. § 109.21`, and `47 C.F.R. § 73.1943` (540 U.S. at 235–46) is cited only as a historical parallel when upholding BCRA § 504 |
| `2010/10-568` | *Nevada Comm'n on Ethics v. Carrigan*, 564 U.S. 117 (2011-06-13) | Majority (Scalia, J.) | 564 U.S. at 129 | None (`[]`) | `bad`: *"see this Court’s Rule 15.2 ... and we find no reason to sidestep that Rule here. ... The judgment ... is reversed"* | Supreme Court Rule 15.2 (*"this Court's Rule"*), not an agency C.F.R. regulation; no C.F.R. citation |
| `2013/12-10882` | *Hall v. Florida*, 572 U.S. 701 (2014-05-27) | Majority (Kennedy, J.) | 572 U.S. at 723 | None (`[]`) | `bad`: *"Florida's rule is invalid under the Constitution's Cruel and Unusual Punishments Clause"* | **State** law / Florida IQ-threshold rule, not a federal C.F.R. regulation; no C.F.R. citation |

## Secondary Audit of the `66` CFR-Mentioning Local Opinions & Gaps for Later Inclusion
A broader linear check of all `66` CFR-mentioning local `docs/data/op/*.js` files (`majority` opinions) surfaced **two** landmark Supreme Court regulation-upholding opinions that `reg_treatment.passages()` does not match due to phrasing, both of which remain **deferred / blocked for inclusion offline**:

1. **`1968/2` — *Red Lion Broadcasting Co. v. FCC*, 395 U.S. 367 (1969-06-09)** (hypothetical outcome if ever eligible: `u`):
   - **Primary pinpoints:** 395 U.S. at 375 (*"we hold them valid and constitutional"*) and 395 U.S. at 400–01 (*"we hold the regulations and ruling at issue here are both authorized by statute and constitutional"*).
   - **Why missed by `reg_treatment.passages()`:** `GOOD` in `scripts/reg_treatment.py` requires `that` or `rule`/`regulation` inside a `we hold/conclude ...` span and does not match `"hold them valid"` or `"authorized by statute"`.
   - **Gaps blocking inclusion:**
     - `docs/data/op/1968_2.js` omits the block-quoted text of the amended personal-attack and political-editorializing regulations after `p[8]` (*"As they now stand amended, the regulations read as follows:"*), so `docs/data/cfr/bycase` records only `47 C.F.R. § 1.2` (from footnote 3 on declaratory-ruling reviewability).
     - The substantive regulations (`47 C.F.R. §§ 73.123, 73.300, 73.598, 73.679`) were repealed by the FCC in 2000; `reg_treatment.py build` rejects regulations absent from the current CFR.

2. **`1983/82-1005` — *Chevron U.S.A. Inc. v. Natural Resources Defense Council, Inc.*, 467 U.S. 837 (1984-06-25)** (hypothetical outcome if ever eligible: `u`):
   - **Primary pinpoint:** 467 U.S. at 866 (*"We hold that the EPA’s definition of the term 'source' is a permissible construction of the statute which seeks to accommodate progress in reducing air pollution with economic growth."*).
   - **Regulation identifiers:** `40 C.F.R. §§ 51.18(j)(1)(i), (ii) (1983)` (quoted in footnotes 2, 32, and 33); `docs/data/cfr/bycase` indexes `40/51` with `sections: []`.
   - **Why missed by `reg_treatment.passages()`:** The holding sentence says `"EPA's definition"` rather than `"rule"`, `"regulation"`, or `"C.F.R."`.
   - **Gaps blocking inclusion:**
     - `40 C.F.R. § 51.18` was recodified/replaced in later Clean Air Act Part 51 revisions, and R2 `statutes/cfr/part/40/51.js` is unreachable offline to verify current section coverage (per `PLANS/duet-reg-treatment.md`, replaced rules without a current section are normally left out or require review).
     - Any future inclusion must add a `later` note recording that *Loper Bright Enterprises v. Raimondo*, 603 U.S. 369 (2024) overruled the *Chevron* deference framework while stating it did not call into question prior specific holdings that agency actions are lawful.

3. **Scanner Safeguards & Broader Corpus Coverage Gaps (unreachable offline):**
   - `extract_opinion_parts()` resets page tracking at the start of each footnote and reads supported footnote `para[1]` page markers so unmarked footnotes after a body ending on page `N` leave `pinpoint_page` blank (`None`) rather than inheriting the body's trailing page.
   - `classify_passage_hit()` matches cited `(title, part)` pairs together against `bycase` entries only when cited in the opinion part under test, and exposes `unmatched_cfr_parts` / `unmatched_cfr_sections` with `raw_cfr_absent_from_local_t_json` even when valid `t*.json` parts are also present.
   - `27,971` Supreme Court opinions listed in `docs/data/op-index.js` `r2` (which hold all `5` existing `sc` entries in `data/reg_treatment.json`) and all federal court of appeals opinions (`r2:opinions/circuit/op/...`) are absent locally.
   - R2 CFR section inventories (`statutes/cfr/part/<title>/<part>.js`) and the GitHub Actions artifact `admin-cites/treatment.json` are unavailable offline.

## Verification
- `python3 scripts/check_reg_candidates.py` — `763` files scanned, `11` passage hits across `9` cases, `0` qualifying candidates, `11` excluded (`no_cfr_citation: 10`, `separate_opinion: 4`, `non_cfr_rule_or_state_law: 3`, `party_or_lower_court_attribution: 2`, `sentence_lacks_cfr_or_agency_cue: 1`; `2003/02-1674` also surfaces `unmatched_cfr_parts: ['47/36a']`).
- `python3 -m unittest -v tests.test_reg_candidates tests.test_reg_treatment tests.test_scripts` — `10` tests OK (including synthetic regression fixtures for title+part `bycase` matching, unmatched CFR visibility alongside valid parts, and footnote page marker isolation vs unmarked blank pinpoints).
- `node tests/admin-search.cjs` — `admin search: ok; 140 rulings on regulations` (unchanged).
