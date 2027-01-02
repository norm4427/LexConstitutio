# Item 44: Supreme Court Regulation Review List Beyond the Local 763 (Offline Audit)

**Branch:** `antigravity/reg-review-list`  
**Script:** `scripts/check_reg_review_list.py`  
**Tests:** `tests/test_reg_review_list.py`  
**Scope & Constraints:** Offline audit only using `docs/data/cfr/bycase/*.json`, `docs/data/op-index.js`, `docs/data/scotus.js`, `docs/data/cfr/t*.json`, `docs/data/cfr/auth/*.json`, and `data/reg_treatment.json`. No network/R2 downloads, no `data/` or `docs/` edits, no outcome assignments (`v`/`p`/`u`), and no publication.

---

## 1. Verified Inventory Counts & Partition

Running `python3 scripts/check_reg_review_list.py` against the local repository verifies:

- **`docs/data/cfr/bycase/*.json`:** `256` shards (`00.json`–`ff.json`), `17,440` total case keys (`16,896` circuit keys + **`544` Supreme Court keys**).
- **Metadata cross-check (`docs/data/scotus.js`):** All `544` Supreme Court `bycase` keys exist in `scotus.js` (`0` missing).
- **Opinion location (`docs/data/op-index.js`):**
  - `58` of `544` are in the `763` local `docs/data/op/*.js` files (`ids`, `0` overlap with `r2`).
  - **`486`** of `544` are on R2 (`r2`, `27,971` total SC R2 IDs).
  - `0` of `544` are unindexed.
- **Existing Supreme Court entries (`data/reg_treatment.json`):** `140` total records, **`5`** with `court == "sc"`:
  1. `1980/80-756` — *Schweiker v. Gray Panthers*, `453 U.S. 34` (`42/435`, `sections: []`)
  2. `1987/86-495` — *K Mart Corp. v. Cartier, Inc.*, `486 U.S. 281` (`19/133`, `['133.21']`)
  3. `1997/96-1375` — *Regions Hospital v. Shalala*, `522 U.S. 448` (`42/413`, `sections: []`)
  4. `2001/00-1937` — *Barnhart v. Walton*, `535 U.S. 212` (`20/404`, `['404.1520', '404.1592']`)
  5. `2001/00-6029` — *Ragsdale v. Wolverine World Wide, Inc.*, `535 U.S. 81` (`29/825`, `['825.700']`)
  All `5` existing Supreme Court entries are in `r2` (`0` in the local `763`).
- **Remaining unreviewed R2 Supreme Court IDs:** `486 - 5 = 481` IDs (`779` CFR part references).

---

## 2. Deduplication Results

- **Cross-shard duplicates:** `0` duplicate keys across the `256` `bycase` shards.
- **Shard placement (FNV-1a hash):** `0` mismatches between case ID hash and shard filename.
- **Within-case `(title, part)` duplicates:** `0` duplicate rows inside any single case's `bycase` list.
- **Consolidated / companion Supreme Court opinions (`3` groups among the `544`):**
  1. **`551 U.S. 701` (`2007-06-28`):** `2006/05-915` (*Meredith v. Jefferson County Board of Education*, in R2) is consolidated with `2006/05-908` (*Parents Involved in Community Schools v. Seattle School District No. 1*, in local `763`), sharing `usrep551701.pdf` and identical `bycase` references (`45/80`, `34/280`). Because the consolidated opinion already exists locally under `2006/05-908`, `2006/05-915` is **not** beyond the local `763` opinion set.
  2. **`598 U.S. 175` (`2023-04-14`):** `2022/21-1239` (*SEC v. Cochran*) and `2022/21-86` (*Axon Enterprise, Inc. v. FTC*) — both in R2, sharing `598us1r10_febh.pdf` and identical `bycase` references (`16/3`, `17/201`). Deduplicated to `1` R2 opinion (`2022/21-1239`).
  3. **`609 U.S. 958` (`2026-06-30`):** `2025/24-43` (*West Virginia v. B.P.J.*) and `2025/24-38` (*Little v. Hecox*) — both in R2, sharing `609us2r68_hgci.pdf` and identical `bycase` references (`34/106`, `45/86`). Deduplicated to `1` R2 opinion (`2025/24-38`).
- **Distinct unreviewed R2 opinion units after deduplication:** **`478`** (`481 - 1 local-covered companion - 2 R2 companion IDs`).
- **Conflict-safe consolidation guard (`dedupe_consolidated_cases`):** Cases are merged into `consolidated_groups` only when they share a single non-empty, non-placeholder `cit`, a single non-empty `pdf`, and at most one non-empty `dec`. When cases share a citation with different or missing Court PDFs (e.g., if `2020/18-1447` *Republic of Hungary v. Simon* and `2020/19-199` *Salinas v. U.S. Railroad Retirement Board* both appear on `141 S. Ct. 691` with different PDFs — only *Salinas* is in the current `bycase` input), share a placeholder `___` citation, or share a PDF with a missing or differing citation (not assuming every shared PDF is one ruling), `dedupe_consolidated_cases` keeps them separate (`status: "review_conflict"`), surfaces `consolidation_evidence_conflict`, and records the conflict in `deduplication.consolidation_conflicts`. Rerun on the current `544` Supreme Court IDs finds **`0` consolidation conflicts**.

---

## 3. Missing / Ambiguous CFR References & Offline Limitations

Checking all `779` references across the `481` unreviewed R2 IDs against `docs/data/cfr/t*.json` (`49` titles; Title 35 Panama Canal is excluded by `scripts/build_cfr_links.py`) and `docs/data/cfr/auth/*.json`:

1. **Missing or reserved/range outline parts:** `0` missing titles, `0` missing parts, and `0` reserved/range outline parts (`scripts/build_cfr_links.py` already filtered references against the CFR outline at build time).
2. **Section prefix integrity (`section_prefix_mismatch`):** `audit_cfr_refs` checks every raw section value via `section_matches_part` (`<part>.<non-empty>`) and flags mismatched numeric/part prefixes (e.g., `999.21` or `42` under `40/52`) with `section_prefix_mismatch` while **retaining the raw section value** intact in `part_details.sections`, `mismatched_sections`, `ref_diagnostics.section_prefix_mismatches`, and `evaluate_candidate` (`refs` and `caution_flags`). Rerun across all `779` R2 unreviewed references finds **`0` section prefix mismatches** (and `0` across all `17,440` `bycase` keys).
3. **Empty section lists (`sections == []`):** **`143` of `779` references (`18.4%`)** lack section numbers: **`59`** cases have *only* empty-section references, and **`66`** additional cases have a mix of empty-section and sectioned references. Per `scripts/build_cfr_links.py`, `sections == []` arises from either:
   - bare Part-level citations (e.g., `"17 C.F.R. Part 240"` in `2023/22-859` *SEC v. Jarkesy*), or
   - **older, renumbered, or repealed sections** missing from today's CFR part outline (e.g., `8/3` pre-2003 EOIR regulations moved to `8/1003`; `45/233` in `1976/75-1181` *Batterton v. Francis*; `20/404` & `20/422` in `1989/88-1377` *Sullivan v. Zebley*; `11/116` in `2021/21-12` *FEC v. Ted Cruz for Senate*).
4. **Section list truncation (`>= 12` sections):** `build_cfr_links.py` caps `sections` at `[:12]`. **`2`** R2 candidates hit this cap:
   - `1984/83-1013` (*Chemical Manufacturers Ass'n v. NRDC*, `470 U.S. 116`) on `40/415` (`12` sections shown).
   - `2001/01-46` (*FMC v. South Carolina State Ports Authority*, `535 U.S. 743`) on `46/502` (`12` sections shown).
5. **Missing `auth/*.json` mappings:** **`17`** R2 candidate references lack a U.S. Code authority entry in `docs/data/cfr/auth/<title>.json` (e.g., `33/328`, `40/19`, `26/54`, `27/479`, `28/72`, `40/154`, `40/71`). This reflects coverage limits in the Parallel Table of Authorities and Rules rather than an invalid CFR part, but statutory-authority verification must be read from the primary opinion and USC text rather than assumed from `auth/`.
6. **Offline context gap (`cites/*.json` and `r2` texts absent):** `docs/data/cfr/bycase/*.json` stores only `[title, part, mentions, [sections]]`. Unlike `cites/<title>.json` (gitignored / R2-only), `bycase` omits **opinion bit** (`1` majority vs `2` concurrence vs `4` dissent) and **sentence snippets**, and `docs/data/cfr/t*.json` omits section-level inventories (`statutes.lexconstitutio.com/cfr/part/<t>/<p>.js`).

---

## 4. Named Spotlight Case Audits (No Outcomes Assigned)

### 1. *Heckler v. Campbell* — `1982/81-1983` (`461 U.S. 458`, decided `1983-05-16`)
- **CFR references:** `20/404` (`20` mentions; `PART 404—FEDERAL OLD-AGE, SURVIVORS AND DISABILITY INSURANCE (1950- )`; `sections: ['404.1520', '404.1563', '404.1567', '404.944']`; `auth` present).
- **Local `scotus.js` metadata:** `q=None`, `h=None`, `ds=None`, `tg=None`.
- **Triage & primary-source check:** `priority_check` (`score=5`, ranked #3 among all 481 R2 IDs by single-part mention count). Heavy `20/404` Subpart P density makes this a high-value primary-source read on R2 to verify whether the Court expressly ruled on the validity of the HHS medical-vocational guidelines ("grids", 20 C.F.R. pt. 404, subpt. P, app. 2 — note that Appendix 2 is not captured as a numbered `404.x` section in `bycase`) under the Social Security Act and APA, and to verify whether the 1983 sections match current `20/404` sections in `reg_treatment.py build`.

### 2. *Verizon Communications, Inc. v. Federal Communications Commission* — `2001/00-511` (`535 U.S. 467`, decided `2002-05-13`)
- **CFR references:** `47/51` (`22` mentions; `PART 51—INTERCONNECTION`; `sections: ['51.315', '51.319', '51.505', '51.511', '51.809']`; `auth` present).
- **Local `scotus.js` metadata:** `tg=['admin']`; `q`: *"Does the Telecommunications Act of 1996 authorize the Federal Communications Commission to require state utility commissions to set the rates charged by the incumbents for leased elements on a forward-looking basis untied to the incumbents' investment? Does the Act require incumbents to combine such elements at the entrants' request when they lease them to the entrants?"*; `h=None`, `ds=None`.
- **Triage & primary-source check:** `priority_high` (`score=8`, #2 single-part mention count). Strong convergence of `admin` tag, `q` directly challenging FCC rulemaking authority, and `22` mentions across five Part 51 sections. Primary-source reading on R2 must check the TELRIC pricing rules (`51.505`, `51.511`) separately from the UNE combination rules (`51.315`) and verify current section survival (`51.319`, etc.) rather than collapsing multiple rule rulings into one record without verbatim quotes.

### 3. *Boeing Company v. United States* — `2002/01-1209` (`537 U.S. 437`, decided `2003-03-04`)
- **CFR references:** `26/1` (`23` mentions — #1 highest single-part mention count among all 481 R2 IDs; `PART 1—INCOME TAXES`; `sections: ['1.861-17', '1.861-8', '1.994-1']`; `auth` present).
- **Local `scotus.js` metadata:** `tg=['admin']`; `q`: *"Was Boeing Co. required to take into account expenses incurred for R&D in accordance with applicable Treasury regulations in calculating its 'combined taxable income' for purposes of determining taxation with respect to its domestic international sales corporation and foreign sales corporation?"*; `h=None`, `ds=None`.
- **Triage & primary-source check:** `priority_high` (`score=8`), flagged **`broad_tax_part_26_1`**. Although *Boeing* has the highest single-part mention count (`23`), `q` frames the question as compliance with/application of Treasury R&D allocation rules (`1.861-8` vs. `1.861-17`, `1.994-1`) in DISC/FSC accounting. Primary-source reading on R2 must distinguish (a) an express holding on the regulation's validity/deference under IRC § 7805 from (b) mere application/interpretation of the accounting regulation, and verify whether the cited 1977 `1.861-8(e)(3)` vs. later `1.861-17` / `1.994-1` rules remain in today's CFR or were superseded/renumbered.

### 4. *Sackett v. Environmental Protection Agency* — `2022/21-454` (`598 U.S. 651`, decided `2023-05-25`)
- **CFR references (`8` parts, `23` total mentions):** `40/230` (`9`, `['230.3']`), `33/328` (`4`, `['328.3']`, missing `auth`), `33/320` (`3`, `['320.1', '320.4']`), `33/331` (`2`, `['331.2', '331.7']`), `33/209` (`2`, `[]`), `40/19` (`1`, `['19.4']`, missing `auth`), `40/120` (`1`, `['120.2']`), `40/125` (`1`, `['125.1']`).
- **Local `scotus.js` metadata:** `tg=['admin']`; `q`: *"What is the proper test for determining whether wetlands are 'waters of the United States' under the Clean Water Act?"*; `h`: *"The Clean Water Act extends only to wetlands that have a continuous surface connection with 'waters' of the United States—i.e., with a relatively permanent body of water connected to traditional interstate navigable waters, 33 U. S. C. §1362(7)..."*
- **Triage & primary-source check:** `priority_check` (`score=5`), flagged **`possible_statutory_or_rule_interpretation_cue`**, **`partial_empty_sections`**, and **`missing_auth_mapping`**. *Sackett* illustrates why high CFR frequency (`23` total mentions) and `tg=['admin']` do not automatically yield a `reg_treatment.json` entry: `q` and `h` frame the holding as statutory construction of `33 U.S.C. § 1362(7)` ("waters of the United States"), rejecting the agency's "significant nexus" standard rather than necessarily entering an APA vacatur of a named CFR rule; furthermore, EPA/Army Corps amended the WOTUS definitions (`33 C.F.R. § 328.3`, `40 C.F.R. § 120.2`) after *Sackett* to conform to the decision. Primary-source reading must check whether the Court expressly invalidated a specific codified regulation or only construed the statute while displacing a later-amended rule.

---

## 5. Distinguishing Mere Interpretation, Superseded Rules, and Non-Qualifying Posture

1. **Citation frequency alone cannot establish a ruling.** Among the `43` unreviewed R2 cases with `max_mentions >= 8`, many high-density cases are **not** regulation-validity rulings:
   - *Statutory preemption / FTCA / sovereign immunity:* e.g., `2025/24-1068` *Monsanto v. Durnell* (`40/152` `m=12`, `40/156` `m=10` — FIFRA preemption), `1987/87-498` *Berkovitz v. United States* (`42/73` `m=14` — FTCA discretionary-function exception), `2001/01-46` *FMC v. S.C. State Ports Authority* (`46/502` `m=14` — state sovereign immunity in agency adjudication), `1992/91-790` *CSX Transportation v. Easterwood* (`23/646` `m=12` — FRSA preemption), `2018/17-290` *Merck v. Albrecht* (`21/314` `m=9` — FDA preemption).
   - *Mere interpretation or application of a rule / statute:* e.g., `2020/19-547` *U.S. Fish & Wildlife Service v. Sierra Club* (`50/402` `m=12` — FOIA Exemption 5 / ESA consultation procedures), `2022/21-984` *Helix Energy Solutions v. Hewitt* (`29/541` `m=6` — applying `29 C.F.R. § 541.604(b)` salary-basis text), `2023/22-1165` *Macquarie Infrastructure* (`17/240` `m=2`, `17/229` `m=1` — Rule 10b-5(b) private-claim scope), `2014/14-114` *King v. Burwell* (`26/1`, `45/155` `m=1` — cross-referenced in `data/reg_treatment.json` `ca4/2686025` as deciding the statute itself instead of deferring), `2021/20-1312` *Becerra v. Empire Health* (`42/412`, `42/409` `m=1` — cross-referenced in `ca6/856353` as upholding a statutory reading).
   - *Constitutional or statutory invalidation (not independent rule validity):* e.g., `2021/21-12` *FEC v. Ted Cruz for Senate* (`11/110` `m=5`, `11/116` `m=5` `[]` — invalidates statutory `52 U.S.C. § 30116(j)` under the First Amendment), `2023/22-859` *SEC v. Jarkesy* (`17/201` `m=5`, `17/240` `m=4` `[]` — Seventh Amendment right to jury trial).
   - *Dissent-only or passing citations:* because `bycase` drops `opinion_bit`, even `m=1` or multi-mention hits can sit in dissents or background (e.g., `2023/22-451` *Loper Bright* has only `38/3` `m=1` in `bycase`, not the NMFS rule itself).
2. **How to distinguish mere interpretation from a validity ruling during primary-source review:** Require an express majority holding addressing whether the agency **had statutory/constitutional authority to promulgate** the regulation, whether the rule **conflicts with the statute / is arbitrary and capricious / is ultra vires**, or whether the rule itself **is valid / invalid / vacated / set aside / upheld** — matching `scripts/reg_treatment.py`'s requirement of a verbatim holding sentence from the Court's opinion (not party arguments, background descriptions, or construction of what an unchallenged rule requires).
3. **How to handle superseded or renumbered rules:** Watch for `sections == []` in `bycase`, older decision dates (`1970s–1990s`), or post-decision amendments (e.g., `8/3` -> `8/1003`, `45/233` AFDC, `20/404` & `20/422` in *Zebley*, post-*Sackett* WOTUS). Because `scripts/reg_treatment.py build` fails if any listed `sections` are absent from today's CFR (`statutes.lexconstitutio.com/cfr/part/<t>/<p>.js`), primary-source review must check current CFR text: if a section still exists, list it; if the rule was repealed or renumbered, follow existing `data/reg_treatment.json` practice (`sections: []` with `"Former § ..."` in `"note"`, provided the part itself still exists in today's CFR).
4. **Exclusion of emergency stays / injunctions pending appeal (`PLANS/admin-law-search.md`):** `PLANS/admin-law-search.md` explicitly excludes *"stays and injunctions pending appeal"* from `data/reg_treatment.json`. Accordingly, `2021/21a240` (*Biden v. Missouri*), `2021/21a244` (*NFIB v. OSHA*), and `2024/24a884` (*Trump v. CASA Inc.*) are flagged `stay_or_emergency_application_exclusion` and omitted from the merits priority list unless `PLANS/admin-law-search.md` rules change.

---

## 6. Short Prioritized Reading List (Distinct R2 Opinions; No Outcomes Assigned)

Recommended primary-source reading order for R2 inspection (excluding the `5` existing `sc` entries, the local `763` / `2006/05-915`, consolidated companion duplicates, and emergency stay dockets; **no outcomes assigned**):

| # | Case ID | Citation | Date | Case | CFR Part(s) & Sections | Local Evidence & Uncertainty Notes |
|---:|---|---|---|---|---|---|
| 1 | `1994/93-1128` | `513 U.S. 115` | `1994-12-12` | *Brown v. Gardner* | `38/3` (`m=4`, `['3.310', '3.358']`) | `tg=['admin']`; `q` asks whether `38 C.F.R. § 3.358(c)(3)` is consistent with `38 U.S.C. § 1151`; `data/reg_treatment.json` (`cafc/653737`) notes SC affirmance. Verify exact SC quote & current `3.358` in `38/3`. |
| 2 | `2019/19-431` | `140 S. Ct. 2367` | `2020-07-08` | *Little Sisters of the Poor v. Pennsylvania* | `45/147` (`m=9`, `['147.131', '147.132', '147.133', '147.140']`), `29/2590` (`m=1`, `['2590.715-1251']`) | `tg=['religion', 'admin']`; `q`/`ds` directly address whether federal agencies lawfully promulgated religious-exemption rules; verify exact ACA/APA holding & verbatim quote on `45/147` vs `29/2590` / `26/54`. |
| 3 | `1998/97-2044` | `526 U.S. 380` | `1999-04-21` | *United States v. Haggar Apparel Co.* | `19/10` (`m=6`, `['10.11', '10.16']`) | `tg=['admin']`; `q` asks whether Customs Service permapressing regulation is entitled to judicial deference. Verify whether validity/deference holding rests on `19 C.F.R. § 10.16(c)` and current CFR text. |
| 4 | `2013/12-1146` | `573 U.S. 302` | `2014-06-23` | *Utility Air Regulatory Group v. EPA* | `40/51` (`m=5`, `['51.165', '51.166']`), `40/52` (`m=2`, `['52.21']`), `40/60` (`m=2`), `40/50` (`[]`), `40/70`, `40/71`, `40/64`, `40/19` | `tg=['admin']`; `q`/`ds` directly address EPA's Tailoring Rule / PSD & Title V authority (mixed holdings across two parts of the rule!). Verify exact quotes per CFR part (`51.166`/`52.21`/`70.2`/`71.2`) and check `40/50` (`[]`) & `40/71`/`40/19` (no `auth` entry). |
| 5 | `2001/00-1072` | `535 U.S. 106` | `2002-03-19` | *Edelman v. Lynchburg College* | `29/1601` (`m=4`, `['1601.12']`) | `tg=['equality', 'admin']`; `q` directly asks whether EEOC relation-back verification regulation (`29 C.F.R. § 1601.12(b)`) is valid. Verify opinion holding vs remand issues. |
| 6 | `2024/23-852` | `145 S. Ct. 857` | `2025-03-26` | *Bondi v. VanDerStok* | `27/478` (`m=17`, `['478.11', '478.12', '478.92']`), `27/479` (`m=1`, `['479.11']`), `28/0` (`m=1`, `['0.130']`) | `q` & `h` directly test facial validity of ATF's 2022 Final Rule (`27 C.F.R. §§ 478.11, 478.12(c)`) under the Gun Control Act (`17` mentions). Verify exact verbatim sentence and whether `479.11` is ancillary. |
| 7 | `1989/88-1377` | `493 U.S. 521` | `1990-02-20` | *Sullivan v. Zebley* | `20/416` (`m=10`, `['416.905', '416.906', '416.920', ..., '416.924', ...]`), `20/404` (`m=7`, `[]`), `20/422` (`m=1`, `[]`) | `data/reg_treatment.json` (`ca3/8971967`) notes SC affirmance on childhood disability listings (`416.924`); `20/404` and `20/422` have `sections=[]` (likely comparative/renumbered sections). Verify exact SC holding & post-1990 rule changes. |
| 8 | `2001/00-511` | `535 U.S. 467` | `2002-05-13` | *Verizon Communications, Inc. v. FCC* | `47/51` (`m=22`, `['51.315', '51.319', '51.505', '51.511', '51.809']`) | Spotlight #2 (`admin`, `q` on 1996 Act rulemaking authority, `22` mentions). Verify separate holdings across TELRIC vs UNE combination sections. |
| 9 | `2002/01-1209` | `537 U.S. 437` | `2003-03-04` | *Boeing Company v. United States* | `26/1` (`m=23`, `['1.861-17', '1.861-8', '1.994-1']`) | Spotlight #3 (`admin`, `23` mentions, `broad_tax_part_26_1`). Verify whether Court expressly passed on regulation validity/deference vs mere tax-accounting application, and check superseded `1.861-8` vs `1.861-17`. |
| 10 | `2015/14-840` | `577 U.S. 260` | `2016-01-25` | *FERC v. Electric Power Supply Ass'n* | `18/35` (`m=6`, `['35.28', '35.3']`), `14/399` (`m=1`, `['399.88']`) | `q` & `ds` directly test FERC statutory authority over wholesale demand-response rules and arbitrary-and-capricious review (`18 C.F.R. § 35.28(g)(1)(v)`). Note `14/399` is likely an unrelated citation. |
| 11 | `1982/81-1983` | `461 U.S. 458` | `1983-05-16` | *Heckler v. Campbell* | `20/404` (`m=20`, `['404.1520', '404.1563', '404.1567', '404.944']`) | Spotlight #1 (`20` mentions, no `scotus.js` summary). Verify medical-vocational guidelines ("grids", Part 404 Subpart P Appendix 2) validity holding and section pins. |
| 12 | `1998/97-826` | `525 U.S. 366` | `1999-01-25` | *AT&T Corp. v. Iowa Utilities Board* | `47/51` (`m=8`, `['51.303', '51.315', '51.319', '51.405', '51.503', '51.505', '51.809']`) | `q` tests FCC authority under the 1996 Act (`47/51`, same part as *Verizon v. FCC*); primary-source read needed to separate upheld pricing/unbundling rules from invalidated `51.319` standard. |
| 13 | `2005/04-623` | `546 U.S. 243` | `2006-01-17` | *Gonzales v. Oregon* | `21/1306` (`m=8`, `['1306.04']`) | `q`/`ds` test whether the CSA authorized the Attorney General's interpretive rule/application under `21 C.F.R. § 1306.04(a)`; distinguish interpretive rule vs validity of `1306.04` itself! |
| 14 | `1984/83-1013` | `470 U.S. 116` | `1985-02-27` | *Chemical Mfrs. Ass'n v. NRDC* | `40/403` (`m=12`, `['403.13']`), `40/415` (`m=2`, 12-cap), `40/125` (`m=1`, `['125.30']`) | No `scotus.js` summary; `12` mentions of `40/403` (`403.13` FDF variances) + `section_cap_12` on `40/415`. Verify CWA FDF-variance regulation validity holding on R2. |
| 15 | `2013/12-930` | `573 U.S. 41` | `2014-06-09` | *Scialabba v. Cuellar De Osorio* | `8/204` (`m=17`, `['204.1', '204.2', '204.5']`), `22/42` (`m=5`), `22/40` (`m=4`), `8/245` (`m=1`) | `ds` notes BIA reading of INA; `17` mentions on `8/204` — check R2 opinion to distinguish BIA adjudication deference from a codified CFR rule-validity holding. |
| 16 | `2022/21-454` | `598 U.S. 651` | `2023-05-25` | *Sackett v. EPA* *(boundary/caution check)* | `40/230` (`m=9`), `33/328` (`m=4`, no `auth`), `33/320` (`m=3`), `33/331`, `33/209` (`[]`), `40/19`, `40/120`, `40/125` | Spotlight #4 (`admin`, `possible_statutory_or_rule_interpretation_cue`, `partial_empty_sections`). Verify whether Court directly invalidated a CFR rule or only construed `33 U.S.C. § 1362(7)` prior to post-*Sackett* WOTUS rule amendments. |

*(Additional lower-density `scotus.js` validity candidates worth checking in a subsequent pass on R2: `2021/20-1530` *West Virginia v. EPA* (`40/60`, `m=2`), `2014/13-1041` *Perez v. Mortgage Bankers Ass'n* (`29/541`, `m=2`), `1980/79-824` *FCC v. WNCN Listeners Guild* (`47/0`, `m=2`), and `1976/75-1181` *Batterton v. Francis* (`45/233`, `m=6`, `sections=[]` superseded AFDC rule).)*

---

## 7. Verification & Remaining Steps (for PC / Networked Session)

- **Ran offline checks (post-hardening):**
  - `python3 -m unittest -v tests.test_reg_review_list tests.test_reg_treatment tests.test_scripts` (`12` OK, including synthetic *Simon*/*Salinas* conflicting-PDF, shared-PDF missing/differing-citation, placeholder-citation, and `section_prefix_mismatch` raw-retention tests plus local inventory verification).
  - `python3 scripts/check_reg_review_list.py --limit 20` (rerun counts unchanged: `544` SC `bycase` keys, `486` R2, `5` existing `sc`, `481` unreviewed R2 IDs, `3` verified consolidated groups, `0` consolidation conflicts, `478` distinct unreviewed R2 opinions, `779` refs, `0` section prefix mismatches).
  - `node tests/admin-search.cjs` (`ok; 140 rulings on regulations`).
- **Deferred (blocked offline / out of scope for this task):**
  - Fetching Supreme Court opinion `.js` shards from `opinions.lexconstitutio.com/scotus/op/` or running `scripts/reg_treatment.py find` / `build` against live R2 and `statutes.lexconstitutio.com/cfr/part/...`.
  - Hand-reading each candidate opinion on R2, verifying exact verbatim quotation strings and current CFR section existence via `scripts/reg_treatment.py build`, and adding verified entries to `data/reg_treatment.json`.
