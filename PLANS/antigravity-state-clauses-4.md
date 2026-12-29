# Item 34, Batch 4: Current State Constitutions (`OR`–`WY`) + State Picker

Branch: `antigravity/state-clauses-4` (stacked on `antigravity/state-clauses-3` / PR #538, which is stacked on PR #537 and PR #533)

## Summary
Added the final 11 current state constitutions in `data/state-const/reader-keys.json` order to complete all 50 states:
- **OR** (Oregon Constitution of 1859, as amended) — 47 checked matches (38 provisions)
- **PA** (Pennsylvania Constitution of 1968, as amended) — 44 checked matches (30 provisions)
- **RI** (Rhode Island Constitution of 1986, as amended) — 44 checked matches (31 provisions)
- **SD** (South Dakota Constitution of 1889, as amended) — 48 checked matches (34 provisions)
- **TN** (Tennessee Constitution of 1870, as amended) — 46 checked matches (34 provisions)
- **TX** (Texas Constitution of 1876, as amended) — 49 checked matches (35 provisions)
- **UT** (Utah Constitution of 1896, as amended) — 57 checked matches (39 provisions)
- **WA** (Washington Constitution of 1889, as amended) — 47 checked matches (38 provisions)
- **WV** (West Virginia Constitution of 1872, as amended) — 44 checked matches (29 provisions)
- **WI** (Wisconsin Constitution of 1848, as amended) — 40 checked matches (26 provisions)
- **WY** (Wyoming Constitution of 1889, as amended) — 57 checked matches (42 provisions)

Batch 4 adds **523 checked matches**. Total across all 50 states: **52 federal clauses**, **2,377 checked matches** (0 keyword-only), **1,686 state provisions**.
- `docs/data/state-federal-clauses.js`: 962,613 B (~941 KB)
- `docs/data/clause-parts/`: 149 files (2,057 KB)

## State picker & UI changes (last PR of item 34)
- Added `<select class="ach-st-pick">` inside `#acs-states-today` (`docs/app-clause-hub.js`, styled in `docs/styles-constitution.css`) whenever a clause has 6 or more states.
  - Options are sorted alphabetically by state name (with counts when a state has >1 provision), plus `"All N states (M provisions)"`.
  - Filtering shows matching cards even if they were previously inside `<details class="ach-st-more">`, updates an `aria-live="polite"` status line (`"Showing X of Y in State"`), and restores the default preview + `<details>` drawer when reset.
- Header subtitle switches to concise `"N states · today’s text"` when more than 12 states match (instead of listing 50 names inline).
- `<details class="ach-st-more">` summary toggles between `"Show N more"` and `"Hide N more"`.
- Styles follow `ops/DESIGN.md` tokens (`--sans`, `--ink`, `--ink-2`, `--ink-3`, `--bg`, `--line-2`, `--r`, `--accent`) with focus-visible outline.

## Notable state-specific details verified against official text
- **Reverse religious tests**: **TX `I-4`** (`"provided he acknowledge the existence of a Supreme Being"`) and **PA `I-4`** (`"who acknowledge the being of a God and a future state of rewards and punishments"`) both note unenforceability under *Torcaso v. Watkins*, 367 U.S. 488 (1961).
- **Veto overrides**: **TN `III-18`** and **WV `VII-14`** use **majority of elected members** (not two-thirds); **RI `IX-14`** uses **three-fifths of members present and voting**.
- **Slavery & involuntary servitude**: **RI `I-4`** flatly forbids slavery with no crime exception; **UT `I-21`** exempts lawful criminal justice administration; **TN `I-33`** (2022) prohibits slavery and clarifies inmate work.
- **Privacy**: **WA `I-7`** protects `"private affairs"` and home from invasion without authority of law.
- **Historical spelling / obsolete provisions**: **OR `I-5`** retains the 1859 spelling `"religeous [sic]"`; **PA `VII-1`** and **WY `VI-2`** still print age 21 (excluded from `twenty-sixth-amendment`); **TX `XVI-46`** is repealed (skipped).
- **Editor notes & skips**: Added `EDITOR_NOTES` patterns for `or`, `sd`, `wa`, `wv`, `wi` (strips `[1979 J.R. ...]` and appended case annotations), and `wy`; stripped TX `†` footnote daggers; skipped `or X-3`, `or I-44`, and `sd XXX-23` (2 keyword false positives).

## Upstream data reminder (from Batch 3)
- `data/raw/state-const-text/nm.json` (New Mexico R2 copy) still has 12 sections truncated mid-word/mid-sentence (documented in `PLANS/antigravity-state-clauses-3.md` / PR #538). Recommended as a separate re-fetch task.

## Verification
- `python3 scripts/build_state_federal_clauses.py --check`: passed (52 federal clauses, 2,377 checked, 0 keyword-only, 1,686 provisions, 50 states, 962,613 B).
- `node tests/state-federal-clauses.cjs`: passed (52 federal clauses, 50 states; fixed `relige?o` regex to `relig[ie]o`).
- `node tests/clause-data.cjs`: passed.
- `node tests/style-rules.cjs`: passed (38 stylesheets, 112 scripts).
- `sh scripts/stamp.sh code`: stamped `v=202612282002`.
- Real-browser check (`http://localhost:8090`, 1280x900 desktop & 390x844 mobile, light & dark) on `#/corner/constitution?c=` for `second-amendment`, `religious-test`, `fourth-amendment`, `presentment`, and `thirteenth-amendment`:
  - 0 console/page errors, 0 horizontal overflow, all `#/code/...` links valid, AI-checked labels on all cards, 0 leaked editor notes.
  - State picker tested with `wy`, `tx`, `or`, and reset `""`; `<details class="ach-st-more">` toggled `"Show 43 more"` ↔ `"Hide 43 more"`.
  - After the browser pass, sorted picker `<option>`s alphabetically by state name and swapped `CSS.escape` selector lookup for `.filter(el => el.dataset.st === st)`; re-ran `state-federal-clauses.cjs`, `clause-data.cjs`, `style-rules.cjs`, and `stamp.sh code`.

## Official sources added
- OR: https://www.oregonlegislature.gov/bills_laws/Pages/OrConst.aspx
- PA: https://www.palegis.us/statutes
- RI: https://www.rilegislature.gov/riconstitution/Constitution/ConstFull.aspx
- SD: https://sdlegislature.gov/Constitution
- TN: https://sos.tn.gov/
- TX: https://statutes.capitol.texas.gov/?link=CN
- UT: https://le.utah.gov/xcode/constitution.html
- WA: https://leg.wa.gov/state-laws-and-rules/washington-state-constitution/
- WV: https://www.wvlegislature.gov/wvcode/wv_con.cfm
- WI: https://docs.legis.wisconsin.gov/statutes/prefaces/toc
- WY: https://sos.wyo.gov/Forms/Publications/WYConstitution.pdf
