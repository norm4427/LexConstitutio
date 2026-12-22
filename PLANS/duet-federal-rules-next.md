# Duet: federal local rules and jury instructions, next circuits

Branch `duet/federal-rules-next`. Storyboard, new feature ideas, item 5. Follows PLANS/federal-local-rules.md. December 22, 2026.

## Jury instructions: Fifth, Sixth and Tenth Circuits
Checked who wrote each set, from the courts' own pages and front matter, before any text goes on the site.

| Circuit | Who wrote it | Terms | Result |
|---|---|---|---|
| Fifth (criminal, 2024) | Committee on Pattern Jury Instructions of the circuit's District Judges Association: 23 district and magistrate judges; a federal defender and an AUSA ex officio; Prof. Susan Klein (Texas) as recorder, with a faculty assistant | No notice in the court's posting; the same book is sold by West (2024 edition) | Link |
| Fifth (civil, 2020 and 2024 trademark chapter) | Not opened: www.lb5.uscourts.gov did not answer the fetch | Same committee | Link |
| Sixth (criminal, through May 29, 2026) | Pattern Criminal Jury Instruction Committee: four district judges, three federal defenders, four prosecutors, a private lawyer (Cox & Mazzoli) and Prof. Sarah Welling (Kentucky) as reporter | No notice. The introduction says they are suggestions whose content the court of appeals reviews case by case | Link |
| Tenth (criminal, 3d ed., revised August 18, 2026) | Criminal Pattern Jury Instruction Committee: three circuit and two district judges, the chief staff counsel, an AUSA, a federal defender, a private lawyer and Prof. Justin Marceau (Denver) as reporter | No notice, but the PDF carries a West order ("Mat #") number and West's customer line; the 2005 Judicial Council resolution says its approval is not adjudicative | Link |

All three fall under the rule the pilot used for the Third, Seventh and Eighth Circuits and for the Eleventh's civil chapters 1.6, 4 and 6-12: text written in part by people outside the court (a professor reporter, a private lawyer) or published by a commercial publisher stays a link. So none of the three gets text. Their notes in `data/federal-rules/courts.json` now say who wrote them, and `docs/data/fed-rules/index.js` was rebuilt with `--index-only`.

This was a judgment by precedent, not a new rule. If the owner decides that a judges' committee with a professor reporter is enough (the Fifth's criminal set is closest: judges only, the professor as recorder), the Fifth's criminal set is the one to read first.

## Circuit rules: the Tenth Circuit next
Chosen because its 2027 rules (in effect January 1, 2027, FRAP changes December 1, 2026) are one PDF with a memo of the changes, robots.txt allows /sites/ with a 10-second crawl delay, and the rules are the court's own (government works). `data/federal-rules/ca10.json` has the sources, terms and what the file looks like (read on screen, 209 pages: each FRAP rule, then "10th Cir. R. n" with parts n.1, n.2, sans-serif for the circuit's rules, a contents list with every part and page).

Not done: reading the PDF. This cloud session cannot connect to any uscourts.gov host (the network refuses them), and the builder needs the file itself (`pdftotext -bbox-layout`). Two ways to finish, for Claude Code to choose:
1. Fetch the files and let Duet write the reader: on the PC, from the repo root,
   ```
   mkdir -p data/raw/fed-rules
   curl -sSfL -A "Mozilla/5.0 (compatible; lexconstitutio.com build script)" -o data/raw/fed-rules/ca10-rules.pdf https://www.ca10.uscourts.gov/sites/ca10/files/clerk/2027Rules_Final_0.pdf
   sleep 10
   curl -sSfL -A "Mozilla/5.0 (compatible; lexconstitutio.com build script)" -o data/raw/fed-rules/ca10-memo.pdf https://www.ca10.uscourts.gov/sites/ca10/files/clerk/2027PublicRulesMemo.pdf
   ```
   then upload both to R2 under `raw/fed-rules/` on the public bucket (the cloud can read the r2.dev hosts) and say where. Duet then adds a `ca10` reader to `scripts/build_federal_rules.py`, the `#/code/local-rules/ca10` pages and tests in a follow-up PR.
2. Or write the reader on the PC, following the Eleventh Circuit's (`rule_contents`, `rule_texts`, `rule_blocks`), and stop if a part in the contents isn't found in the text.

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
- Not checked in a browser: `#/code/jury` at desktop and phone width, with the longer notes under the Fifth, Sixth and Tenth Circuits.
