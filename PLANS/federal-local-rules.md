# Federal local rules and jury instructions

Pages: `#/code/local-rules` and `#/code/jury` (`docs/app-fed-rules.js`). Storyboard, new feature ideas, item 5. Checked December 22, 2026 (Fifth, Sixth and Tenth Circuit instructions and the Tenth Circuit's rules: December 22, 2026, by Duet).

## What is here
- **Every court's rules page**: 13 courts of appeals and 94 district courts, each linked to its own site (`data/federal-rules/courts.json`).
- **Jury instructions by circuit**: the set each circuit uses, with its edition, linked.
- **Pilot, Eleventh Circuit**: its circuit rules and internal operating procedures in effect December 1, 2026, and its civil and criminal pattern jury instructions as revised through October 2, 2026, with each instruction's change dates (`data/federal-rules/ca11.json`).

## Reuse terms
| Material | Terms | On the site |
|---|---|---|
| Court rules | Adopted by the judges of a federal court: government works (17 U.S.C. § 105) and edicts of government | Text (pilot), links elsewhere |
| Eleventh Circuit criminal instructions | Written by a committee of judges and court staff, adopted by the Judicial Council; no copyright notice seen | Text |
| Eleventh Circuit civil 1.1-1.5, 2, 3, 5 | Same | Text |
| Eleventh Circuit civil 1.6, 4, 6-12 | The 2013 preface thanks practicing lawyers and professors for the copyright, employment, Jones Act, RICO, securities and trademark chapters; 11 and 12 came later with no drafters named | Titles, dates and links only |
| Third Circuit | Professor reporters; bound volume from a commercial publisher | Link |
| Seventh and Eighth Circuits | Private lawyers on the committees or credited | Link |
| Ninth Circuit | The site answers scripts with empty pages | Link |
| First and Fourth Circuits | Sets kept by a district judge or district court, not the circuit | Link |
| Fifth Circuit (criminal, 2024) | Committee of the circuit's district judges; a law professor is its reporter, with a faculty assistant; a defender and a prosecutor sit ex officio; published by West. Civil set not opened (the circuit library's site didn't answer) | Link |
| Sixth Circuit (criminal) | Committee of district judges, AUSAs, federal defenders, a private lawyer (Cox & Mazzoli) and a law professor as reporter; the introduction calls them suggestions, not approved by the court | Link |
| Tenth Circuit (criminal, 3d ed.) | Committee of circuit and district judges, staff counsel, an AUSA, a federal defender, a private lawyer and a law professor as reporter; the PDF carries a West order number and customer-service line | Link |
| Second, D.C. and Federal Circuits | No circuit-wide set found | Note |

## Sites that turn scripts away
Do not fetch these: `ca4` (disallows Claude agents), `cacd` and `nvd` (disallow all), `txnd` (disallows AI agents), the Ninth Circuit instruction site. `ared`, `mowd` and `txsd` could not be reached, `vawd` has a broken certificate chain and `hid` needs a browser. The courts whose rules page could not be confirmed link to the court's front page (flag 0 in `courts.json`).

## Updating the pilot
1. Look at ca11.uscourts.gov for a new rules file (usually December, with addenda in between) or a new instructions file.
2. In `ca11.json`: change the addresses and `rules_effective`, set `checked`, and add the Council's date with the instructions it revised (`rev`) and added (`new`), from the resolution at the front of the PDF.
3. `python scripts/build_federal_rules.py --fetch --check`. It stops if an instruction or a circuit rule in the table of contents isn't found in the text, and names any instruction with missing words.
4. `python -m unittest tests.test_federal_rules`, then stamp.

## Next
More circuits' rules one at a time, each after reading its terms and robots file; then the busiest districts. Each needs its own reader, since the PDFs are laid out differently.

Next circuit: the Tenth (`data/federal-rules/ca10.json`): its 2027 rules take effect January 1, 2027, in one PDF with a memo of changes. Sources, terms and the file's layout are recorded there; the reader waits on the PDFs, which the cloud cannot fetch (PLANS/duet-federal-rules-next.md).

Jury instructions: the Fifth, Sixth and Tenth Circuits were checked on December 22, 2026 and stay as links, by the same rule as the Third, Seventh and Eighth (a professor reporter, private lawyers, or a commercial publisher). No other circuit has a set written by judges and court staff alone, so the Eleventh stays the only one with text.
