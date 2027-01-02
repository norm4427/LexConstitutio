# Supreme Court Regulatory-Treatment Proof Pass (First Five Leads from Reading List)

- **Branch:** `antigravity/sc-reg-proof`
- **Scope / Owned File:** `PLANS/antigravity-sc-reg-proof.md` only (no edits to `ops/Storyboard.txt`, `data/`, `docs/`, or `scripts/`; no R2 downloads).
- **Source Basis:** Local repository files (`docs/data/scotus.js`, `docs/data/op-index.js`, `docs/data/cfr/bycase/*.json`, `docs/data/cfr/t*.json`, `data/reg_treatment.json`, `scripts/reg_treatment.py`, `PLANS/admin-law-search.md`), official Supreme Court PDFs/dockets (`supremecourt.gov`), official GPO U.S. Reports bound-volume Index / context pages (`govinfo.gov`), Federal Register notices (`federalregister.gov` / `govinfo.gov`), eCFR (`ecfr.gov`), and official agency pages (`eeoc.gov`, `rulings.cbp.gov`). Unofficial case-law mirrors (Justia, FindLaw, Cornell LII, etc.) are **not** used as proof of Supreme Court holdings.

---

## 1. Environment Access Stops & Epistemic Rules

This audit enforces the project's no-inferred-outcome standard and documents where official primary opinion access stopped in this environment:

1. **R2 Opinion Store (`opinions.lexconstitutio.com`) & Live CFR Server (`statutes.lexconstitutio.com`):** Blocked by VM DNS (`Temporary failure in name resolution`) and out of scope for downloads. All 5 cases have `None` in `docs/data/op-index.js`, so their full opinion `.js` shards live on R2 rather than locally in `docs/data/op/`.
2. **Library of Congress U.S. Reports PDFs (`tile.loc.gov`):** Blocked by VM DNS, unavailable via browser fetch, and unindexed for these individual PDF paths in search results (`1994/93-1128`, `1998/97-2044`, `2013/12-1146`, `2001/00-1072`).
3. **Supreme Court Bound-Volume PDFs (`supremecourt.gov/opinions/boundvolumes/{513bv,526bv,535bv,573BV}.pdf`):** Accessible only in frontmatter/Tables of Cases before response truncation, well short of the opinion bodies at pp. 115, 380, 106, and 302.
4. **Exception — Official Slip Opinion Read Directly:** *Little Sisters of the Poor Saints Peter and Paul Home v. Pennsylvania* (`2019/19-431`) is a recent slip opinion hosted directly at `https://www.supremecourt.gov/opinions/19pdf/19-431_5i36.pdf` and was read directly from Syllabus pp. 1–4 through majority opinion p. 18 (truncated before pp. 19–26 and separate opinions).
5. **Consequence for Verbatim Quotes & Pinpoints:** Where the full majority opinion could not be read from an official U.S. Reports or Court PDF, this report records **only** what official secondary-gov/index sources (`govinfo.gov` U.S. Reports Index, Federal Register preambles, `eeoc.gov`, `supremecourt.gov` slip opinion / later orders) establish verbatim, and marks exact U.S. Reports opinion pinpoints and verbatim `data/reg_treatment.json` quote candidates as **Unverified / Blocked on Official PDF Access**. Nothing is inferred or filled from memory.

---

## 2. Summary Matrix (Leads #1–#5)

| # | Site ID (`scotus.js`) | Citation & Date | Rule & Historical Subsection | Official Primary Opinion Access | Verification Status & Preliminary Fit (`reg_treatment.json` / `admin-law-search.md`) |
|---|---|---|---|---|---|
| 1 | `1994/93-1128` | `513 U.S. 115` (`1994-12-12`) | `38 C.F.R. § 3.358(c)(3)` (pre-1995 fault-or-accident text) | `tile.loc.gov` blocked; `513bv.pdf` truncated; GPO `USREPORTS-513-BackMatter-3.pdf` index + VA `61 FR 25787` / `69 FR 46426` verified | **Index/FR-verified; SC opinion PDF blocked.** Strongest SC candidate (`v` vs `p`? In `cafc/653737` predecessor it is coded `p` = partly invalid, `§ 3.358(c)(3)` invalidated while rest of `3.358` stood). Note later `Pub. L. 104-204` (`1996`) & `38 C.F.R. §§ 3.358, 3.361`. Needs SC R2/`tile.loc.gov` verbatim quote before adding. |
| 2 | `2019/19-431` | `591 U.S. 657` / `140 S. Ct. 2367` (`2020-07-08`) | `45 C.F.R. §§ 147.131, 147.132, 147.133` (and tri-agency `26 C.F.R. § 54.9815-2713A`, `29 C.F.R. § 2590.715-2713A`) | **Slip opinion read directly** (`19-431_5i36.pdf` Syllabus pp. 1–4, Maj. op. pp. 1–18; pp. 19–26 truncated) + `83 FR 57536/57592`, `88 FR 7236` | **Partially verified directly from slip op.** Held Departments had statutory authority (`42 U.S.C. § 300gg-13(a)(4)`) & complied with APA § 553 procedure, reversing **nationwide preliminary injunction**; left **arbitrary-and-capricious** claims undecided for remand. Screen against `admin-law-search.md` ("preliminary injunction" posture caveat) before adding. |
| 3 | `1998/97-2044` | `526 U.S. 380` (`1999-04-21`) | `19 C.F.R. § 10.16(c)` / `§ 10.16(c)(3)` (permapressing; `bycase`: `19/10 ['10.11', '10.16']`) | `tile.loc.gov` blocked; `526bv.pdf` truncated; `govinfo.gov` context page verified; current `eCFR § 10.16` verified | **Blocked on official opinion PDF.** Do **not** infer holding scope: `scotus.js` asks whether the Customs regulation is entitled to judicial deference, and `19 C.F.R. § 10.16(c)(3)` still lists `permapressing` today. Must verify whether `526 U.S. 380` actually ruled on validity vs remand deference standard (`Mead` / *Loper Bright* caveat). |
| 4 | `2013/12-1146` | `573 U.S. 302` (`2014-06-23`) | `40 C.F.R. §§ 51.166, 52.21, 70.2, 71.2` (plus removed `51.166(b)(48)(v), 52.21(b)(49)(v), 52.22, 70.12, 71.13`) | `tile.loc.gov` blocked; `573BV.pdf` truncated; GPO `USREPORTS-573-BackMatter-3.pdf` index + `80 FR 50199` & `81 FR 68110` verified | **Index/FR-verified; SC opinion PDF blocked.** Split outcome: (a) EPA lacked authority to trigger PSD/Title V permits solely on GHGs (vacated on remand, removed in `80 FR 50199`); (b) BACT for GHG at "anyway sources" generally permissible under *Chevron* (`75,000 tpy` *de minimis* justification flagged in `81 FR 68110`). Watch `sections` vs removed CFR provisions & *Loper Bright*/*West Virginia*. |
| 5 | `2001/00-1072` | `535 U.S. 106` (`2002-03-19`) | `29 C.F.R. § 1601.12(b)` (EEOC relation-back verification rule) | `tile.loc.gov` blocked; `535bv.pdf` truncated; EEOC summary + later SCOTUS briefs + `eCFR § 1601.12` verified | **Agency/docket-verified; SC opinion PDF blocked.** EEOC official summary confirms Court held `29 C.F.R. § 1601.12(b)` **valid** (`"u"` candidate); `§ 1601.12(b)` remains in eCFR verbatim (`85 FR 65214` left `(b)` unchanged). Needs R2/`tile.loc.gov` read to verify verbatim holding quote, deference vs independent reading, and remand boundaries. |

---

## 3. Case-by-Case Proof Records

### Case 1: *Brown v. Gardner* (`1994/93-1128`)

- **Site ID & Local Metadata (`docs/data/scotus.js`, `op-index.js`, `cfr/bycase/92.json`, `cfr/t38.json`):**
  - **Case ID:** `1994/93-1128` (`d: "93-1128"`, `cit: "513 U.S. 115"`, `dec: "1994-12-12"`, `tg: ["admin"]`)
  - **OP Index:** `None` (R2-only)
  - **`bycase` refs:** `[['38', '3', 4, ['3.310', '3.358']]]`; `t38.json` maps `38/3` to `PART 3—ADJUDICATION`. (Note: `3.310` is secondary service connection and was not the challenged provision.)
  - **`scotus.js` (`q` / `ds` / `h`):** `q` asks whether VA regulation `38 CFR 3.358(c)(3)`, restricting disability compensation to injuries caused by accidents or negligence during surgery, is consistent with `38 U.S.C. 1151`; `ds` and `h` are `null`.

- **Rule & Historical Subsection:**
  - **Target provision:** Former **`38 C.F.R. § 3.358(c)(3)`**, which barred `38 U.S.C. § 1151` disability/death compensation for adverse results of VA medical/surgical treatment unless VA was at fault or an accident occurred (`61 FR 25787`).
  - **Post-ruling regulatory & statutory history:**
    1. VA published an interim rule on March 16, 1995 (`60 FR 14222`, `14223`) and a final rule on May 23, 1996 (`61 FR 25787`, FR Doc. `96-12924`) deleting the fault-or-accident requirement from `38 C.F.R. § 3.358(c)(3)` (effective retroactively to November 25, 1991, the Court of Veterans Appeals invalidation date) and replacing `(c)(3)` with an exclusion only for *"necessary consequences of medical or surgical treatment or examination properly administered with the express or implied consent of the veteran"*.
    2. Congress then enacted section 422(a) of Pub. L. 104-204, 110 Stat. 2874, 2926 (1996), amending `38 U.S.C. § 1151` for claims received on or after October 1, 1997, to require VA fault or *"an event not reasonably foreseeable"* (`69 FR 46426`, Aug. 3, 2004, `04-17597`).
    3. Current eCFR (`38 C.F.R. § 3.358(a)`) restricts `§ 3.358` to *"claims received by VA before October 1, 1997,"* directing claims received on or after October 1, 1997 to `38 C.F.R. § 3.361`.

- **Official Opinion Link(s), Pinpoint & Access Status:**
  - Repo `pdf`: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep513/usrep513115/usrep513115.pdf` — **Access stop** (VM DNS blocked; refused/unindexed via browse/search).
  - Bound-volume PDF `https://www.supremecourt.gov/opinions/boundvolumes/513bv.pdf` — **Truncated** in frontmatter before p. 115.
  - **Official GPO U.S. Reports Index (`USREPORTS-513-BackMatter-3.pdf`):** `https://www.govinfo.gov/content/pkg/USREPORTS-513/pdf/USREPORTS-513-BackMatter-3.pdf` (verified verbatim via search): *"Title 38 CFR §3.358(c)(3), which requires certain veterans' benefits claimants to prove that disability resulted from negligent VA treatment or an accident during treatment, is not consistent with plain language of controlling statute, 38 U. S. C. §1151. Brown v. Gardner, p. 115."*
  - **Official VA Final Rule (`61 FR 25787`):** `https://www.govinfo.gov/content/pkg/FR-1996-05-23/html/96-12924.htm` and **`69 FR 46426`:** `https://www.federalregister.gov/documents/2004/08/03/04-17597/additional-disability-or-death-due-to-hospital-care-medical-or-surgical-treatment-examination`.
  - **Unverified pinpoints:** Internal U.S. Reports page pinpoints within `513 U.S. 115` and an exact verbatim majority-opinion quote string for `scripts/reg_treatment.py` remain unverified pending R2 / `tile.loc.gov` access.

- **Exact Scope of Holding & Later-History Caveats:**
  - **Verified scope (from official U.S. Reports Index & `61 FR 25787`):** Unanimously affirming the Federal Circuit, the Court held former `38 C.F.R. § 3.358(c)(3)` invalid as inconsistent with the plain language of `38 U.S.C. § 1151` because the statute imposed no VA-fault or accident requirement (while leaving undisturbed compensation exclusions for a disease's natural progression or necessary consequences of consented-to treatment, and leaving VA free to restrict `§ 3.358`'s other subsections).
  - **Later-history caveats:**
    1. Post-*Gardner* `38 C.F.R. § 3.358(c)(3)` was rewritten in `60 FR 14222` / `61 FR 25787` (removing the invalidated fault-or-accident rule).
    2. `Pub. L. 104-204` § 422(a) (`1996`) prospectively superseded *Gardner*'s no-fault statutory regime for claims received on or after Oct. 1, 1997 (`69 FR 46426`; `38 C.F.R. § 3.361`), though `§ 3.358` remains codified for pre-Oct. 1, 1997 claims.

- **Validity vs. Interpretation, Application, Stays, or Dicta:**
  - **Direct regulation validity ruling:** Yes — the holding directly struck down the fault-or-accident requirement in former `38 C.F.R. § 3.358(c)(3)` as contrary to `38 U.S.C. § 1151` (`61 FR 25787`; `USREPORTS-513-BackMatter-3.pdf`).
  - **Subsidiary / non-validity elements to separate when reading full text:** Any discussion of the pro-veteran canon resolving interpretive doubt in the veteran's favor (referenced in later Supreme Court filings, e.g., `22-360` / `23-178` briefs) is supporting statutory-construction reasoning; the dispositive holding did not rest on ambiguity-level deference because the statute's plain text foreclosed VA's rule.

- **Comparison with `data/reg_treatment.json` and `PLANS/admin-law-search.md`:**
  - `data/reg_treatment.json` currently has **no** `sc` entry for `1994/93-1128`, but already contains `RT[23]`:
    - `cafc/653737`, *Gardner v. Brown*, `5 F.3d 1456` (`1993-09-13`), `title: "38"`, `part: "3"`, `sections: ["3.358"]`, `outcome: "p"`, `quote: "We hold that 38 C.F.R. § 3.358(c)(3) is therefore invalid"`, `note: "Paragraph (c)(3)."`, `later: "Affirmed by the Supreme Court in Brown v. Gardner, 513 U.S. 115 (1994)."`.
  - Under `PLANS/admin-law-search.md`, adding `1994/93-1128` as a `sc` entry requires deciding whether to pair or supersede `cafc/653737` (compare *King v. Burwell* `RT[129]` and *AFL-CIO v. Marshall* `RT[132]`, where the repo currently retains the circuit decision with SC affirmance in `later`). If `1994/93-1128` is added, `sections: ["3.358"]` passes `scripts/reg_treatment.py`'s current-CFR check because `38 C.F.R. § 3.358` still exists in eCFR, and `later` **must** document both the `1995/1996` rewrite (`60 FR 14222`, `61 FR 25787`) and Congress's `Pub. L. 104-204` (`1996`) prospective supersession (`38 C.F.R. § 3.361`). Outcome check (`"p"` vs `"v"`): only `§ 3.358(c)(3)` (the fault/accident clause) was invalidated; confirm in full opinion whether to code `"p"` matching `cafc/653737`.

- **Next Verification Steps (R2 / Networked Session):**
  - Read `1994/93-1128` on R2 (or `tile.loc.gov`) to extract an exact verbatim holding sentence from the majority opinion (`plain()`-compatible) and record exact `513 U.S. at ___` pinpoints.

---

### Case 2: *Little Sisters of the Poor Saints Peter and Paul Home v. Pennsylvania* (`2019/19-431`)

- **Site ID & Local Metadata (`docs/data/scotus.js`, `op-index.js`, `cfr/bycase/dd.json`, `cfr/t45.json`, `cfr/t29.json`, `cfr/t26.json`):**
  - **Case ID:** `2019/19-431` (`d: "19-431"`, `cit: "140 S. Ct. 2367"`, `citUS: "591 U.S. 657"`, `dec: "2020-07-08"`, `tg: ["religion", "admin"]`; consolidated with `19-454`, *Trump v. Pennsylvania*)
  - **OP Index:** `None` (R2-only)
  - **`bycase` refs:** `[['45', '147', 9, ['147.131', '147.132', '147.133', '147.140']], ['29', '2590', 1, ['2590.715-1251']]]`
  - **CFR parts in local outlines:** `45/147` (`PART 147—HEALTH INSURANCE REFORM REQUIREMENTS FOR THE GROUP AND INDIVIDUAL HEALTH INSURANCE MARKETS`), `29/2590` (`PART 2590—RULES AND REGULATIONS FOR GROUP HEALTH PLANS`), `26/54` (`PART 54—PENSION EXCISE TAXES`). Notice `bycase` does **not** record `29/2590`'s accommodation rule (`§ 2590.715-2713A`) or `26/54` (`§ 54.9815-2713A`)—only `§ 2590.715-1251` (grandfathered plans cited in slip op. p. 3 n.2) and `45/147` (`§ 147.140` is likewise the grandfathered-plans background rule, **not** an exemption rule challenged here).

- **Rule & Historical Subsection:**
  - **Rules directly at issue:**
    1. **Religious Exemptions & Accommodations Final Rule (`83 FR 57536`, Nov. 15, 2018, effective Jan. 14, 2019; `2018-24512`):** Finalized expanded religious exemptions in **`45 C.F.R. § 147.132`** (covering churches/integrated auxiliaries, nonprofits, closely held and non-closely-held for-profit entities, other non-governmental employers, plans established by exempt sponsors, non-governmental higher-education institutions for student coverage, health insurance issuers where applicable, and willing-plan/issuer objecting individuals) and modified the optional accommodation in **`45 C.F.R. § 147.131`** (with parallel tri-agency amendments in `26 C.F.R. §§ 54.9815-2713, 54.9815-2713A` and `29 C.F.R. §§ 2590.715-2713, 2590.715-2713A`).
    2. **Moral Exemptions & Accommodations Final Rule (`83 FR 57592`, Nov. 15, 2018, effective Jan. 14, 2019; `2018-24514`):** Created moral exemptions in **`45 C.F.R. § 147.133`** (for non-governmental nonprofits, for-profit entities without publicly traded ownership interests, non-governmental institutions of higher education, certain issuers, and objecting individuals) and cross-referenced optional accommodation access in **`45 C.F.R. § 147.131`** (and parallel `26 C.F.R.` / `29 C.F.R.` provisions).
  - *Note from slip op. p. 11:* *"While that appeal was pending, the Departments issued rules finalizing the 2017 IFRs. See 83 Fed. Reg. 57536 (2018); 83 Fed. Reg. 57592, codified at 45 CFR pt. 147 (2018)."*

- **Official Opinion Link(s), Pinpoint & Access Status:**
  - **Directly verified official Court PDFs:**
    - Official slip opinion (`19-431_5i36.pdf`): `https://www.supremecourt.gov/opinions/19pdf/19-431_5i36.pdf` — **Directly read** Syllabus pp. 1–4 and Majority Opinion pp. 1–18 (output truncated at p. 18; pp. 19–26 of Majority Opinion and Alito/Kagan/Ginsburg separate opinions truncated).
    - Repo `pdf`: `https://www.supremecourt.gov/opinions/preliminaryprint/591US2PP_web.pdf#page=216` (`591 U.S. 657`).
  - **Directly verified key pinpoints & verbatim quotes (`19-431_5i36.pdf`):**
    - Majority op. p. 2: *"We hold that the Departments had the authority to provide exemptions from the regulatory contraceptive requirements for employers with religious and conscientious objections. We accordingly reverse the Third Circuit's judgment and remand with instructions to dissolve the nationwide preliminary injunction."*
    - Majority op. p. 16: *"Under a plain reading of the statute, then, we conclude that the ACA gives HRSA broad discretion to define preventive care and screenings and to create the religious and moral exemptions."*
    - Syllabus pp. 2–3 (reporting Majority op. pp. 14–26, pending full read of pp. 19–26 on R2): Part II-A (pp. 14–18) upholds statutory authority under `42 U.S.C. § 300gg-13(a)(4)`; Part II-B (pp. 19–22) holds consideration of RFRA was proper (without deciding whether RFRA compelled the exemptions); Part II-C/III (pp. 22–26) holds the final rules free from APA § 553 notice-and-comment and "open-mindedness" procedural defects (including no `"prejudicial error"` under `5 U.S.C. § 706`).

- **Exact Scope of Holding & Later-History Caveats:**
  - **Scope of holding:**
    1. *Statutory authority:* `42 U.S.C. § 300gg-13(a)(4)` ("as provided for in comprehensive guidelines supported by [HRSA]") grants HRSA sweeping discretion both to define women's preventive care and to create the 2018 religious (`45 C.F.R. § 147.132`) and moral (`45 C.F.R. § 147.133`) exemptions; and considering RFRA (`42 U.S.C. § 2000bb et seq.`) was permissible (indeed, ignoring it would risk arbitrary-and-capricious error).
    2. *APA procedure:* Post-promulgation comment on the 2017 IFRs satisfied `5 U.S.C. § 553` notice-and-comment requirements for the 2018 Final Rules (or involved no prejudicial error under `5 U.S.C. § 706`), and the APA contains no "open-mindedness" doctrine disqualifying final rules closely resembling prior IFRs.
    3. *Disposition:* Reversed the Third Circuit and remanded with instructions to **dissolve the nationwide preliminary injunction**.
  - **What the Court did NOT decide:**
    - Did **not** decide whether RFRA independently *compelled* the religious exemption (Syllabus p. 3).
    - Did **not** decide the States' **arbitrary-and-capricious** claims under `5 U.S.C. § 706(2)(A)` (expressly remanded; confirmed in `88 FR 7236`, at 7240: *"the Court did not decide whether the rules violated the APA's arbitrary-and-capricious standard"* and *"remanded the Little Sisters cases to the U.S. Courts of Appeals for the Third and Ninth Circuits ... to consider whether the November 2018 final rules adequately considered women's health and access to contraceptives or were arbitrary and capricious"*).
    - Did **not** entertain any nondelegation challenge (`"No party has pressed a constitutional challenge to the breadth of the delegation"`, Maj. op. p. 18).
  - **Later-history caveats (from `88 FR 7236`, Feb. 2, 2023, `2023-01981`, and eCFR):**
    - On remand/in parallel suits, `California v. Becerra` and `Pennsylvania v. Biden` were stayed and `Massachusetts v. HHS` was held in abeyance while the Departments pursued new rulemaking (`88 FR 7240`).
    - On Feb. 2, 2023, the tri-agencies issued an NPRM (`88 FR 7236`, `2023-01981`) proposing to **rescind the moral exemption rule (`45 C.F.R. § 147.133`)** and create an "individual contraceptive arrangement," while retaining the religious exemption (`45 C.F.R. § 147.132`).
    - As of current eCFR (`45 C.F.R. §§ 147.131, 147.132, 147.133`), all three sections remain codified with the November 15, 2018 (`83 FR 57536, 57592`) text intact.

- **Validity vs. Interpretation, Application, Stays, or Dicta:**
  - **Procedural posture vs substantive holdings:** *Little Sisters* reached the Court on review of a **preliminary nationwide injunction**, which `PLANS/admin-law-search.md` cautions to separate carefully (*"Leave out: ... stays and injunctions pending appeal"*). However, unlike a summary shadow-docket stay order, the Court issued a full merits decision resolving two legal validity questions (statutory authority under the ACA and procedural compliance with APA § 553), while leaving **undecided** APA arbitrary-and-capricious substantive review.
  - Separate also the Court's standing footnote rejecting the Third Circuit's inquiry into the Little Sisters' independent intervenor standing (Maj. op. p. 13 n.6), which is purely jurisdictional/remedial procedure rather than rule validity.

- **Comparison with `data/reg_treatment.json` and `PLANS/admin-law-search.md`:**
  - Not currently in `data/reg_treatment.json`.
  - Under `PLANS/admin-law-search.md`, two curation caveats govern whether/how to include it:
    1. **Scope/Outcome:** If included for upholding the rules against the ACA ultra vires and APA § 553 procedural challenges (`outcome: "u"`), the `note` and `later` fields **must** explicitly state that the Court reviewed a preliminary injunction, left APA arbitrary-and-capricious review open on remand (`88 FR 7240`), and that `88 FR 7236` (`2023`) later proposed rescinding `§ 147.133` while leaving litigation stayed. (Compare `RT[128]`/`RT[130]`/`RT[132]` in `data/reg_treatment.json`, which similarly note narrow/facial holdings or remaining unreached issues in `note` and post-opinion rule changes in `later`.)
    2. **Section pins:** Target `sections` in `45/147` should be `["147.131", "147.132", "147.133"]` — **excluding** `147.140` (grandfathered plans, cited only as statutory/regulatory backdrop). Any parallel `29/2590` (`2590.715-2713A`) or `26/54` (`54.9815-2713A`) entry should only be added if confirmed directly in the opinion text (`19-431_5i36.pdf` pp. 1–18 cite `45 CFR pt. 147` at p. 11 and `29 CFR § 2590.715-1251` at p. 3 n.2).

- **Next Verification Steps (R2 / Networked Session):**
  - Read pp. 19–26 of `19-431` (or `591 U.S. 657` preliminary print / R2 shard) to verify exact majority opinion language on RFRA (Part II-B) and APA § 553 (Part II-C), confirm whether any quote explicitly names `45 CFR 147` vs `29/2590` or `26/54`, and decide per `admin-law-search.md` whether preliminary-injunction partial holdings (`statutory + § 553` upheld, `arbitrary & capricious` remanded) meet the inclusion bar.

---

### Case 3: *United States v. Haggar Apparel Co.* (`1998/97-2044`)

- **Site ID & Local Metadata (`docs/data/scotus.js`, `op-index.js`, `cfr/bycase/f8.json`, `cfr/t19.json`):**
  - **Case ID:** `1998/97-2044` (`d: "97-2044"`, `cit: "526 U.S. 380"`, `dec: "1999-04-21"`, `tg: ["admin"]`)
  - **OP Index:** `None` (R2-only)
  - **`bycase` refs:** `[['19', '10', 6, ['10.11', '10.16']]]`; `t19.json` maps `19/10` to `PART 10—ARTICLES CONDITIONALLY FREE, SUBJECT TO A REDUCED RATE, ETC.`.
  - **`scotus.js` (`q` / `ds` / `h`):** `q` asks *"Is the United States Customs Service's regulation regarding permapressing entitled to judicial deference?"*; `ds` and `h` are `null`.

- **Rule & Historical Subsection:**
  - **Rule text in current eCFR (`19 C.F.R. § 10.16`):** `https://www.ecfr.gov/current/title-19/chapter-I/part-10/subpart-A/subject-group-ECFR05764d1bdd78da2/section-10.16`:
    - `19 C.F.R. § 10.16(c)(3)` lists *"Chemical treatment of components or assembled articles to impart new characteristics, such as showerproofing, permapressing, sanforizing, dying or bleaching of textiles;"* among examples of operations **not** considered incidental to assembly under HTSUS subheading `9802.00.80` (`19 U.S.C. § 1202`).
    - Source note: `[T.D. 75-230, 40 FR 43023, Sept. 18, 1975, as amended by T.D. 89-1, 53 FR 51248, Dec. 21, 1988; CBP Dec. 08-21, 73 FR 33300, June 12, 2008]`.
    - Note that CBP's June 12, 2008 rule (`73 FR 33300`, `E8-13203` on `govinfo.gov`) deleted a *painting* provision invalidated by the Federal Circuit, while **`§ 10.16(c)(3)`'s `"permapressing"` example remains in the current CFR**.

- **Official Opinion Link(s), Pinpoint & Access Status:**
  - Repo `pdf`: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep526/usrep526380/usrep526380.pdf` — **Access stop** (VM DNS blocked; refused/unindexed via browse/search).
  - Bound-volume PDF `https://www.supremecourt.gov/opinions/boundvolumes/526bv.pdf` — **Truncated** in frontmatter before p. 380.
  - GPO GovInfo context page `https://www.govinfo.gov/app/details/USREPORTS-526/USREPORTS-526-380/context` — **Verified metadata only** (`526 U.S. 380`, April 21, 1999); direct `USREPORTS-526-380.pdf` blocked from browse.
  - Neither a U.S. Reports Index abstract nor an FR/agency summary of the exact holding of `526 U.S. 380` was retrieved in accessible official sources in this environment.
  - **Unverified / Blocked on Official PDF Access:** All internal pinpoints (`526 U.S. at ___`), exact holding wording, and whether the Court ruled directly on the validity of `19 C.F.R. § 10.16(c)(3)` or only held that Customs notice-and-comment regulations are subject to `Chevron` deference review in the Court of International Trade (remanding the application/validity question under `Chevron` Steps 1–2).

- **Exact Scope of Holding & Later-History Caveats:**
  - **Strict no-inferred-outcome hold:** Because the official U.S. Reports opinion (`526 U.S. 380`) could not be read past the access stop, **no holding outcome or quote is recorded here**.
  - **Questions flagged for the networked R2 pass (from `scotus.js`, `PLANS/antigravity-reg-review-list.md`, and `eCFR § 10.16`):**
    1. *Deference applicability vs. substantive validity:* Verify whether *Haggar* only resolved the **threshold standard-of-review question** (whether Customs' `19 C.F.R. § 10.16(c)` notice-and-comment tariff-classification regulations qualify for *Chevron* deference in the CIT despite *de novo* factual/legal review under `28 U.S.C. § 2640(a)(1)`) and **remanded** to the Federal Circuit to determine under *Chevron* whether `§ 10.16(c)(3)` was permissible/valid as applied to oven-baking permapressed trousers — OR whether the Supreme Court itself upheld `§ 10.16(c)(3)`.
    2. *Post-*Loper Bright* (`603 U.S. 369` (2024)) caveat:* Because *Loper Bright* overruled *Chevron*, if *Haggar* held only that Customs regulations receive *Chevron* deference (rather than directly upholding `§ 10.16(c)(3)` on statutory text or upholding a final judgment), *Haggar*'s deference framework holding is superseded by *Loper Bright*, whereas any final validity ruling on `§ 10.16(c)(3)` would need evaluation under *Loper Bright*'s statutory *stare decisis* discussion (requiring verification on R2).
    3. Verify subsequent Federal Circuit remand (`222 F.3d 1337` if indexed on R2/CAFC) to see which court actually upheld or applied `§ 10.16(c)(3)`.

- **Validity vs. Interpretation, Application, Stays, or Dicta:**
  - Cannot yet verify from official PDF whether `1998/97-2044` is a **standard-of-review / deference-framework ruling with a remand** (which would **not** decide validity on its own without the remand ruling) or a direct validity ruling on `19 C.F.R. § 10.16(c)(3)`. Must remain **unassigned** until R2 text is read.

- **Comparison with `data/reg_treatment.json` and `PLANS/admin-law-search.md`:**
  - Not currently in `data/reg_treatment.json` (nor is any *Haggar* CAFC remand entry present).
  - Under `PLANS/admin-law-search.md`, a case that merely remands to apply a deference standard without deciding whether a regulation is lawful or unlawful **should not** be coded `"v"`, `"p"`, or `"u"` without verifying that the opinion actually contains a validity holding. Also exclude `19 C.F.R. § 10.11` (general scope section in `bycase`) if the controversy is solely under `§ 10.16` / `§ 10.16(c)(3)`.

- **Next Verification Steps (R2 / Networked Session):**
  - Read `1998/97-2044` on R2 (`opinions.lexconstitutio.com`) or `tile.loc.gov`: determine whether the Supreme Court itself upheld `19 C.F.R. § 10.16(c)` or remanded the validity/reasonableness question to the Federal Circuit; check whether CAFC on remand is in R2/Federal Register/CIT records.

---

### Case 4: *Utility Air Regulatory Group v. EPA* (`2013/12-1146`)

- **Site ID & Local Metadata (`docs/data/scotus.js`, `op-index.js`, `cfr/bycase/8a.json`, `cfr/t40.json`):**
  - **Case ID:** `2013/12-1146` (`d: "12-1146"`, `cit: "573 U.S. 302"`, `dec: "2014-06-23"`, `tg: ["admin"]`)
  - **OP Index:** `None` (R2-only)
  - **`bycase` refs:** `[['40', '51', 5, ['51.165', '51.166']], ['40', '52', 2, ['52.21']], ['40', '60', 2, ['60.14', '60.2']], ['40', '50', 1, []], ['40', '70', 1, ['70.2']], ['40', '71', 1, ['71.2']], ['40', '64', 1, ['64.1', '64.2']], ['40', '19', 1, ['19.4']]]`.
  - **`scotus.js` (`q` / `ds` / `h`):** `q` asks whether EPA permissibly determined that motor-vehicle GHG regulation triggered stationary-source permitting; `ds` states: *"The Court held, of federal permit programs for large pollution sources (PSD and Title V), that 'EPA exceeded its statutory authority when it interpreted the Clean Air Act to require PSD and Title V permitting for stationary sources based on their greenhouse-gas emissions.'"*; `h` is `null`.

- **Rule & Historical Subsection:**
  - **Tailoring Rule (`75 FR 31514`, June 3, 2010) & related PSD / Title V regulations (verified via `80 FR 50199` and `81 FR 68110`):**
    1. **Invalidated "Step 2" permitting triggers (vacated on remand by D.C. Cir. Apr. 10, 2015 Amended Judgment and removed from CFR on Aug. 19, 2015 by `80 FR 50199`):**
       - **`40 C.F.R. § 51.166(b)(48)(v)`** and **`40 C.F.R. § 52.21(b)(49)(v)`** (Step 2 PSD permitting for sources triggering PSD solely due to GHG emissions);
       - **`40 C.F.R. §§ 52.22, 70.12, 71.13`** (requirements that EPA study/consider further phasing in lower GHG thresholds);
       - Related definitional text in **`40 C.F.R. §§ 51.166, 52.21, 70.2, 71.2`** (`"major stationary source"`, `"major source"`, `"major modification"`, `"subject to regulation"`) insofar as they required PSD or Title V permits solely based on GHGs (`81 FR 68110, 68112`).
    2. **Upheld "Step 1" ("anyway source") BACT provisions (expressly retained in `80 FR 50201–50202` and `81 FR 68112`):**
       - **`40 C.F.R. §§ 51.166(j), 51.166(b)(48)(iv), 52.21(j), 52.21(b)(48)(iv)`** (requiring BACT for GHGs emitted by "anyway sources" already triggering PSD for non-GHG pollutants; note `80 FR 50202` cites `52.21(b)(48)(iv)` while `80 FR 50200, 50203` cite `52.21(b)(49)(v)` for the removed Step 2 subparagraph—verify exact `(b)(48)` vs `(b)(49)` numbering in `52.21` on eCFR/`75 FR 31514` during R2 pass!).
  - **`bycase/8a.json` non-target / noise parts:** `40/50` (`[]`), `40/64` (`64.1`, `64.2`), and `40/19` (`19.4`) are not part of the Tailoring Rule provisions amended/removed in `80 FR 50199` / `81 FR 68110` (and `40/60` relates to NSPS § 111 backdrop, though `81 FR 68112` notes conforming Part 60 edits).

- **Official Opinion Link(s), Pinpoint & Access Status:**
  - Repo `pdf`: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep573/usrep573302/usrep573302.pdf` — **Access stop** (VM DNS blocked; refused/unindexed via browse/search).
  - Bound-volume PDF `https://www.supremecourt.gov/opinions/boundvolumes/573BV.pdf` — **Truncated** in frontmatter before p. 302.
  - **Official GPO U.S. Reports Index (`USREPORTS-573-BackMatter-3.pdf`):** `https://www.govinfo.gov/content/pkg/USREPORTS-573/pdf/USREPORTS-573-BackMatter-3.pdf` (verified verbatim via search): *"Act neither compels nor permits EPA to adopt an interpretation of Act requiring a source to obtain a permit under PSD program or Title V on sole basis of its potential greenhouse-gas emissions; but EPA's decision to require BACT for greenhouse gases emitted by sources otherwise subject to PSD review is, as a general matter, a permissible interpretation of statute under Chevron U. S. A. Inc. v. Natural Resources Defense Council, Inc., 467 U. S. 837. Utility Air Regulatory Group v. EPA, p. 302."*
  - **Official later SCOTUS pinpoint citations observed in `supremecourt.gov` opinions/orders:**
    - `573 U.S. at 315` cited in *Loper Bright* (`22-451_7m58.pdf`);
    - `573 U.S. at 324` cited in *Alabama Ass'n of Realtors* (`20a169_4f15.pdf`, Kavanaugh, J., concurring) & *West Virginia v. EPA* (`20-1530_n758.pdf`);
    - `573 U.S. at 327` cited in *McMahon v. New York* (`24a1203_new_6j37.pdf`, dissent);
    - `134 S. Ct. at 2438 n.3, 2449` cited in EPA `81 FR 68112` on the `75,000 tpy` CO2e BACT threshold not yet being justified on *de minimis* grounds.
  - **Official EPA Federal Register rules:** `80 FR 50199` (`https://www.federalregister.gov/documents/2015/08/19/2015-20501/prevention-of-significant-deterioration-and-title-v-permitting-for-greenhouse-gases-removal-of`) and `81 FR 68110` (`https://www.federalregister.gov/documents/2016/10/03/2016-21475/revisions-to-the-prevention-of-significant-deterioration-psd-and-title-v-greenhouse-gas-ghg`).
  - **Unverified pinpoints:** Full majority-opinion verbatim quotes matching `scripts/reg_treatment.py`'s `plain()` check for *both* halves of the holding (`Step 2` invalidation vs `Step 1` BACT allowance) and the exact voting alignment per part remain unverified pending R2 / `tile.loc.gov` access.

- **Exact Scope of Holding & Later-History Caveats:**
  - **Split holding across two distinct regulatory rules:**
    1. **Invalidated (Step 2 / Tailoring):** The Clean Air Act neither compels nor permits EPA to treat GHGs as a triggering air pollutant requiring a source to obtain a PSD or Title V permit *solely* because of its GHG emissions (and EPA could not rewrite unambiguous statutory `100`/`250 tpy` thresholds via the Tailoring Rule).
    2. **Upheld "as a general matter" (Step 1 / "anyway source" BACT):** Requiring BACT for GHGs emitted by sources *already* subject to PSD review for non-GHG pollutants is, as a general matter, a permissible statutory interpretation under *Chevron* — **except** the Court expressly noted EPA had not justified the `75,000 tpy` CO2e threshold on *de minimis* grounds (`81 FR 68112`, citing `134 S. Ct. at 2438 n.3, 2449`).
  - **Later-history caveats:**
    1. On April 10, 2015, the D.C. Circuit's Amended Judgment in *Coalition for Responsible Regulation v. EPA* vacated Step 2 PSD/Title V rules; on August 19, 2015 (`80 FR 50199`), EPA ministerially removed `40 C.F.R. §§ 51.166(b)(48)(v), 52.21(b)(49)(v), 52.22, 70.12, 71.13`.
    2. On October 3, 2016 (`81 FR 68110`), EPA proposed further revisions to `40 C.F.R. §§ 51.166, 52.21, 70.2, 71.2` and a `75,000 tpy` CO2e SER, which remained unfinalized as of EPA's Nov. 18, 2019 notice (`FR Doc. 2019-24688`).
    3. `West Virginia v. EPA`, `597 U.S. 697 (2022)` incorporated *UARG*'s Step 2 major-questions principle (`573 U.S. at 324`); and `Loper Bright Enterprises v. Raimondo`, `603 U.S. 369 (2024)` overruled *Chevron* (which underpinned the *UARG* Index summary of Part II-B-2's BACT holding, subject to *Loper Bright*'s statutory *stare decisis* preservation of prior cases' specific holdings).

- **Validity vs. Interpretation, Application, Stays, or Dicta:**
  - Must **not** collapse *UARG* into a single `"v"` or `"u"` without accounting for its split holdings across Step 2 permitting triggers (invalidated / later vacated in `80 FR 50199`) and Step 1 "anyway source" BACT (upheld in general under *Chevron*, while reserving *de minimis* review of the `75,000 tpy` threshold).
  - *Massachusetts v. EPA* / non-tailoring vehicle emission rules and unrelated CFR parts (`40/50`, `40/64`, `40/19`) are pure background or non-target.

- **Comparison with `data/reg_treatment.json` and `PLANS/admin-law-search.md`:**
  - `2013/12-1146` is **not** in `data/reg_treatment.json`. (`RT[21]` and `RT[22]` involve `cadc/815697`, *Sierra Club v. EPA*, on unrelated PM2.5 Significant Impact Levels in `40 CFR 51.166` / `52.21`.)
  - Under `PLANS/admin-law-search.md` and `scripts/reg_treatment.py`:
    - `sections` can only list sections that **still exist** in current CFR (`51.166`, `52.21`, `70.2`, `71.2` survive; `52.22`, `70.12`, `71.13` were removed in `80 FR 50199` and would require `sections: []` per `scripts/reg_treatment.py` or notes explaining removed subparagraphs `51.166(b)(48)(v)` and `52.21(b)(49)(v)`).
    - Requires careful per-part modeling: either `"p"` entries for `40/51` (`["51.166"]`) and `40/52` (`["52.21"]`) capturing that Step 2 was invalidated while Step 1 BACT was upheld in general, plus `"v"`/`"p"` entries for `40/70` (`["70.2"]`) and `40/71` (`["71.2"]`), with `later` documenting the D.C. Cir. `2015` vacatur, `80 FR 50199`, `81 FR 68110`, and `Loper Bright`.

- **Next Verification Steps (R2 / Networked Session):**
  - Read `2013/12-1146` on R2 (`opinions.lexconstitutio.com`) or `tile.loc.gov`: extract verbatim holding quotes for both the Step 2 invalidation and Step 1 "anyway source" BACT holding, confirm exact `40 C.F.R.` citations named in the opinion (verifying `51.166`, `52.21(b)(49)` vs `(b)(48)`, `70.2`, `71.2`, and confirming `40/50`, `40/64`, `40/19`, `40/60` are non-target), and verify `statutes.lexconstitutio.com/cfr/part/40/{51,52,70,71}.js`.

---

### Case 5: *Edelman v. Lynchburg College* (`2001/00-1072`)

- **Site ID & Local Metadata (`docs/data/scotus.js`, `op-index.js`, `cfr/bycase/ac.json`, `cfr/t29.json`):**
  - **Case ID:** `2001/00-1072` (`d: "00-1072"`, `cit: "535 U.S. 106"`, `dec: "2002-03-19"`, `tg: ["equality", "admin"]`)
  - **OP Index:** `None` (R2-only)
  - **`bycase` refs:** `[['29', '1601', 4, ['1601.12']]]`; `t29.json` maps `29/1601` to `PART 1601—PROCEDURAL REGULATIONS`.
  - **`scotus.js` (`q` / `ds` / `h`):** `q` asks *"Is the Equal Employment Opportunity Commission's regulation, which permits the verification of a timely filed discrimination charge after the limitations period, valid?"*; `ds` and `h` are `null`.

- **Rule & Historical Subsection:**
  - **Target provision:** **`29 C.F.R. § 1601.12(b)`** (EEOC relation-back rule for Title VII charges), verified verbatim on current eCFR (`https://www.ecfr.gov/current/title-29/subtitle-B/chapter-XIV/part-1601/subpart-B/section-1601.12`):
    > *"A charge may be amended to cure technical defects or omissions, including failure to verify the charge, or to clarify and amplify allegations made therein. Such amendments and amendments alleging additional acts which constitute unlawful employment practices related to or growing out of the subject matter of the original charge will relate back to the date the charge was first received."*
  - **Regulatory history:** Promulgated `42 FR 55388` (Oct. 14, 1977); amended `85 FR 65214, 65217` (Oct. 15, 2020, `2020-21070`), which modified only `§ 1601.12(a)(1)`–`(2)` (contact information) and left `§ 1601.12(b)` intact.

- **Official Opinion Link(s), Pinpoint & Access Status:**
  - Repo `pdf`: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep535/usrep535106/usrep535106.pdf` — **Access stop** (VM DNS blocked; refused/unindexed via browse/search).
  - Bound-volume PDF `https://www.supremecourt.gov/opinions/boundvolumes/535bv.pdf` — **Truncated** in frontmatter before p. 106.
  - **Official EEOC Supreme Court summary (`Selected Supreme Court Decisions 2000 - 2023`):** `https://www.eeoc.gov/history/selected-supreme-court-decisions-2000-2023` (verified verbatim): *"Edelman v. Lynchburg College , 535,U.S. 106 (2002), the Court holds that the EEOC's relation-back rule, 29 C.F.R. § 1601.12(b), is valid. This rule permits an otherwise timely-filed charge to be verified after the expiration of the filing period."*
  - **Official SCOTUS docket sources observed:**
    - Petition brief (`19-1476`, `https://www.supremecourt.gov/DocketPDF/19/19-1476/162705/20201204161758358_40408%20pdf%20Taylor.pdf`) quotes `535 U.S. at 109` (`"sustain the regulation"` regarding relation back) and `954 F.3d 749` (noting *Edelman*'s rule).
    - Oral argument transcript (`00-1072`, `https://www.supremecourt.gov/pdfs/transcripts/2001/00-1072.pdf`).
  - **Unverified pinpoints:** Full opinion reasoning, exact internal U.S. Reports pinpoints (`535 U.S. at ___`), and an exact verbatim majority-opinion quote string for `data/reg_treatment.json` remain unverified pending R2 / `tile.loc.gov` access.

- **Exact Scope of Holding & Later-History Caveats:**
  - **Verified holding (from EEOC summary + `19-1476` brief):** The Court sustained `29 C.F.R. § 1601.12(b)`'s relation-back rule permitting an otherwise timely-filed Title VII charge to be verified by oath/affirmation after expiration of the `42 U.S.C. § 2000e-5` filing period.
  - **Open/remand details requiring R2 verification:** Verify in the full opinion text (a) whether the Court held `§ 1601.12(b)` valid by independent statutory reading of `42 U.S.C. § 2000e-5(b), (e)(1)` without needing *Chevron* deference (which affects post-*Loper Bright* status), and (b) what factual/procedural issues were left for remand (e.g., whether Edelman's initial unverified letter itself qualified as a "charge").
  - **Later-history caveats:**
    - `29 C.F.R. § 1601.12(b)` remains in force verbatim (`85 FR 65214` left paragraph `(b)` unchanged).
    - `Fort Bend County, Texas v. Davis`, `139 S. Ct. 1843` / `587 U.S. ___ (2019)` (verified on `eeoc.gov`) later held Title VII's charge-filing requirement is a non-jurisdictional claim-processing rule subject to forfeiture.

- **Validity vs. Interpretation, Application, Stays, or Dicta:**
  - **Direct regulation validity ruling:** Yes — the official EEOC summary confirms the Court held `29 C.F.R. § 1601.12(b)` valid (`"u"` candidate).
  - Separate any discussion of *Chevron* deference avoidance (dicta/framework point to verify in full text) and remand questions on whether a particular letter/intake questionnaire qualifies as a "charge" (application, addressed later in `Federal Express Corp. v. Holowecki`, `552 U.S. 389 (2008)`).

- **Comparison with `data/reg_treatment.json` and `PLANS/admin-law-search.md`:**
  - Not currently in `data/reg_treatment.json`.
  - Cleanest single-regulation `"u"` candidate after `Brown v. Gardner`: maps to `title: "29"`, `part: "1601"`, `sections: ["1601.12"]`, which matches `bycase/ac.json` and remains verbatim in current CFR (`29 C.F.R. § 1601.12(b)`).

- **Next Verification Steps (R2 / Networked Session):**
  - Read `2001/00-1072` on R2 (`opinions.lexconstitutio.com`) or `tile.loc.gov`: extract the exact verbatim validity holding sentence (`plain()`-compatible) and pinpoints, verify the deference discussion and remand disposition, and run `scripts/reg_treatment.py build` against `statutes.lexconstitutio.com/cfr/part/29/1601.js`.

---

## 4. Verification Status & Recommendations for Next R2 / Build Pass

1. **Prioritized `data/reg_treatment.json` readiness order (once R2 opinion text is accessible):**
   - **Ready to verify & add first (clean single-section holdings):** `2001/00-1072` (*Edelman v. Lynchburg College*, `"u"`, `29/1601 ['1601.12']`) and `1994/93-1128` (*Brown v. Gardner*, `"p"`/`"v"`, `38/3 ['3.358']`, coordinated with existing `cafc/653737` and documenting `61 FR 25787` + `Pub. L. 104-204` / `38 C.F.R. § 3.361` in `later`).
   - **Ready to verify & model carefully (split holding + CFR removals):** `2013/12-1146` (*Utility Air Regulatory Group v. EPA*, `40/51, 52, 70, 71`, separating Step 2 invalidation / `80 FR 50199` removals from Step 1 BACT allowance, and excluding unrelated `40/19, 50, 64` noise).
   - **Needs `admin-law-search.md` preliminary-injunction policy call:** `2019/19-431` (*Little Sisters of the Poor v. Pennsylvania*, `45/147 ['147.131', '147.132', '147.133']`), because it decided statutory authority and APA § 553 validity in full while vacating a preliminary injunction and leaving APA arbitrary-and-capricious review open on remand (`88 FR 7236` proposed `§ 147.133` rescission).
   - **Needs R2 full-text gatekeeping first (do not assume outcome):** `1998/97-2044` (*United States v. Haggar Apparel Co.*, `19/10 ['10.16']`), to verify whether the Supreme Court ruled only on *Chevron* framework applicability and remanded validity, or actually ruled on `§ 10.16(c)(3)`'s validity.
2. **Checks run on this branch:**
   - `node tests/admin-search.cjs`
   - `python3 -m unittest -v tests.test_reg_treatment`
   *(Exact command results recorded in the PR description / handoff after final file creation.)*
