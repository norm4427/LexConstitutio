# Duet: federal local rules and jury instructions, next circuits

Branch `duet/federal-rules-next`. Storyboard, new feature ideas, item 5. Follows PLANS/federal-local-rules.md. December 22, 2026.

## Jury instructions: Fifth, Sixth and Tenth Circuits
Checked who wrote each set, from the courts' own pages and front matter, before any text goes on the site.

| Circuit | Who wrote it | Terms | Result |
|---|---|---|---|
| Fifth (criminal, 2024) | Committee on Pattern Jury Instructions of the circuit's District Judges Association: 21 district and magistrate judges; a federal defender and an AUSA ex officio; Prof. Susan Klein (Texas) as recorder, with a faculty assistant | No notice in the court's posting | Link |
| Fifth (civil, 2020 and 2024 trademark chapter) | Civil committee of the same association; Prof. Lonny Hoffman (Houston) as reporter in 2014; nearly 100 judges, attorneys, professors and students took part | The PDF carries a publisher's order number and customer line | Link |
| Sixth (criminal, through May 29, 2026) | Pattern Criminal Jury Instruction Committee: four district judges, three federal defenders, four prosecutors, a private lawyer (Cox & Mazzoli) and Prof. Sarah Welling (Kentucky) as reporter | No notice. The introduction says they are suggestions whose content the court of appeals reviews case by case | Link |
| Tenth (criminal, 3d ed., revised August 18, 2026) | Criminal Pattern Jury Instruction Committee: three circuit and two district judges, the chief staff counsel, an AUSA, a federal defender, a private lawyer and Prof. Justin Marceau (Denver) as reporter | No notice, but the PDF carries a West order ("Mat #") number and West's customer line; the 2005 Judicial Council resolution says its approval is not adjudicative | Link |

All three fall under the rule the pilot used for the Third, Seventh and Eighth Circuits and for the Eleventh's civil chapters 1.6, 4 and 6-12: text written in part by people outside the court (a professor reporter, a private lawyer) or published by a commercial publisher stays a link. So none of the three gets text. Their notes in `data/federal-rules/courts.json` now say who wrote them, and `docs/data/fed-rules/index.js` was rebuilt with `--index-only`.

This was a judgment by precedent, not a new rule. If the owner decides that a judges' committee with a professor reporter is enough (the Fifth's criminal set is closest: judges only, the professor as recorder), the Fifth's criminal set is the one to read first.

## Circuit rules: the Tenth Circuit next
Chosen because its 2027 rules (in effect January 1, 2027, FRAP changes December 1, 2026) are one PDF with a memo of the changes, robots.txt allows /sites/ with a 10-second crawl delay, and the rules are the court's own (government works). `data/federal-rules/ca10.json` has the sources, terms and what the file looks like (read on screen, 209 pages: each FRAP rule, then "10th Cir. R. n" with parts n.1, n.2, sans-serif for the circuit's rules, a contents list with every part and page).

Reviewed by Claude Code on December 22, 2026: the drafters above were checked against the courts' own PDFs, and the rules PDF and memo were fetched from www.ca10.uscourts.gov, whose robots.txt allows it.

Next, for Duet: write the `ca10` reader in `scripts/build_federal_rules.py` (`pdftotext -bbox-layout`), the `#/code/local-rules/ca10` pages and tests. Stop the build if a part in the contents isn't found in the text. Say on the page that the rules take effect January 1, 2027. Leave out the federal rules' own text, as the Eleventh Circuit's pages do.

## Tenth Circuit rules, December 23, 2026 (branch `duet/federal-rules-ca10`)
Built from the two files Claude Code put in `handoff/ca10/` on `claude/project-thread-u1rsbn` (the 2027 rules and the clerk's memo of September 18, 2026), copied to `data/raw/fed-rules/ca10-rules.pdf` and `ca10-memo.pdf`.

- `python scripts/build_federal_rules.py --court ca10 --check` reads the rules, keeps only the circuit's own text (the federal rules are left out, as on the Eleventh Circuit's pages) and writes `docs/data/fed-rules/ca10-rules.js` (106 KB) and the `ca10` part of `index.js`. It keeps the Eleventh Circuit's part as it is, so the build needs no Eleventh Circuit PDFs. `--fetch` downloads both files again, 10 seconds apart, as the court's robots.txt asks.
- 37 groups under the federal rules, 104 numbered parts. The build stops if a part in the table of contents isn't found in the text, or the other way round. `--check`: 0 words of the circuit's text lost; the only words added are the "10th Cir. R." of each heading.
- Rule 35 is listed as transferred to Rule 40, with no text. Rules 26.1 and 32 have lettered parts only.
- Changed rules: the build compares each part with the court's 2026 rules (`previous` in ca10.json), ignoring punctuation and the way rules are cited, and stops if a rule in the clerk's memo shows no change. Added in Claude Code's review: the memo was sent out for comment and leaves out 15.3, which did change.
- Links: "10th Cir. R. n" and "Rule n.m" inside the text go to the group page, and the decisions, Code sections and federal rules the site has are linked as on the Eleventh Circuit's pages.
- Pages: `#/code/local-rules/ca10` and `#/code/local-rules/ca10/<FRAP number>`, from the same views as the Eleventh Circuit's (`docs/app-fed-rules.js`, `CIRCUITS`). `#/code/local-rules` now shows both circuits' cards. The appendices, forms and plans at the end of the court's PDF are not read; the page links to the PDF for them.
- Tests: `tests/test_federal_rules.py` gains a Tenth Circuit test (rows match the text, every part has its heading, the changed parts, links stay inside the rules). 9 tests pass.
- Checked by running the views in Node with the built data (lists, rule 46, rule 35, Eleventh Circuit rule 28 unchanged); not yet looked at in a browser.

For Claude Code: run `sh scripts/stamp.sh` if the full stamp is wanted (this branch ran `sh scripts/stamp.sh code`), and look at `#/code/local-rules/ca10` and `/ca10/46` at desktop and phone width. No R2 upload: the data is 106 KB. The handoff branch can be deleted once this merges.

## Sixth Circuit rules, December 24, 2026 (branch `duet/federal-rules-ca6`)
Jack, December 23: another circuit's rules, rules only, no jury instructions, skipping the Fourth Circuit and the other sites ruled out above. The Sixth was picked because its robots.txt allows /sites/ (10-second delay), its rules and internal operating procedures are the court's own, and they come in one PDF laid out like the Eleventh Circuit's. Claude Code fetched the PDF (`handoff/ca6/ca6-rules.pdf` on `claude/project-thread-hw3zbh`, not for merging), copied here to `data/raw/fed-rules/ca6-rules.pdf`.

- `python scripts/build_federal_rules.py --court ca6 --check` keeps each "6 Cir. R." and "6 Cir. I.O.P." under its federal rule, plus the supplemental (100s) and administrative (200s) rules, and leaves out the federal rules' text and the guide to electronic filing. It stops if an entry in the court's table of contents isn't found in the text. `--check`: 0 words lost, 0 added.
- 44 groups with text, 71 rules and procedures. Entries that are only "[Reserved]" are left out, and the 10 groups where everything is reserved (4, 7, 15.1, 16, 23, 28.1, 37, 43, 44, 48) have no page. Rule 38 keeps its "[Reserved]" heading because a committee note follows it; rule 35's two entries say they moved to 40.
- The court's own contents leave out 6 Cir. R. 3 (Dismissal for Nonpayment of Fees), 6 Cir. I.O.P. 28 (Briefs) and I.O.P. 104 ([Reserved]); the build prints them and keeps the first two.
- Dates: the cover says the rules were last amended July 13, 2026 and the procedures October 1, 2025; each page says so. The file prints no change history per rule.
- Links: "6 Cir. R. n" and "6 Cir. I.O.P. n" in the text go to the group page; FRAP, Code sections and decisions are linked as for the other circuits.
- Pages: `#/code/local-rules/ca6` and `/ca6/<FRAP number>` (and `/ca6/100`, `/ca6/200`), from the same views (`CIRCUITS.ca6` in `docs/app-fed-rules.js`). Rendered in Node with the built data; not looked at in a browser.
- Tests: a Sixth Circuit test in `tests/test_federal_rules.py`; 10 pass.

Checked December 24, 2026, on Jack's list (effective date, pending amendments, comparison with the Tenth Circuit):
- Effective date: the court's notice of July 13, 2026 says it "has adopted amendments to Sixth Circuit Local Rules 10(a)(1), 32(a), 25(f)(2), 46(c), and the Sixth Circuit Guide to Electronic Filing section 10.1" and names no other effective date, so the pages give July 13, 2026. The procedures were last amended October 1, 2025 (the file's cover). Under 6 Cir. R. 47 the court adopts after notice and comment; the March 25, 2026 draft took comments to June 25, 2026.
- The file holds the July changes: read on the notice's own pages (red new text, struck old text) for 10(a)(1), 25(f)(2) and 32(a), and the file has the new text and not the struck text. `ca6.json` keeps a phrase of each change's new text, and the build stops if the file lacks one. 46(c): the phrase is the "Chief Judge's Designees" heading from the March draft; the notice's pages for 46 were not read one by one.
- Pending: the court's notice of November 23, 2026 proposes changes to 6 Cir. R. 25(b)(2)(A), 27(g), 29, 30(d)(2), 31(c)(2), 34(c)(2), 34(d) and 40(e), 6 Cir. I.O.P. 28(c) and Guide 9.2, with comments due February 22, 2027 and no effective date. The pages show the rules in force and mark those groups "changes proposed" with a link to the notice. Read through a fetch, not on its marked pages, so which words would change was not checked. A BAP rules change took effect December 1, 2026; the BAP's rules are not on the site.
- Compared with the Tenth Circuit on main: the Tenth's build compares each part with the year before's rules, since its memo missed 15.3. The Sixth publishes no yearly set, and its earlier file isn't one the cloud can fetch, so the Sixth's check is the notice's new text instead. Not done: a word-by-word comparison with the pre-July file. If Claude Code wants it, the court's earlier PDF would need fetching on the PC; none is linked on the rules page.

Claude Code's review, December 28, 2026: the PDF is the one on the court's site that day. Both notices were read on their marked pages. 46(c)(4)-(13) matches the July notice word for word; the only change there is the renumbering of (4)-(12) as (5)-(13). None of the text proposed in November is in the file. The site now says "as amended July 13, 2026", since the notice gives no effective date. Fixed in the text: headings run into their first item (8, I.O.P. 40), lost bullets (11), a stray footnote (I.O.P. 1) and a stray reserved heading (36).

For Claude Code: look at `#/code/local-rules/ca6`, `/ca6/3` and `/ca6/200` at desktop and phone width; run the full `sh scripts/stamp.sh` if wanted (this branch ran `sh scripts/stamp.sh code`). No R2 upload: `ca6-rules.js` is 121 KB. The handoff branch can be deleted once this merges.

## Changed files
- `data/federal-rules/courts.json`: notes for ca5, ca6, ca10 jury sets.
- `data/federal-rules/ca10.json`: new, the next circuit's sources, terms and layout.
- `scripts/build_federal_rules.py`: `--index-only` puts courts.json's list and notes into `index.js` without the PDFs (the pilot's part stays as built).
- `docs/data/fed-rules/index.js`: rebuilt with `--index-only`; only the `jury` notes changed.
- `tests/test_federal_rules.py`: the three sets say who wrote them and have no text; ca10.json's sources are the court's own.
- `PLANS/federal-local-rules.md`: the reuse table and "Next".
- `docs/index.html`: `sh scripts/stamp.sh code`, then `python3 scripts/fix_text.py` (0 repairs).

## Checks
- `python3 -m unittest tests.test_federal_rules`: 8 tests pass.
- `#/code/jury` checked at desktop and phone width (Claude Code).
