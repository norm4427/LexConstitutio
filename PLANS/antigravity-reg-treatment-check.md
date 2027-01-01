# Antigravity Item 41: Audit of `data/reg_treatment.json` (`antigravity/reg-treatment-check`)

Scope: read-only audit of the existing `140` rulings in `data/reg_treatment.json` against local case, CFR, and citator identifiers before adding new rulings. No edits were made to `data/reg_treatment.json`, `scripts/reg_treatment.py`, or `docs/`.

## Summary Counts
- **Entries audited:** `140` in `data/reg_treatment.json` (`docs/data/reg-treatment.js` matches `1:1`, `built: 2026-12-28`).
- **Outcomes:** `67` upheld (`u`), `61` struck down in part (`p`), `12` struck down (`v`).
- **Courts:** `135` circuit decisions across 13 circuits (`40` `cadc`, `19` `cafc`, `19` `ca9`, `13` `ca3`, `10` `ca5`, `8` `ca6`, `5` `ca7`, `5` `ca10`, `5` `ca4`, `4` `ca2`, `3` `ca11`, `2` `ca8`, `2` `ca1`) + `5` Supreme Court (`sc`).
- **Local CFR title/part resolution:** `140 / 140` `(title, part)` pairs exist in `docs/data/cfr/t*.json` (`0` missing parts, `0` `RESERVED` parts).

## 1. Broken Case Identifiers (3 of 140)
All `5` Supreme Court IDs resolve in `docs/data/scotus.js` (`0` date/citation mismatches), and `132 / 135` circuit IDs resolve directly in `docs/data/circuit-index/<court>-<year>.js` (`0` date mismatches).

The remaining **3 circuit entries** use duplicate CourtListener cluster IDs that were deduplicated out of `docs/data/circuit-index/` and redirected in `data/circuit_doubles.json` / `docs/data/circuit-moved.js`:

| Index | Case | `court` / `date` | Listed `case` | Canonical target (`circuit-moved.js`) | Impact |
|---|---|---|---|---|---|
| `32` | *Contender Farms v. Department of Agriculture* (`9 CFR 11.25`) | `ca5` / `2015-02-19` | `2780541` | `ca5/2015/8442127` | Missing from `circuit-index/ca5-2015.js`; `reg_treatment.py` R2 lookup (`ca5/2015/2780541.js`) may miss canonical shard; `cfr/bycase` splits references across `2780541` and `8442127`. |
| `53` | *R.J. Reynolds Tobacco Co. v. FDA* (`21 CFR 1141`) | `cadc` / `2012-08-24` | `3066450` | `cadc/2012/807354` | Missing from `circuit-index/cadc-2012.js`; `site-data/ccit/cadc-2012.js` stores its citator record under `807354`, while `ccit-flags.js` lists `3066450`. |
| `92` | *Owner-Operator Independent Drivers Ass'n v. DOT* (`49 CFR 395`) | `ca7` / `2016-10-31` | `4316875` | `ca7/2016/8443010` | Missing from `circuit-index/ca7-2016.js`; `cfr/bycase` splits references across `4316875` and `8443010`. |

Additionally, **26 circuit entries** carry a reporter or slip-opinion `cite` in `data/reg_treatment.json` where `docs/data/circuit-index` currently has `""` (mostly recent `F.4th` citations such as `114 F.4th 744`, `7 F.4th 1110`, `120 F.4th 163`, `16 F.4th 867`, plus `697 F.3d 767` *Peck v. Thomas* and 2025–2026 docket strings `No. 24-1811`, `No. 25-1760`, etc.). Not broken, because `app-reg-treatment.js` renders the JSON string directly, but worth keeping in sync.

## 2. Duplicate / Multi-Entry Rulings
- **Exact duplicate `(court, case, title, part, sections)` entries:** `0`.
- **Same `(court, case, title, part)` with multiple rows (`2` pairs, `4` rows):**
  - `cadc/4528420` (*Utility Solid Waste Activities Group v. EPA*, `40 CFR 257`): `[0]` `257.101` and `[1]` `257.71` (distinct sections and holding quotes).
  - `cafc/4904204` (*Military-Veterans Advocacy v. Sec'y of Veterans Affairs*, `38 CFR 3`): `[6]` `3.2500` and `[7]` `3.155` (distinct sections and quotes; `[8]` covers `38 CFR 14.636`).
- **Same `(court, case)` across multiple CFR parts (`3` more cases, `6` rows):** `cadc/815697` (*Sierra Club v. EPA*: `40 CFR 52.21` & `51.166`), `ca9/10962962` (*Garcia Morales v. Blanche*: `8 CFR 208.33` & `1208.33`), `ca6/2678099` (*RL BB Acquisition*: `12 CFR 1002.2` & `202.2`).
- **Multiple cases addressing the same `(title, part, sections)` (`7` clusters, `16` rows):**
  - `8 CFR 245.1` (`3` rows): `ca7` (`2709572`, `p`) and `ca3` (`3210860`, `p`) invalidated paragraph `(i)`, while `ca8` (`218678`, `u`) upheld paragraph `(c)(6)`.
  - `42 CFR 418.309` (`2` rows): `ca9` (`212403`, `v`) and `ca5` (`212208`, `v`).
  - `8 CFR 1003.2` (`3` rows): `ca5` (`809381`, `p`) and `ca3` (`222431`, `p`) on paragraph `(d)`, plus `ca5` (`6620260`, `p`) on `(c)(3)`.
  - `29 CFR 531.56` (`2` rows): `ca9` (`4535981`, `u`, 2018) upheld the pre-2021 rule, while `ca5` (`10162593`, `p`, 2024) vacated the 2021 dual-jobs rule.
  - `47 CFR 64.1200` (`2` rows): `cadc` (`4379810`, `p`, `(a)(4)(iv)`) and `ca11` (`10320775`, `p`, `(f)(9)`).
  - `40 CFR 82` (`sections: []`, `2` rows): `cadc` (`4416825`, `p`, 2015 HFC rule) and `cadc` (`174208`, `p`, 2009 HCFC allowance transfers).
  - `20 CFR 718.305` (`3` rows): `ca3` (`4400134`, `u`), `ca4` (`2791110`, `u`), and `ca6` (`4495063`, `u`).

## 3. Partial Outcomes (`v` vs. `p`) and Empty `sections`
- **Convention mismatch on `outcome: "v"` (`5` of `12` entries):** `PLANS/duet-reg-treatment.md` notes `"v" on a whole part means the entire part was struck down. One rule within a part is "p"`, yet `5` `v` entries name a single section:
  - `[10]` *Los Angeles Haven Hospice* (`42 CFR 418.309`), `[11]` *Lion Health Services* (`42 CFR 418.309`), `[25]` *Free Speech Coalition* (`28 CFR 75.5`), `[32]` *Contender Farms* (`9 CFR 11.25`), and `[40]` *Michigan Academy* (`42 CFR 405.504`).
- **Empty `sections: []` (`24` of `140` entries: `7` `v`, `9` `p`, `8` `u`):**
  - On the site (`docs/app-reg-treatment.js`), empty `sections` falls back to a part-level link (`#/code/cfr/<title>/<part>`) and places no `.fr-chip` badge next to any section heading in the CFR reader.
  - `9` `p` entries lack section pins (`[24]` *Time Warner Cable* `47 CFR 76`, `[27]` *Renee v. Duncan* `34 CFR 200`, `[34]` *GPA Midstream* `49 CFR 192`, `[41]` *Zukerman* `39 CFR 501`, `[48]` *Mexichem Fluor* `40 CFR 82`, `[52]` *Southwestern Electric Power* `40 CFR 423`, `[65]` *Arkema* `40 CFR 82`, `[66]` *Daimler Trucks* `40 CFR 86`, `[72]` *Organized Village of Kake* `36 CFR 294`), alongside `7` `v` (`[18]`, `[20]`, `[38]`, `[53]`, `[54]`, `[57]`, `[61]`) and `8` `u` (`[92]`, `[99]`, `[102]`, `[106]`, `[107]`, `[114]`, `[115]`, `[120]`). Several reflect removed/renumbered former sections (`Former § 104.202`, `Former § 200.56`, `Former § 501.21`, `36 CFR 294.14(d)`).

## 4. Missing Local Inputs (Cannot Verify Offline)
1. **CFR section inventories (`statutes/cfr/part/{title}/{part}.js` on R2):** `docs/data/cfr/t*.json` lists only titles and parts, not section numbers, so `reg_treatment.py`'s `sections_of()` validation against current CFR sections cannot run locally without R2 access.
2. **Full opinion texts (`opinions.lexconstitutio.com/circuit/op/...` and `scotus/op/...` on R2):** circuit opinion shards and most SCOTUS opinion shards are stored on R2 (`LC_STORED`), so `reg_treatment.py`'s verbatim `quote` check (`opinion()`, `plain()`) cannot run locally.
3. **Workflow candidate dump (`admin-cites/treatment.json`):** produced by the "Administrative law search" GitHub Actions run and not committed to the repo.

## 5. Candidates for Hand Checking
1. **Subsequent-history flags & lower-court mapping check (highest priority):**
   - `[51]` *Prometheus Radio Project v. FCC* (`ca3/2016/8442708`, `2016-05-25`, `824 F.3d 33`, `47 CFR 73.3555`, `later: ""`): `circuit-index/ca3-2016.js` currently carries `rv: ["2020/19-1231", 3]` (*FCC v. Prometheus Radio Project*, 592 U.S. 414 (2021)) and `site-data/ccit/ca3-2016.js` flags `8442708` as `s: "r"` ("Reversed by the Supreme Court"). **Confirmed false positive on the 2016 ruling:** the official Supreme Court docket (`https://www.supremecourt.gov/docket/docketfiles/html/public/19-1231.html`) identifies the September 23, 2019 decision below, and the opinion (`https://www.supremecourt.gov/opinions/20pdf/19-1231_i425.pdf#page=2`, p. ii) reverses `939 F.3d 567`—which is `ca3/2019/4663473` (`2019-09-23`, No. 17-1107), not the 2016 `824 F.3d 33` decision (`ca3/2016/8442708`). **Do not label `ca3/2016/8442708` as reversed by `2020/19-1231`**; leave `data/reg_treatment.json` untouched on `later` for `8442708`, and leave the `rv` / `ccit` lower-court mapping repair (`8442708` -> `4663473`) for coordinated circuit/SCOTUS work.
   - `[82]` *Lissack v. Commissioner* (`cadc/9402324`, `2023-05-26`, `26 CFR 301.7623-2`, `outcome: "u"`, `later: ""`): `site-data/ccit/cadc-2023.js` flags `9402324` as `s: "r", p: 1` ("Vacated on other grounds, `__ S. Ct. __, 2024 WL 3259664`", citing `cadc/10033442`). Hand-check the post-*Loper Bright* GVR and remand outcome for `later`.
2. **Broken/moved cluster IDs (`[32]` `2780541`, `[53]` `3066450`, `[92]` `4316875`):** confirm R2 shard availability and migrate `case` to canonical IDs (`8442127`, `807354`, `8443010`) or teach `scripts/reg_treatment.py` to resolve `circuit-moved.js`.
3. **Partial vs. whole-part outcome labels:** review the `5` `outcome: "v"` entries with pinned sections (`[10]`, `[11]`, `[25]`, `[32]`, `[40]`) against the `v` vs. `p` convention, and check whether empty-section entries that do not note a removed former section (`[18]`, `[34]`, `[38]`, `[54]`, `[57]`, `[61]`, `[92]`, `[99]`, `[102]`, `[106]`, `[107]`, `[114]`, `[115]`, `[120]`) can be pinned to current CFR sections.
4. **Cross-circuit / temporal updates on shared sections:** `[19]` *Restaurant Law Center* vs. `[133]` *Marsh* (`29 CFR 531.56`), and `[139]` *Union Pacific v. FRA* (`No. 24-11444`, rehearing note in `PLANS/duet-reg-treatment.md`).

## Verification
- `python3 -m unittest -v tests.test_reg_treatment_links tests.test_reg_treatment`
- `node tests/admin-search.cjs`
