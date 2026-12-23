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
