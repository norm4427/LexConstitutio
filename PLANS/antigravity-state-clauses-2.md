# Item 34, Batch 2: Current State Constitutions (`IN`–`MS`)

Branch: `antigravity/state-clauses-2` (stacked on `antigravity/state-clauses-1` / PR #533)

## Summary
Added 10 current state constitutions in `data/state-const/reader-keys.json` order after Batch 1:
- **IN** (Indiana Constitution of 1851, as amended) — 47 checked matches
- **IA** (Iowa Constitution of 1857, as amended) — 44 checked matches
- **KS** (Kansas Constitution of 1859, as amended) — 41 checked matches
- **KY** (Kentucky Constitution of 1891, as amended) — 55 checked matches
- **LA** (Louisiana Constitution of 1974, as amended) — 53 checked matches
- **ME** (Maine Constitution of 1820, as amended) — 52 checked matches
- **MD** (Maryland Constitution of 1867, as amended) — 48 checked matches
- **MI** (Michigan Constitution of 1963, as amended) — 50 checked matches
- **MN** (Minnesota Constitution of 1857, as amended) — 47 checked matches
- **MS** (Mississippi Constitution of 1890, as amended) — 53 checked matches

Total after Batch 2: **52 federal clauses**, **1,390 checked matches** (0 keyword-only), **973 state provisions** across **29 states**.
- `docs/data/state-federal-clauses.js`: 562,507 B
- `docs/data/clause-parts/`: 149 files (1,440 KB)

## Notable state-specific details verified against official text
- **IN `V-14`**, **KY `88`**, **ME `IVP3-2` (§ 2-A line-item veto)**: override requires a **majority of all members elected** (not two-thirds); **MD `II-17`**: three-fifths of elected members.
- **MD `DR-37`** and **MS `XIV-265`**: retain reverse religious tests requiring belief in God / a Supreme Being; notes cite *Torcaso v. Watkins*, 367 U.S. 488 (1961).
- **MI `I-11`**: expressly protects electronic data and electronic communications (retains anti-exclusionary proviso outside the curtilage). **MI `VIII-2`**: broad bar on public aid/vouchers/tax benefits to nonpublic schools. **MI `II-1`**: still prints age 21 (superseded by 26th Amendment), intentionally excluded from `twenty-sixth-amendment`.
- **MN `V-7`**: pardoning power placed in a three-member Board of Pardons (Governor, Attorney General, Chief Justice).
- **IN `I-12`** & **KS `BR-18`**: use `"due course of law"` rather than `"due process"`. **KS `I-3`**: `"responsible for the enforcement of the laws"`.
- **LA `I-17`**: unanimous jury requirement for post-2019 offenses; **LA `IV-5`**: automatic first-offender pardon on sentence completion; **LA `XII-17`**: fundamental right to worship in a church/place of worship (promoted from keyword-only).
- **IA `I-1a`** & **LA `I-11`**: bear-arms strict scrutiny clauses.
- **KS `BR-14`**, **ME `I-18`**, **MD `III-55`**, **MI `I-6`**, **MI `I-12`**: promoted from keyword-only cross-check into `HAND_CHECKED`.
- **MD `III-40a`–`III-40c`**: added to `KEYWORD_SKIP` (county/highway/WSSC quick-take provisions repeating `III-40`).
- **Editor notes stripped**: added `EDITOR_NOTES` patterns for `ia`, `ky`, `la`, `me`, `md`, plus IA `office;*` footnote asterisk cleanup.

## Verification
- `python3 scripts/build_state_federal_clauses.py --check`: passed (1,390 checked, 0 keyword-only).
- `node tests/state-federal-clauses.cjs`: passed (52 federal clauses, 29 states).
- `node tests/clause-data.cjs`: passed.
- `sh scripts/stamp.sh code`: stamped `v=202612281951`.
- Real-browser check (`http://localhost:8090`, 1280x900 desktop & 390x844 mobile, light & dark): passed on `second-amendment`, `religious-test`, `fourth-amendment`, `presentment`, `pardon` — 0 console errors, 0 horizontal overflow, all `#/code/...` links valid, all AI-checked labels present, 0 editor notes visible.

## Official sources added
- IN: https://iga.in.gov/laws/constitution
- IA: https://www.legis.iowa.gov/law/statutory/constitutional
- KS: https://www.ksrevisor.gov/kanconst.html
- KY: https://apps.legislature.ky.gov/law/constitution
- LA: https://legis.la.gov/legis/Laws_Toc.aspx?folder=72
- ME: https://legislature.maine.gov/ros/LOM/MEConstitution
- MD: https://msa.maryland.gov/msa/mdmanual/43const/html/const.html
- MI: https://www.legislature.mi.gov/Laws/MCL?objectName=mcl-CONSTITUTION
- MN: https://www.revisor.mn.gov/constitution/
- MS: https://www.sos.ms.gov/publications-external-affairs/mississippi-law
