# Proofing Memo — Supreme Court Regulation-Treatment Leads (#11–#16, Administrative Law #4)

Date: 2027-01-02
Branch: `antigravity/sc-reg-proof-3`
Item: Storyboard / Queue Item 48 — Administrative law #4 (proofing final six leads `#11–#16` from `PLANS/antigravity-reg-review-list.md`)
Scope: Verification and documentation ONLY. No edits to `data/reg_treatment.json`, `docs/`, `scripts/`, `HANDOFF.md`, or `ops/Storyboard.txt`.

---

## Executive Summary

All six remaining Supreme Court leads (`#11–#16`) from Section 6 of `PLANS/antigravity-reg-review-list.md` were audited against local repository indexes (`docs/data/scotus.js`, `docs/data/op-index.js`, `docs/data/cfr/bycase/*.json`, `docs/data/cfr/t*.json`, `docs/data/cfr/auth/*.json`, `data/reg_treatment.json`), official opinion PDFs (`tile.loc.gov`, `supremecourt.gov`), and primary regulatory/statutory sources (`federalregister.gov`, `ecfr.gov`, `govinfo.gov`, supplemented by `law.cornell.edu` and `caselaw.findlaw.com` where PDF browse truncated). **No Justia or site R2 (`opinions.lexconstitutio.com` / `statutes.lexconstitutio.com`) requests were made.**

None of the six cases currently appear in `data/reg_treatment.json` (still 140 rows). Summary of findings:

| # | Case ID & Name | Citation & Date | Vote / Fracture | Direct CFR Validity Holding? | `bycase` Coverage Status | `reg_treatment.json` Disposition |
|---|---|---|---|---|---|---|
| 11 | `1982/81-1983` *Heckler v. Campbell* | `461 U.S. 458` (`1983-05-16`) | **9–0** on rule validity (Powell for 8; Brennan conc.; Marshall conc./diss.) | **Yes — Upheld (`u`)**: `20 C.F.R. pt. 404, subpt. P, app. 2 (1982)` ("grids"); `§ 404.944` expressly not reached (`n. 12`) | **Gap**: `bycase/0f.json` lists `404.1520, 404.1563, 404.1567, 404.944`, missing `app. 2` and `404.1569` | **Include (`u`)** if `app. 2` / `404.1569` can be represented in `sections` (`scripts/reg_treatment.py` rejects `app. 2` unless `t20.json` / `sections_of()` accepts it, and `404.1569` was cited via range `404.1566–404.1569`) |
| 12 | `1998/97-826` *AT&T Corp. v. Iowa Utilities Board* | `525 U.S. 366` (`1999-01-25`) | **Fractured (8 Justices, O'Connor recused)**: 8–0 (Parts I, III-A, III-C, III-D, IV); **5–3** (Part II); **7–1** (Part III-B) | **Yes — Mixed (`v` & `u`)**: **Vacated** `47 C.F.R. § 51.319`; **Upheld** `§§ 51.315(b)` & `51.809`; **Upheld jurisdiction only** (not TELRIC merits, `n. 3`) for `§§ 51.503, 51.505, 51.303, 51.405, 51.205–51.215`; `§ 208` unripe | **Complete on `47/51`**: `51.303, 51.315, 51.319, 51.405, 51.503, 51.505, 51.809` (missing only dialing parity `51.205–51.215` range) | **Include** as split/mixed entry (`51.319` = `v`; `51.315, 51.809` = `u`; optionally separate or note jurisdiction-only caveats on `51.303, 51.405, 51.503, 51.505`), with full `later` history (`19 FCC Rcd 13494` / *New Edge* `461 F.3d 1105` replacing `51.809`; post-vacatur `51.319` rewrites) |
| 13 | `2005/04-623` *Gonzales v. Oregon* | `546 U.S. 243` (`2006-01-17`) | **6–3** (Kennedy; Scalia & Thomas diss.) | **No on CFR rule**: Invalidated only the AG's Nov. 9, 2001 **Interpretive Rule** (`66 Fed. Reg. 56607`); did **not** invalidate `21 C.F.R. § 1306.04(a)` | `bycase/fd.json` lists `21/1306` (`1306.04`) | **Exclude** from `reg_treatment.json` (or flag strictly as sub-regulatory interpretive-rule vacatur only; never log `21 C.F.R. § 1306.04` as vacated) |
| 14 | `1984/83-1013` *Chemical Mfrs. Ass'n v. NRDC* | `470 U.S. 116` (`1985-02-27`) | **5–4** (White; Marshall diss. joined in Parts I–III by O'Connor; O'Connor diss.) | **Yes — Upheld (`u`)** against CWA `§ 301(l)` challenge: `40 C.F.R. § 403.13 (1984)` (indirect discharger FDF variances); threshold inherent-authority claim left undecided (`n. 13`) | `bycase/79.json` lists target `40/403` (`403.13`), plus **noise** `40/125` (`125.30`, analogy `n. 7`) and `40/415` (`n. 18` *Du Pont* history) | **Include (`u`)** on `40/403` (`403.13`) only, with `later` noting Water Quality Act of 1987 `33 U.S.C. § 1311(n)` (`Pub. L. 100-4, § 306`) & `54 Fed. Reg. 258 (1989)`; **drop** `40/125` and `40/415` |
| 15 | `2013/12-930` *Scialabba v. Cuellar de Osorio* | `573 U.S. 41` (`2014-06-09`) | **5–4 judgment, no majority (`3–2–1–3` split)** (Kagan plur.; Roberts conc. in j.; Alito & Sotomayor diss.) | **No**: Upheld BIA precedential adjudication (*Matter of Wang*, `25 I. & N. Dec. 28 (2009)`) under *Chevron*; `8 C.F.R. § 204.2(i)` cited only as settled background usage | `bycase/ae.json` lists background rules (`8/204`, `8/245`, `22/40`, `22/42`) | **Exclude** from `reg_treatment.json` (adjudication of *Matter of Wang*, not CFR rule validity; also no *Chevron* majority rationale) |
| 16 | `2022/21-454` *Sackett v. EPA* | `598 U.S. 651` (`2023-05-25`) | **9–0 judgment**, **5–4 on statutory test** (Alito for 5; Thomas conc.; Kagan & Kavanaugh conc. in j.) | **Boundary / Caution**: APA suit challenging an **EPA compliance order** issued under pre-2015 `40 C.F.R. § 230.3(b), (s) (2008)` and post-*Rapanos* 2007/2008 `"significant nexus"` guidance; the 2023 WOTUS Rule (`88 Fed. Reg. 3004`) was **not** before the Court, though the Court rejected EPA's deference request on `"significant nexus"` and `"adjacent"` wetlands as a matter of statutory interpretation, prompting the Sept. 8, 2023 Conforming Rule (`88 Fed. Reg. 61964`) | `bycase/05.json` has `40/230` (`230.3`), `33/328` (`328.3`), `40/120` (`120.2`), plus **5 noise parts** (`33/320, 33/331, 33/209, 40/19, 40/125`); note `auth/33.json` lacks `33/328` (`None`) | **Hold / Boundary entry**: Keep as a boundary case; under strict direct-rule-review scope (`PLANS/admin-law-search.md`), **exclude or defer** because challenge targeted a compliance order and the 2023 Rule was not before the Court; any future boundary entry on `40/230` / `33/328` / `40/120` would require fixing `auth/33.json` and citing `88 Fed. Reg. 61964` + 2025–2026 NPRM/SNPRM |

---

## Cross-Cutting Verification Notes & Environment Constraints

1. **No Local `data/raw/` or Site R2 Access**: Pursuant to `HANDOFF.md` and task instructions, no requests were sent to Justia or `*.lexconstitutio.com` (R2). Quote verification for any future `data/reg_treatment.json` addition must be re-checked against whatever text file `scripts/reg_treatment.py` fetches locally when `python scripts/reg_treatment.py build` runs on the owner's machine. All six `scotus.js` entries here currently have `op-index: None`.
2. **Official Primary Sources & Access Limits**:
   - U.S. Reports PDFs on `tile.loc.gov` (`461 U.S. 458`, `525 U.S. 366`, `546 U.S. 243`, `470 U.S. 116`) and Supreme Court page-proof / docket files on `supremecourt.gov` (`598 U.S. 651`, `12-930` docket, `22-451` *Loper Bright* search snippets).
   - Federal Register (`federalregister.gov`), eCFR (`ecfr.gov`), and statutory/case text (`law.cornell.edu`, `caselaw.findlaw.com`, `harvardlawreview.org`). Where `govinfo.gov` `USREPORTS` / `USCODE` URLs or `#page=` PDF offsets (`tile.loc.gov` `#page=10`, `598us2r28_hgcj.pdf#page=30` past `google:browse` ~46 KB truncation) were unavailable directly in this VM, exact bound-volume U.S. Reports page pinpoints verified by the stand-in review are explicitly attributed below. Any pages/passages not directly inspected are flagged in **Access / Verification Gaps**.

---

## Case-by-Case Proofing Audit

### 11. `1982/81-1983` — *Heckler v. Campbell*, `461 U.S. 458` (`1983-05-16`)

#### Repository Metadata
- **`docs/data/scotus.js`**:
  - ID: `1982/81-1983`, Citation: `461 U.S. 458`, Docket: `81-1983`, Decided: `1983-05-16`
  - `ds`: `null`, `h`: `null`, `q`: `null`, `op-index`: `None`
  - Official PDF link: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep461/usrep461458/usrep461458.pdf`
- **`docs/data/cfr/bycase/0f.json`**: `[['20', '404', 20, ['404.1520', '404.1563', '404.1567', '404.944']]]`
- **Title / Authority index**: `20/404` present in `t20.json` and `auth/20.json`.
- **Existing `data/reg_treatment.json`**: Not present (`RT[96]` is *Barnhart v. Walton*, `2001/00-1937`, `"u"` on `20/404` `['404.1520', '404.1592']`).

#### Opinion Verification & Vote Breakdown
- **Vote**: **9–0 on the validity of the medical-vocational guidelines**; Reversed (`665 F.2d 48` (2d Cir. 1981)).
  - **Majority (`461 U.S. at 459–470`)**: Powell, J., delivered the opinion of the Court, joined by Burger, C.J., and Brennan, White, Blackmun, Rehnquist, Stevens, and O'Connor, JJ.
  - **Concurrence (`461 U.S. at 470–473`)**: Brennan, J., concurring (joining the Court's opinion while emphasizing the ALJ's independent `"duty of inquiry"` under `20 C.F.R. § 404.944` to develop facts not raised below).
  - **Concurring in part and dissenting in part (`461 U.S. at 473–476`)**: Marshall, J. (**expressly agreeing `"that the Secretary's medical-vocational guidelines are valid"`**, dissenting solely because he would have remanded on whether the ALJ breached the `§ 404.944` duty of inquiry).
- **Verified Majority Holding & Quotes**:
  - `461 U.S. at 468`: *"We conclude that the Secretary's use of medical-vocational guidelines does not conflict with the statute, nor can we say on the record before us that they are arbitrary and capricious."*
  - `461 U.S. at 466`: Reviewing under arbitrary-and-capricious / statutory-conflict standard given Congress's `"exceptionally broad authority"` (`42 U.S.C. § 405(a)`) and `§ 423(d)(2)(A)`.
  - `461 U.S. at 468–470`: Rejecting the administrative/official notice procedural objection (*5 U.S.C. § 556(e)*) because rulemaking itself provided sufficient procedural protection and claimants retain individualized opportunity to show the grids do not apply (`n. 11`, `App. 2, § 200.00(a), (d), (e)`).
  - **`§ 404.944` Expressly Not Adjudicated (`461 U.S. at 468–469 n. 12`)**: The Court declined to address respondent's argument based on `20 C.F.R. § 404.944 (1982)` and due process notice because Campbell failed to raise those claims below.

#### Regulations Examined & `bycase` Audit
- **Rule actually adjudicated (`461 U.S. at 460–462 & nn. 2–6`)**: **Medical-Vocational Guidelines ("grids")**, promulgated in `43 Fed. Reg. 55349 (1978)` (recodified `45 Fed. Reg. 55584, Aug. 20, 1980`), codified at **`20 C.F.R. pt. 404, subpt. P, app. 2 (1982)`** (specifically discussing `§§ 200.00(a), (d), (e)` and Rules `201.10`, `202.10` / light work `§ 404.1567(b)`), implemented through Step 5 (`§ 404.1520(f)` then, now `(g)`) and `§ 404.1569`.
- **`bycase/0f.json` Gaps & Noise**:
  - `404.1520`, `404.1563`, `404.1567`: Context regulations defining five-step evaluation, age, and exertional strength categories (light work); not independently invalidated or challenged.
  - `404.944`: Hearing procedure regulation cited in `fn. 12` (`461 U.S. at 468–469 n. 12`) and in Brennan/Marshall separate opinions — **expressly not adjudicated** by the majority.
  - **Extractor miss**: `bycase/0f.json` omits `app. 2` (the guidelines themselves!) and `404.1569` (cited in a hyphenated range `§§ 404.1566–404.1569`), because regex extraction targeted standalone `\d+\.\d+` section numbers.

#### Current Regulatory Text & Later History
- **`20 C.F.R. § 404.1569`** (verified on `ecfr.gov`): Still governs *Listing of Medical-Vocational Guidelines in appendix 2* (`[45 FR 55584, Aug. 20, 1980, as amended at 77 FR 43494, July 25, 2012]`), specifying that where findings of fact match all criteria of a rule in Appendix 2, `"we use that rule to decide whether a person is disabled."`
- **`20 C.F.R. pt. 404, subpt. P, app. 2`**: Remains in force (`[45 FR 55584, Aug. 20, 1980, as amended at 56 FR 57944, Nov. 14, 1991; 68 FR 51164, Aug. 26, 2003; 73 FR 64197, Oct. 29, 2008; 85 FR 10602, Feb. 25, 2020]`). Notably, `2020-03199` (`85 Fed. Reg. 10586`, Feb. 25, 2020, eff. Apr. 27, 2020) removed the `"inability to communicate in English"` education category from `§ 404.1564` and Appendix 2.
- **Post-*Loper Bright* status**: Unaffected. *Heckler* pre-dates *Chevron* and relied on express statutory rulemaking delegation under `42 U.S.C. § 405(a)` and arbitrary-and-capricious review (`461 U.S. at 466`), which remains intact after *Loper Bright Enterprises v. Raimondo*, `603 U.S. 369 (2024)` (where *Loper Bright* separately acknowledged statutes expressly delegating definitional/rulemaking authority, e.g., `Batterton v. Francis`, without citing *Heckler v. Campbell*).

#### Access / Verification Gaps & Recommended Disposition
- **Gaps**: Read complete official PDF (`tile.loc.gov/.../usrep461458.pdf` pp. 1–19) and verified `§ 404.1569` on `ecfr.gov`; `404.1520` and `404.944` verified via LII/eCFR search snippets (not full eCFR page browse for those two background sections); *Loper Bright* (`22-451_7m58.pdf`) checked via `supremecourt.gov` search snippets (`govinfo.gov` PDF browse unavailable).
- **Disposition**: **Valid candidate for `data/reg_treatment.json` (`outcome: "u"`)** — upheld `20 C.F.R. pt. 404, subpt. P, app. 2` (`43 Fed. Reg. 55349` / `45 Fed. Reg. 55584`). **Schema caveat**: `scripts/reg_treatment.py` `sections_of()` validates `sections` against `t20.json` section numbers, so storing `app. 2` directly will fail validation unless `app. 2` is mapped to `404.1569` (or `404.1520`/`404.1563`/`404.1567`) or `reg_treatment.py` / `t20.json` supports appendix entries. Do NOT tag `404.944` as adjudicated (`461 U.S. at 468–469 n. 12` expressly reserved it).

---

### 12. `1998/97-826` — *AT&T Corp. v. Iowa Utilities Board*, `525 U.S. 366` (`1999-01-25`)

#### Repository Metadata
- **`docs/data/scotus.js`**:
  - ID: `1998/97-826`, Citation: `525 U.S. 366`, Docket: `97-826`, Decided: `1999-01-25`
  - `ds`: `null`, `h`: `null`, `q`: `"Does the Federal Communication Commission have authority to implement the competition-inducing guidelines set out in the 1996 Telecommunications Act?"`, `op-index`: `None`
  - Official PDF link: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep525/usrep525366/usrep525366.pdf`
- **`docs/data/cfr/bycase/86.json`**: `[['47', '51', 8, ['51.303', '51.315', '51.319', '51.405', '51.503', '51.505', '51.809']]]`
- **Title / Authority index**: `47/51` present in `t47.json` and `auth/47.json`.
- **Existing `data/reg_treatment.json`**: Not present (`47/51`: `[]`).

#### Opinion Verification & Fractured Vote Breakdown
- **Vote (8 Justices; O'Connor, J., took no part)**:
  - **Scalia, J., Opinion of the Court**:
    - **Parts I, III-A, III-C, III-D, IV (`8–0`)**: Joined by Rehnquist, C.J., and Stevens, Kennedy, Souter, Thomas, Ginsburg, and Breyer, JJ.
    - **Part II (`5–3`, `525 U.S. at 377–386`)**: Joined by Stevens, Kennedy, Souter, and Ginsburg, JJ. (holding FCC has general `47 U.S.C. § 201(b)` rulemaking jurisdiction to implement the 1996 Act's local-competition provisions).
    - **Part III-B (`7–1`, `525 U.S. at 387–392`)**: Joined by Rehnquist, C.J., and Stevens, Kennedy, Thomas, Ginsburg, and Breyer, JJ. (vacating `47 C.F.R. § 51.319`).
  - **Partial Concurrences/Dissents**:
    - **Souter, J., concurring in part and dissenting in part (`post, p. 397`)**: Dissented from Part III-B vacatur of Rule 319.
    - **Thomas, J., concurring in part and dissenting in part (`post, p. 402`)**, joined by **Rehnquist, C.J., and Breyer, J.**: Dissented from Part II, arguing `47 U.S.C. § 152(b)` withheld intrastate rulemaking jurisdiction absent an explicit statutory grant.
    - **Breyer, J., concurring in part and dissenting in part (`post, p. 412`)**: Filed a separate opinion (confirmed on `525 U.S. 369` via stand-in check of `USREPORTS-525-366.pdf`, since `govinfo.gov` PDF browse was unavailable directly in this VM; FindLaw confirms Breyer's separate opinion).

#### Rule-by-Rule Holdings & Pinpoints (`First Report & Order`, `11 FCC Rcd 15499 (1996)`, `61 Fed. Reg. 45619`)
1. **`47 C.F.R. § 51.319 (1997)` (Rule 319 — mandatory minimum unbundled network elements) — PARTIALLY REASONABLE IN DEFINITION, FACIALLY VACATED (`v`, `7–1`)**:
   - *Part III-A (`525 U.S. at 386–387`, `8–0`)*: Upheld inclusion of non-physical features/functions (operator services, directory assistance, OSS, vertical switching) under `47 U.S.C. § 153(29)`.
   - *Part III-B (`525 U.S. at 387–392`, `7–1`)*: **Vacated `47 C.F.R. § 51.319`** under *Chevron* because the FCC failed to give rational substance to `47 U.S.C. § 251(d)(2)` (`"necessary"` and `"impair"`), blinding itself to outside alternatives and equating any cost increase or quality decrease with impairment: *"Because the Commission has not interpreted the terms of the statute in a reasonable fashion, we must vacate 47 CFR § 51.319 (1997)."* (`525 U.S. at 392`).
2. **`47 C.F.R. § 51.315(b)` (Rule 315(b) — anti-separation of already-combined elements) — UPHELD (`u`, `8–0`)**:
   - *Part III-D (`525 U.S. at 393–395`, `8–0`)*: Reversed Eighth Circuit vacatur; `"unbundled"` in `§ 251(c)(3)` means separately priced, not physically disconnected (`"we cannot say that Rule 315(b) unreasonably interprets the statute"`). **Caveat**: Subsections `§ 51.315(c)–(f)` were not adjudicated here (later addressed and upheld in *Verizon Communications Inc. v. FCC*, `535 U.S. 467, 529–539 (2002)`).
3. **`47 C.F.R. § 51.809 (1997)` ("pick-and-choose" rule under `§ 252(i)`) — UPHELD (`u`, `8–0`)**:
   - *Part IV (`525 U.S. at 395–397`, `8–0`)*: Reversed Eighth Circuit vacatur. At `525 U.S. at 396` (verified on FindLaw Part IV), the majority explained that it was difficult to declare the FCC's pick-and-choose rule unlawful when it tracked `47 U.S.C. § 252(i)`'s text almost verbatim, concluded that the FCC's interpretation was not only reasonable but the most readily apparent, noted that the rule was in some respects more favorable to incumbents than `§ 252(i)` itself (cost/technical-infeasibility exemptions in `§ 51.809(b)`, time limits in `§ 51.809(c)`, and the `"legitimately related"` terms requirement in *First Report & Order* `¶ 1315`), and held that whether the rule would impede negotiations lay within the Commission's expertise.
4. **General Jurisdiction Rules (`47 C.F.R. §§ 51.503, 51.505` [TELRIC pricing], `§ 51.303` [pre-1996 agreements], `§ 51.405` [rural exemptions], `§§ 51.205–51.215` [dialing parity]) — JURISDICTION UPHELD ONLY (`5–3`), MERITS NOT REACHED**:
   - *Part II (`525 U.S. at 377–386`, `5–3`)*: Reversed Eighth Circuit's jurisdictional vacatur (`120 F.3d 753`), holding `47 U.S.C. § 201(b)` authorizes the FCC to issue rules implementing `§§ 251–252`, notwithstanding `§ 152(b)`.
   - **Critical caveat (`525 U.S. at 374 n. 3`)**: `"The merits of TELRIC are not before us"` (Eighth Circuit had vacated solely on jurisdiction; TELRIC's substantive validity was only later upheld in *Verizon v. FCC*, `535 U.S. 467 (2002)`).
   - **"All-elements" policy (omission of facilities-ownership rule, *First Report & Order* ¶¶ 328–340)**: Upheld in *Part III-C* (`525 U.S. at 392–393`, `8–0`).
   - **`47 U.S.C. § 208` review authority claim**: Lower-court invalidation reversed as **unripe** under *Toilet Goods Assn. v. Gardner* (`525 U.S. at 386`).
   - **`bycase/86.json` accuracy**: Captures all 7 main codified sections (`51.303, 51.315, 51.319, 51.405, 51.503, 51.505, 51.809`), missing only the dialing parity range `51.205–51.215` (and incidentally citing `51.317` in Part III-B).

#### Later History & Current Text
- **`47 C.F.R. § 51.809`**: Had been stayed effective Oct. 15, 1996 (`62 Fed. Reg. 662`) during Eighth Circuit review. On July 13, 2004, the FCC reversed course and replaced pick-and-choose with an **"all-or-nothing"** rule (*Review of the Section 251 Unbundling Obligations of Incumbent Local Exchange Carriers*, Second Report and Order, `19 FCC Rcd 13494 (2004)`), amending `47 C.F.R. § 51.809(a)` to require adopting `"any agreement in its entirety"` (verified verbatim on current `ecfr.gov` Subpart I). Upheld under *Chevron* Step 2 and APA `§ 706(2)(A)` in *New Edge Network, Inc. v. FCC*, `461 F.3d 1105 (9th Cir. 2006)` (noting `AT&T Corp.`, `525 U.S. at 396`, did not hold `§ 252(i)` unambiguous).
- **`47 C.F.R. § 51.319`**: Rewritten repeatedly on remand — *UNE Remand Order* (`15 FCC Rcd 3696`) vacated in *U.S. Telecom Ass'n v. FCC* (*USTA I*), `290 F.3d 415 (D.C. Cir. 2002)`; *Triennial Review Order* (`18 FCC Rcd 16978`, `68 Fed. Reg. 52294`) partly vacated in *USTA II*, `359 F.3d 554 (D.C. Cir. 2004)`; *Triennial Review Remand Order* (`20 FCC Rcd 2533`); plus subsequent UNE forbearance/sunset orders.
- **TELRIC (`§§ 51.503, 51.505`) & `§ 51.315(c)–(f)`**: *AT&T* itself already upheld `47 C.F.R. § 51.315(b)` (`525 U.S. at 393–395`); subsequently, *Verizon Communications Inc. v. FCC*, `535 U.S. 467` (2002), addressed and upheld `§ 51.315(c)–(f)` and TELRIC pricing (`§§ 51.503, 51.505`) (`535 U.S. at 529, 539`; `USREPORTS-535-467.pdf#page=63` / `#page=73`, via stand-in checks; FindLaw/search snippets confirm *Verizon* upheld `§§ 51.315(b)–(f)` combinations and TELRIC).

#### Access / Verification Gaps & Recommended Disposition
- **Gaps**: Read official `tile.loc.gov` PDF pp. 1–20 (`525 U.S. 366–386`), FindLaw full opinion text through Part IV (`525 U.S. at 396–397`), Cornell LII Syllabus and partial Breyer opinion, *New Edge Network* (`461 F.3d 1105`) on FindLaw, and current `47 C.F.R. § 51.809` on `ecfr.gov`. `govinfo.gov` `USREPORTS-525-366.pdf` and `USREPORTS-535-467.pdf` could not be browsed directly in this VM (bound-volume Syllabus `p. 368` vs. `p. 396` distinction, Breyer start `p. 412` on `p. 369`, and *Verizon* `pp. 529, 539` pinpoints are attributed to stand-in checks where not independently shown in FindLaw/search snippets); full text of Souter (`p. 397`), Thomas (`p. 402`), and Breyer (`p. 412`) opinions and current `ecfr.gov` text of `§§ 51.315, 51.319, 51.503, 51.505` were not read in full.
- **Disposition**: **Include in `data/reg_treatment.json`** as mixed treatment — vacatur (`"v"`) for `47 C.F.R. § 51.319` (`Rule 319`), and upheld (`"u"`) for `47 C.F.R. §§ 51.315, 51.809` (note: do NOT fold `51.303, 51.405, 51.503, 51.505` into `"u"` on merits without explicitly limiting `summary`/`later` to FCC `§ 201(b)` jurisdiction, since merits of TELRIC were reserved at `n. 3`!). Include `later` for *Verizon*, `USTA I`/`II`, and the 2004 `§ 51.809` all-or-nothing rule (*New Edge*).

---

### 13. `2005/04-623` — *Gonzales v. Oregon*, `546 U.S. 243` (`2006-01-17`)

#### Repository Metadata
- **`docs/data/scotus.js`**:
  - ID: `2005/04-623`, Citation: `546 U.S. 243`, Docket: `04-623`, Decided: `2006-01-17`
  - `ds`: Present (lead-in + opinion quote), `h`: `null`, `q`: Present, `op-index`: `None`
  - Official PDF link: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep546/usrep546243/usrep546243.pdf`
- **`docs/data/cfr/bycase/fd.json`**: `[['21', '1306', 8, ['1306.04']]]`
- **Title / Authority index**: `21/1306` present in `t21.json` and `auth/21.json`.
- **Existing `data/reg_treatment.json`**: Not present (`21/1306`: `[]`).

#### Opinion Verification & Vote Breakdown
- **Vote**: **6–3**; Affirmed (`368 F.3d 1118` (9th Cir. 2004)).
  - **Majority (`546 U.S. at 248–275`)**: Kennedy, J., delivered the opinion of the Court, joined by Stevens, O'Connor, Souter, Ginsburg, and Breyer, JJ.
  - **Dissents**: Scalia, J., filed a dissenting opinion (`post, p. 275`), joined by Roberts, C.J., and Thomas, J. (arguing `21 C.F.R. § 1306.04` deserved *Auer* deference and CSA authorized the directive); Thomas, J., filed a separate dissenting opinion (`post, p. 299`).

#### Critical Distinction: Codified Regulation vs. Sub-Regulatory Interpretive Rule
- **What was challenged & invalidated**: The Attorney General's November 9, 2001 **Interpretive Rule** (*Dispensing of Controlled Substances To Assist Suicide*, `66 Fed. Reg. 56607–56608 (Nov. 9, 2001)`, `AG Order No. 2534-2001`), which declared that assisting suicide under Oregon's Death With Dignity Act is not a `"legitimate medical purpose"` within `21 C.F.R. § 1306.04` and subjects physicians to DEA registration revocation under `21 U.S.C. § 824(a)(4)`.
- **Three-part Administrative Holding**:
  1. **No *Auer* deference (`546 U.S. at 256–258`)**: Under the `"anti-parroting"` principle, because `21 C.F.R. § 1306.04(a)` (`36 Fed. Reg. 7799 (1971)`) merely paraphrases statutory language (`21 U.S.C. §§ 802(21), 829`), the Attorney General's 2001 Interpretive Rule cannot claim *Auer*/*Seminole Rock* deference as an interpretation of the agency's own regulation.
  2. **No *Chevron* deference (`546 U.S. at 258–269`)**: Under *Mead* (`533 U.S. 218`), CSA `§§ 821, 871(b)` delegate limited rulemaking authority related to registration and control, not `"unbounded"` authority for the Attorney General alone to define national standards of legitimate medical practice or criminalize state-authorized medical conduct (especially given the HHS Secretary's primary medical role under the CSA).
  3. **Unpersuasive under *Skidmore* (`546 U.S. at 269–275`)**: Read in context, the CSA's prescription requirement prevents illicit drug dealing and addiction/abuse, not physician-assisted dying authorized by state law.
- **What was NOT invalidated**: **Codified `21 C.F.R. § 1306.04` (`§ 1306.04(a)`) was NOT challenged and was NOT invalidated.**

#### Current Regulatory Text & Later History
- **`21 C.F.R. § 1306.04(a)`** (verified verbatim on `ecfr.gov`): Remains in force today identically to 1971 (`"A prescription for a controlled substance to be effective must be issued for a legitimate medical purpose by an individual practitioner acting in the usual course of his professional practice..."`).
- **Later amendments**: `[36 FR 7799, Apr. 24, 1971. Redesignated at 38 FR 26609, Sept. 24, 1973, and amended at 39 FR 37986, Oct. 25, 1974; 70 FR 36343, June 23, 2005; 85 FR 69167, Nov. 2, 2020; 91 FR 34768, June 9, 2026]` — subsequent amendments added/modified maintenance and detoxification treatment paragraphs `(c)` and `(d)` only; paragraph `(a)` survived unchanged.
- **Post-*Loper Bright* / *Kisor* status**: *Gonzales*'s anti-parroting rule was preserved/reaffirmed in *Kisor v. Wilkie*, `588 U.S. 558 (2019)` (`Auer` limits), and its refusal to defer on major/un-delegated statutory questions aligns cleanly with *Loper Bright* (`603 U.S. 369 (2024)`).

#### Access / Verification Gaps & Recommended Disposition
- **Gaps**: Read official PDF pp. 1–21, Cornell LII through Part II-C, `66 FR 56607–56608`, and `21 C.F.R. § 1306.04` on `ecfr.gov`. Full prose of majority Part II-D / III (`pp. 269–275`) and full text of Scalia (`pp. 275–299`) and Thomas (`pp. 299–302`) dissents were summarized from the official Syllabus and search snippets rather than read page-by-page.
- **Disposition**: **Exclude from `data/reg_treatment.json`** (do **not** record `21/1306` / `1306.04` as vacated or invalidated). The invalidated action was a sub-regulatory **Interpretive Rule** (`66 Fed. Reg. 56607`, never codified in `21 C.F.R. § 1306.04`), while `§ 1306.04(a)` itself remained wholly intact.

---

### 14. `1984/83-1013` — *Chemical Manufacturers Ass'n v. Natural Resources Defense Council, Inc.*, `470 U.S. 116` (`1985-02-27`)

#### Repository Metadata
- **`docs/data/scotus.js`**:
  - ID: `1984/83-1013`, Citation: `470 U.S. 116`, Docket: `83-1013` (consolidated with `83-1373`), Decided: `1985-02-27`
  - `ds`: `null`, `h`: `null`, `q`: `null`, `op-index`: `None`
  - Official PDF link: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep470/usrep470116/usrep470116.pdf`
- **`docs/data/cfr/bycase/79.json`**: `[['40', '403', 12, ['403.13']], ['40', '415', 2, ['415.62', '415.172']], ['40', '125', 1, ['125.30']]]`
- **Title / Authority index**: `40/403`, `40/415`, `40/125` present in `t40.json` and `auth/40.json`.
- **Existing `data/reg_treatment.json`**: Not present (`RT` has only `ca2/8440030` on `40/125`, unrelated to FDF variances).

#### Opinion Verification & Vote Breakdown
- **Vote**: **5–4**; Reversed (`719 F.2d 624` (3d Cir. 1983)).
  - **Majority (`470 U.S. at 118–134`)**: White, J., delivered the opinion of the Court, joined by Burger, C.J., and Brennan, Powell, and Rehnquist, JJ.
  - **Dissents**:
    - **Marshall, J., dissenting (`post, p. 134`)**, joined by Blackmun and Stevens, JJ., and joined as to Parts I, II, and III by **O'Connor, J.** (arguing CWA `§ 301(l)` clearly forbade FDF variances for toxic pollutants, and therefore EPA received no *Chevron* deference).
    - **O'Connor, J., dissenting (`post, p. 165`)**: Separate dissent (not joining Part IV of Marshall's dissent).

#### Verified Holding, Quotes, and Statutory Scope Boundaries
- **Challenged Regulation**: **`40 C.F.R. § 403.13 (1984)`** (*Variances from categorical pretreatment standards for fundamentally different factors*, promulgated `43 Fed. Reg. 27736, 27757 (June 26, 1978)` and amended `46 Fed. Reg. 9404, 9439 (Jan. 28, 1981)`), quoted at length in `470 U.S. at 120–122 n. 7`.
- **Holding (`Chevron` Steps 1 & 2, `470 U.S. at 125–134`)**: CWA `§ 301(l)` (`33 U.S.C. § 1311(l)`) does **not** prohibit EPA from issuing FDF variances from toxic-pollutant categorical pretreatment standards (`§ 307(b)`):
  - `470 U.S. at 126`: *"The word 'modify' thus has no plain meaning as used in § 301(l), and is the proper subject of construction by EPA and the courts."*
  - `470 U.S. at 125` (paraphrased from FindLaw Part II; `tile.loc.gov/.../usrep470116.pdf#page=10` confirmed via stand-in check): The Court explained that EPA's reading of `§ 301(l)`—as prohibiting only economic or water-quality modifications under `§§ 301(c)` and `301(g)` rather than FDF subcategory tailoring under `§ 403.13`—is entitled to considerable deference and need not be the sole permissible reading, so long as EPA's understanding of the complex Clean Water Act is rational enough to preclude a court from substituting its judgment for that of the agency (absent a clear contrary congressional intent).
  - `470 U.S. at 134`: *"Here EPA's construction, fairly understood, is not inconsistent with the language, goals, or operation of the Act. Nor does the administration of EPA's regulation undermine the will of Congress."*
- **Threshold Issue Expressly Not Decided (`470 U.S. at 124 n. 13`)**: NRDC had also argued that EPA lacked *statutory or inherent authority* to grant FDF variances for BAT or pretreatment standards even apart from `§ 301(l)`. The Third Circuit did not reach that issue (`719 F.2d at 643–645`), and the Supreme Court expressly reserved it: *"For present purposes, we assume, without deciding, that EPA would have authority under the Act to issue the FDF variances in question here absent the provisions of § 301(l)."*

#### `bycase/79.json` Audit (Target vs. Noise)
- **`40/403` (`403.13`)**: **Target rule — Upheld (`u`)** against `§ 301(l)` challenge.
- **`40/125` (`125.30`)**: **Analogy citation only (Noise for direct entry)** — mentioned once in `470 U.S. at 122 n. 7` (`"EPA has promulgated an analogous provision for direct dischargers, 40 CFR 125.30 (1984)"`) alongside `44 Fed. Reg. 32854, 32893–32894 (1979)` (`fn. 11`). Indirect-discharger pretreatment standards (`§ 403.13`) were the rule adjudicated (`470 U.S. at 124`).
- **`40/415` (`415.62, 415.172`)**: **Pure background noise** — cited only in `470 U.S. at 129 n. 18` describing prior BPT inorganic chemical regulations from *E.I. du Pont de Nemours & Co. v. Train*, `430 U.S. 112 (1977)`.

#### Later Statutory Codification & Current Text
- **Water Quality Act of 1987 (`Pub. L. 100-4, § 306`, Feb. 4, 1987, `33 U.S.C. § 1311(n)`)**: Congress expressly codified conditional FDF variance authority in the Clean Water Act (applying to BAT `§ 1311(b)(2)` effluent limitation guidelines and `§ 1317(b)` categorical pretreatment standards, and amending `§ 1311(l)` to read `"Other than as provided in subsection (n)..."`), resolving the reserved `fn. 13` threshold authority question only subject to **`§ 1311(n)`'s statutory conditions** (verified on Cornell LII; `govinfo.gov` `USCODE-2024` URL noted via stand-in check):
  1. **State concurrence (`§ 1311(n)(1)`)**: EPA may establish an alternative requirement only `"with the concurrence of the State"`;
  2. **Non-cost fundamental differences (`§ 1311(n)(1)(A)`)**: the facility must be fundamentally different with respect to the statutory factors *(other than cost)* specified in `§ 1314(b)` or `§ 1314(g)` and considered in establishing the national standard;
  3. **Evidentiary / rulemaking-record limits (`§ 1311(n)(1)(B)`)**: the application must be based solely on information and supporting data submitted to EPA during the rulemaking specifically raising those fundamentally different factors, or additionally data the applicant did not have a reasonable opportunity to submit during that rulemaking;
  4. **Stringency and non-water-quality environmental limits (`§ 1311(n)(1)(C)–(D)`)**: the alternative requirement must be `"no less stringent than justified by the fundamental difference"` and must not result in a non-water-quality environmental impact markedly more adverse than considered during the rulemaking;
  5. **Deadlines and no stay (`§ 1311(n)(2)–(3), (6)`)**: 180-day application and final-decision limits, with no stay of compliance pending review.
- **`40 C.F.R. § 403.13`** (verified on `ecfr.gov`): Remains in force today (`[46 FR 9439, Jan. 28, 1981... as amended at 54 FR 258, Jan. 4, 1989; ... 70 FR 60198, Oct. 14, 2005]`), reflecting the post-1987 statutory framework.
- **Post-*Loper Bright* status**: While the 1985 decision relied on *Chevron* deference (5–4) and its specific holding on pre-1987 `§ 301(l)` sits under statutory *stare decisis*, modern FDF variance authority rests on `33 U.S.C. § 1311(n)`'s express statutory grant **and remains bounded by `§ 1311(n)`'s conditions** (state concurrence, non-cost factor limits, rulemaking-record evidentiary restrictions, and stringency/non-water-quality limits); any agency interpretation outside those statutory conditions is subject to independent judicial review under *Loper Bright* (`603 U.S. 369 (2024)`).

#### Access / Verification Gaps & Recommended Disposition
- **Gaps**: Verified full Majority Opinion (`470 U.S. 118–134`, `nn. 1–27`) on Cornell LII and FindLaw, `33 U.S.C. § 1311(n)` on Cornell LII (`govinfo.gov` `USCODE-2024` HTML and `tile.loc.gov/.../usrep470116.pdf#page=10` PDF offset were unavailable directly to `google:browse` in this VM; `p. 125` page-10 report match attributed to stand-in check), and current `40 C.F.R. § 403.13` on `ecfr.gov`. Marshall's dissent after Part I (`pp. 137–165`) and O'Connor's separate dissent (`pp. 165–167`) were not read in full.
- **Disposition**: **Include in `data/reg_treatment.json` (`outcome: "u"`) on `40/403` (`sections: ["403.13"]`) only**, with `summary` noting the `§ 301(l)` holding (and `fn. 13` reservation) and `later` noting Water Quality Act of 1987 (`Pub. L. 100-4, § 306`, `33 U.S.C. § 1311(n)`) and `54 Fed. Reg. 258 (1989)`. **Exclude** `40/125` and `40/415`.

---

### 15. `2013/12-930` — *Scialabba v. Cuellar de Osorio*, `573 U.S. 41` (`2014-06-09`)

#### Repository Metadata
- **`docs/data/scotus.js`**:
  - ID: `2013/12-930`, Citation: `573 U.S. 41`, Docket: `12-930`, Decided: `2014-06-09`
  - `ds`: Present, `h`: `null`, `q`: Present, `tg`: `["citizenship"]`, `op-index`: `None`
  - Official PDF link: `https://tile.loc.gov/storage-services/service/ll/usrep/usrep573/usrep573041/usrep573041.pdf`
- **`docs/data/cfr/bycase/ae.json`**: `[['8', '204', 17, ['204.1', '204.2', '204.5']], ['22', '42', 5, ['42.51', '42.53', '42.62', '42.81']], ['22', '40', 4, ['40.1']], ['8', '245', 1, ['245.1']]]`
- **Title / Authority index**: All four parts (`8/204`, `8/245`, `22/40`, `22/42`) exist in `t8.json` / `t22.json` and `auth/`.
- **Existing `data/reg_treatment.json`**: Not present (`RT` has 6 circuit immigration cases on `8/204` or `8/245`, none involving *Scialabba*).

#### Opinion Verification & `3–2–1–3` Fractured Split
- **Vote (`supremecourt.gov/docketfiles/12-930.htm`; Cornell LII)**: **5–4 Judgment (Reversed and remanded `695 F.3d 1003` (9th Cir. en banc)), with NO majority opinion**:
  1. **Plurality (3 Justices)**: Kagan, J., announced the judgment of the Court and delivered an opinion joined by Kennedy and Ginsburg, JJ. (`Chevron` deference owed to the BIA's precedential adjudication in *Matter of Wang*, `25 I. & N. Dec. 28 (2009)`, because `"Janus-faced"` `8 U.S.C. § 1153(h)(3)` creates an internal tension between its sweeping first clause and narrower `"automatic conversion"` second clause).
  2. **Concurrence in the Judgment (2 Justices)**: Roberts, C.J., joined by Scalia, J. (explicitly **rejecting** the plurality's theory that agencies receive *Chevron* deference to resolve direct statutory contradictions — *"Direct conflict is not ambiguity... Chevron is not a license for an agency to repair a statute that does not make sense"* — but concurring under *Chevron* Step 2 because the first clause confers no relief and Congress did not speak clearly to which petitions can be automatically converted).
  3. **Dissent (1 Justice)**: Alito, J. (`573 U.S. at 79–83`; `p. 80` via `USREPORTS-573-41.pdf#page=40` confirmed by stand-in check and Cornell LII snippet): Argued `§ 1153(h)(3)` requires conversion **when an appropriate category exists** (if no appropriate category exists, the agency need not convert), and reasoned that because the respondent parents had become LPRs and filed new `F2B` petitions, an appropriate category existed for their aged-out children.
  4. **Dissent (3 Justices)**: Sotomayor, J., joined by Breyer, J., and joined by Thomas, J. **except as to footnote 3** (arguing `§ 1153(h)(3)` coherently affords relief and priority-date retention to all aged-out derivative beneficiaries; Thomas declined fn. 3's discussion of deference for direct statutory conflicts).

#### Agency Action Actually Adjudicated vs. `bycase` Background Regulations
- **Subject of review**: A **BIA precedential adjudication** — ***Matter of Wang*, `25 I. & N. Dec. 28 (BIA 2009)`** — interpreting `8 U.S.C. § 1153(h)(3)` (Child Status Protection Act § 3), NOT a challenge to the validity of any CFR regulation.
- **Role of CFR citations in `bycase/ae.json`**:
  - `8 C.F.R. § 204.2(i)(1)–(3) (2002)` ("Automatic conversion of preference classification"): **Cited by Kagan's plurality solely as settled background regulatory usage** confirming what `"automatic conversion"` meant when Congress enacted the CSPA in 2002 (no change in sponsor/petitioner). Never challenged or invalidated.
  - `8 C.F.R. §§ 204.1(a)(1), (b)`, `204.2(a)(2), (d)(2), (g)(2)`, `204.5(e)`, `245.1(g)(1)` and `22 C.F.R. §§ 40.1(a)(2)`, `42.51(b)`, `42.53(a)`, `42.62`, `42.81(a)`: Cited as background regulatory context only (`§§ 204.1, 204.2, 245.1, 40.1, 42.*` in Part I-A, `573 U.S. at 46–50`, Cornell LII pp. 4–6; **`8 C.F.R. § 204.5(e)`** — employment-based priority-date retention — appears on **`573 U.S. at 73` and `91`**, `USREPORTS-573-41.pdf` via stand-in check and Cornell LII/FindLaw search snippets, solely as background). None were challenged or adjudicated.

#### Later History (*Loper Bright* Caveat)
- Both the Kagan plurality (3 Justices) and Roberts concurrence (2 Justices) rested the judgment squarely on *Chevron* deference to the BIA's interpretation in *Matter of Wang*. Under *Loper Bright Enterprises v. Raimondo*, `603 U.S. 369 (2024)`, the *holding* of prior *Chevron* cases remains protected by statutory *stare decisis* (and there was already no 5-Justice majority rationale on *why* deference attached), though *Chevron* itself is overruled going forward for new or unreviewed agency statutory interpretations.

#### Access / Verification Gaps & Recommended Disposition
- **Gaps**: Read official Supreme Court docket `12-930`, Cornell LII Syllabus and Kagan plurality through Part III-A, Cornell LII/FindLaw search snippets (`Alito` `"If there is not an appropriate category"`, `8 CFR § 204.5(e)`), and the Harvard Law Review analysis (`128 Harv. L. Rev. 341`). Official `govinfo.gov` `USREPORTS-573-41.pdf` could not be browsed directly in this VM; exact U.S. Reports page pinpoints for Alito (`p. 80` via `#page=40`) and `§ 204.5(e)` (`pp. 73, 91`) are attributed to the stand-in check, and the full text of Roberts's concurrence and Alito's/Sotomayor's dissents were not read end-to-end.
- **Disposition**: **Exclude from `data/reg_treatment.json`**. *Scialabba* adjudicated a **BIA adjudication** (*Matter of Wang*) interpreting `8 U.S.C. § 1153(h)(3)`, not the validity of `8 C.F.R. pt. 204`, `pt. 245`, or `22 C.F.R. pts. 40, 42`. Including those CFR parts would misclassify statutory/adjudicative *Chevron* review as regulation review.

---

### 16. `2022/21-454` — *Sackett v. Environmental Protection Agency*, `598 U.S. 651` (`2023-05-25`) *(Boundary / Caution Check)*

#### Repository Metadata
- **`docs/data/scotus.js`**:
  - ID: `2022/21-454`, Citation: `598 U.S. 651`, Docket: `21-454`, Decided: `2023-05-25`
  - `ds`: Present, `h`: Present, `q`: Present, `tg`: `["admin"]`, `op-index`: `None`
  - Official PDF link: `https://www.supremecourt.gov/opinions/22pdf/598us2r28_hgcj.pdf`
- **`docs/data/cfr/bycase/05.json`**:
  `[['40', '230', 9, ['230.3']], ['33', '328', 4, ['328.3']], ['33', '320', 3, ['320.1', '320.4']], ['33', '331', 2, ['331.2', '331.7']], ['33', '209', 2, []], ['40', '19', 1, ['19.4']], ['40', '120', 1, ['120.2']], ['40', '125', 1, ['125.1']]]`
- **Authority/Title index gap**: `33/328` is **missing** from `docs/data/cfr/auth/33.json` (`None`) and `40/19` is **missing** from `docs/data/cfr/auth/40.json` (`None`).
- **Existing `data/reg_treatment.json`**: Not present.

#### Opinion Verification & Vote Breakdown
- **Vote (`598us2r28_hgcj.pdf`, Syllabus & pp. 651–728)**:
  - **9–0 in judgment**: All nine Justices agreed to reverse the Ninth Circuit (`8 F.4th 1075 (2021)`) and rejected EPA's `"significant nexus"` test as applied to the Sacketts' Priest Lake property.
  - **5–4 on the statutory `"waters of the United States"` / adjacent-wetlands test**:
    - **Majority (`598 U.S. at 657–684`, 5 Justices)**: Alito, J., delivered the opinion of the Court, joined by Roberts, C.J., and Thomas, Gorsuch, and Barrett, JJ. Held that `"waters of the United States"` encompasses only `"relatively permanent, standing or continuously flowing bodies of water"` (`Rapanos` plurality) and only those wetlands `"with a continuous surface connection to bodies that are 'waters of the United States' in their own right, so that they are 'indistinguishable' from those waters"` (`598 U.S. at 684`).
    - **Concurrence (`p. 684`)**: Thomas, J., joined by Gorsuch, J. (writing separately on Commerce Clause / `"navigable"` limits).
    - **Concurrence in the judgment (`p. 710`)**: Kagan, J., joined by Sotomayor and Jackson, JJ. (agreeing the Ninth Circuit's `"significant nexus"` application failed, while criticizing the majority's narrowing of `"adjacent"` to `"adjoining"`).
    - **Concurrence in the judgment (`p. 715`)**: Kavanaugh, J., joined by Sotomayor, Kagan, and Jackson, JJ. (rejecting the `"significant nexus"` test while objecting that the Court's `"continuous surface connection"` test narrowed `"adjacent"` wetlands to `"adjoining"` wetlands contrary to statutory text and history).

#### Boundary / Caution Analysis: Why *Sackett* Is Not a Simple Facial Rule Vacatur
1. **Procedural posture & 2008 regulation vs. `"significant nexus"` guidance (`598 U.S. at 662–663, 667`)**:
   - The Sacketts sued under the APA (`5 U.S.C. § 702`) to set aside an **EPA administrative compliance order** (`33 U.S.C. § 1319(a)`), not in a facial rulemaking challenge. After *Sackett v. EPA*, `566 U.S. 120 (2012)` (*Sackett I*, APA reviewability), the case returned on the merits of that compliance order.
   - **Distinction between the 2008 regulation and post-*Rapanos* guidance**: At the time of the order, the codified pre-2015 regulation defined `"waters of the United States"` broadly (`40 C.F.R. § 230.3(s)(3), (7) (2008)`) and defined `"adjacent"` to mean `"bordering, contiguous, or neighboring"` (`§ 230.3(b)`), whereas the `"significant nexus"` standard applied to the Sacketts' property came from the **Corps/EPA post-*Rapanos* guidance documents** (`2007 Guidance` / `2008 Guidance`), which instructed field agents to assert jurisdiction over wetlands adjacent to non-navigable tributaries when they possessed a `"significant nexus"` (`598 U.S. at 662, 667`).
   - **The 2023 Rule itself was not before the Court**: As EPA and the Army expressly recorded in the September 8, 2023 Conforming Rule (`88 Fed. Reg. 61964, 61965`): *"While the 2023 Rule was not directly before the Court, the Court considered the jurisdictional standards set forth in that rule."*
2. **Part IV deference request & rejection (`598 U.S. at 679–684`; Syllabus `(c)`, p. 655; `598us2r28_hgcj.pdf#page=30`)**:
   - In **Part IV's introduction** (`598 U.S. at 679`, Syllabus `(c)` p. 655), EPA asked the Court to defer to its January 18, 2023 Rule (`88 Fed. Reg. 3004`, `33 C.F.R. § 328.3`, `40 C.F.R. § 120.2`), which incorporated `"significant nexus"` and the `"neighboring"` definition of `"adjacent"`.
   - The Court **rejected that deference request in Part IV-A** (`598 U.S. at 679–681`, confirmed on `598us2r28_hgcj.pdf#page=30` via stand-in check and Syllabus `(c)(1)` p. 655 directly read in `598us2r28_hgcj.pdf`), holding that EPA's interpretation is inconsistent with the CWA's text and structure and lacks the clear congressional authorization required under federalism/property clear-statement and criminal-vagueness principles (`Bond`, `Cowpasture`, `McDonnell`, `Skilling`). In Part IV-B (`pp. 681–683`), the Court rejected EPA's `§ 1344(g)(1)` congressional-ratification and ecological-policy arguments.
   - **Statutory holding and agency response (not formal rule vacatur)**: Because *Sackett* was a compliance-order suit and the 2023 Rule itself was not before the Court, the Court did not enter a formal vacatur order against `40 C.F.R. § 230.3` or the 2023 Rule; rather, its **statutory holding** under `33 U.S.C. §§ 1362(7), 1344(g)(1)` foreclosed the `"significant nexus"` test and non-adjoining-wetlands coverage, prompting EPA and the Army to issue the September 8, 2023 Conforming Rule (`88 Fed. Reg. 61964`) amending `33 C.F.R. § 328.3` and `40 C.F.R. § 120.2`.
3. **`bycase/05.json` Target vs. Noise Breakdown**:
   - **Substantively implicated WOTUS definitions**: `40/230` (`230.3` historical pre-2015 definition applied in Sacketts' order; now cross-references `§ 120.2` at `230.3(o)`), `33/328` (`328.3` Corps WOTUS definition), `40/120` (`120.2` EPA WOTUS definition in the 2023 Rule).
   - **Pure background / statutory-context noise (must EXCLUDE)**: `33/320` (`320.1, 320.4`), `33/331` (`331.2, 331.7`), `33/209`, `40/19` (`19.4` civil penalty inflation adjustment), `40/125` (`125.1` NPDES context).

#### Later History (2023–2026)
- **Conforming Rule (`88 Fed. Reg. 61964`, Sept. 8, 2023, eff. Sept. 8, 2023)**: EPA and the Department of the Army invoked APA good cause (`5 U.S.C. § 553(b)(B)`) without notice-and-comment to amend `33 C.F.R. § 328.3` and `40 C.F.R. § 120.2` (`(a)(1)(iii), (a)(3)–(5), (c)(2), (c)(6)`), deleting `"significant nexus"` and interstate-wetlands references and redefining `"adjacent"` as `"having a continuous surface connection"`. (Note `88 Fed. Reg. 61965 n. 1`: the 2023 Rule had already been preliminarily enjoined in 27 states prior to *Sackett*.)
- **2025–2026 Rulemaking**: Following March 2025 agency `"continuous surface connection"` field guidance, EPA and the Army published a Notice of Proposed Rulemaking on November 20, 2025 (*Updated Definition of "Waters of the United States"*, `90 Fed. Reg. 52498`, Doc. `2025-20402`), proposing further narrowing of `33 C.F.R. § 328.3` and `40 C.F.R. § 120.2`, followed by a Supplemental NPRM on September 9, 2026 (`91 Fed. Reg. 57284`, Doc. `2026-18317`) soliciting comment on perennial/dry-spell alternatives for `"relatively permanent"` and `"continuous surface connection"`.
- **Deference status**: Decided purely on statutory text and structural/clear-statement canons (*SWANCC*, *U.S. Forest Service v. Cowpasture*) without *Chevron* deference (`598 U.S. at 679–684`).

#### Access / Verification Gaps & Recommended Disposition
- **Gaps**: Read official PDF `598us2r28_hgcj.pdf` pp. 1–20 directly via `google:browse` (complete Syllabus `pp. 651–655` + Majority `pp. 657–669`, covering `40 C.F.R. § 230.3(b), (s)` vs. `2007/2008 Guidance` and Syllabus `(c)` summary of Part IV), full `88 Fed. Reg. 61964`, current `40 C.F.R. § 230.3` on `ecfr.gov`, and search/official snippets for `pp. 676–684`, concurrences (`pp. 684, 710, 715`), `90 Fed. Reg. 52498`, and `91 Fed. Reg. 57284`. Pages `670–728` of `598us2r28_hgcj.pdf` (`#page=30` / `p. 679` Part IV intro vs. IV-A boundary) were truncated by `google:browse` and are attributed to the stand-in check alongside Syllabus `(c)` (`pp. 655, 679–683`).
- **Disposition**: **Boundary / Hold.** Keep *Sackett* as a boundary case. Under the strict *Chevron*/*reg_treatment* criteria in `PLANS/admin-law-search.md` (direct facial/as-applied rule-validity rulings), *Sackett* was an **APA compliance-order challenge**, and the 2023 Rule (`88 Fed. Reg. 3004`) itself was not before the Court. If the owner later chooses to represent *Sackett* in `data/reg_treatment.json` (on `40/230`, `33/328`, `40/120` — **never** on `33/320`, `33/331`, `33/209`, `40/19`, `40/125`), it requires: (1) adding `33/328` to `docs/data/cfr/auth/33.json` first (currently `None` in `auth/33.json`), (2) explicitly labeling it as a compliance-order statutory ruling (not formal rule vacatur) that foreclosed `"significant nexus"` / non-adjoining-wetlands coverage and led to the Sept. 8, 2023 Conforming Rule (`88 Fed. Reg. 61964`), and (3) documenting the ongoing 2025–2026 WOTUS rulemaking (`90 Fed. Reg. 52498`; `91 Fed. Reg. 57284`) in `later`.

---

## Summary of Repo Actions & Verification

- **Files modified/created**: `PLANS/antigravity-sc-reg-proof-3.md` only (`ops/Storyboard.txt`, `HANDOFF.md`, `data/`, `docs/`, `scripts/`, and `tests/` left untouched).
- **Recommended next step for coordinator/owner**: Decide whether to include *Heckler* (with `app. 2` / `404.1569` handling), add *AT&T* (mixed `v`/`u` on `47/51` with `§ 201(b)`-jurisdiction caveat on pricing/state-review rules) and *Chemical Manufacturers* (`u` on `40/403` only, with `33 U.S.C. § 1311(n)` in `later`), and confirm keeping *Gonzales v. Oregon*, *Scialabba*, and *Sackett* (or fixing `auth/33.json` if adding *Sackett* as a boundary entry) outside direct CFR-rule entries in `data/reg_treatment.json`. If adding entries locally, run `python scripts/reg_treatment.py build` against local `data/raw/` so every quote passes verbatim opinion checks.
