# Practical research guides (Duet, Dec 22, 2026)

Storyboard: new feature ideas 4. Owner's go-ahead Dec 22 ("yes you can start on those"); he reads each guide before it
goes live.

## What is on main

- Four guides, all `"status": "draft"`:
  1. `constitutional-litigation`: Bringing a federal constitutional claim (9 steps: the right and state action, the cause
     of action, jurisdiction and standing, immunities, abstention and Heck, deadlines, pleading and Rule 5.1 notice,
     preliminary injunctions, fees).
  2. `appellate-jurisdiction`: Appeals and Supreme Court review (7 steps: finality, interlocutory routes, the notice of
     appeal and its deadline, habeas certificates, the jurisdictional statement, sections 1254/1257, the cert petition).
  3. `exhaustion`: Exhaustion (4 steps: none for ordinary section 1983 suits, the PLRA, habeas, federal agencies).
  4. `preservation`: Preserving issues for appeal (8 steps: objections, evidence, instructions, Rule 50, plain error, the
     opening brief, Supreme Court review of state judgments, defaults carried into habeas).
- Text: `data/practice_guides.json` (written for the site, in plain words). Builder: `scripts/build_practice_guides.py`
  writes `docs/data/practice-guides.js` (29 KB).
- Page: `docs/app-practice-guides.js`, route `#/research-guides[/<id>]`, one line in `docs/app.js`'s router. Nothing on the
  site links to it.
- Tests: `node tests/practice-guides.cjs`, `python -m unittest tests/test_practice_guides.py`.

## How the owner previews

- All four: https://lexconstitutio.com/#/research-guides?preview=1
- One guide: https://lexconstitutio.com/#/research-guides/exhaustion?preview=1 (likewise `constitutional-litigation`,
  `appellate-jurisdiction`, `preservation`).
- Without `?preview=1` the page says "Page not found", so readers see nothing.

## Going live

1. Set a guide's `"status"` to `"approved"` in `data/practice_guides.json` and run `python scripts/build_practice_guides.py`.
2. Add links once at least one guide is approved (not done, so nothing points at drafts): a "Research guides" chip on the
   Guide page hero (`renderGuide` in app.js), a row in the Learning menu (site-menu.js), and a navKey entry
   `'research-guides': 'quiz'` in app.js so the Learning tab lights up. Remove the "not linked" check at the end of
   `tests/practice-guides.cjs` then.
3. Browser check at desktop and phone width, light and dark (not done: the cloud session has no browser).

## Sources and checks

- Every reference is a token the builder checks: cases against `docs/data/scotus-lite.js` (68 cases; the short name's
  first word must appear in the site's own name; citation and year come from the site, so recent cases show the site's
  S. Ct. cite where it has no U.S. page), doctrine pages against `doctrines-index.js`, Advanced sections against
  `advanced.js`, page links against a fixed list of routes, forms against FRAP's appended forms.
- Statutes read Dec 22 on govinfo.gov (U.S. Code, 2024 edition): 5 U.S.C. 702, 704, 706; 28 U.S.C. 1253, 1254, 1257, 1291,
  1292, 1331, 1343, 1651, 2101, 2107, 2244, 2253, 2254, 2403; 42 U.S.C. 1983, 1988, 1997e.
- Federal Rules read in the same GPO package (title 28 appendix; Criminal Rules from title 18 appendix): FRAP 3, 4, 22, 28,
  Forms 1A, 1B, 4; FRCP 5.1, 8, 12, 23(f), 46, 50, 51, 54(b), 65; FRE 103; Fed. R. Crim. P. 51, 52.
- Rules of the Supreme Court: the 2026 Rules PDF on supremecourt.gov (Rules 10, 13, 14, 15, 39) and the March 2026 guide for
  in forma pauperis petitioners. The Court posted proposed revisions in December 2026 (mostly filing format and copies);
  the guides avoid copy counts and format details and tell readers to check the current Rules.
- Case holdings are stated from the opinions as the Court decided them; no case is cited that isn't on the site.
- Links to rules use the code reader's own form (`#/code/28a/Civil-51/c`, `#/code/18a/Crim-52/b`); FRAP forms link to the
  official GPO text because the site doesn't show the forms. Supreme Court Rules link to the Rules book on the Rules &
  guides shelf (its chapters couldn't be read from the cloud, so the link goes to the book's cover).

## For the owner to decide

- Read each guide; change wording in `data/practice_guides.json` or tell Duet what to change.
- Whether to add more guides later (ideas: removal to federal court, Rule 11 and sanctions, the state-court route for
  federal claims, amicus briefs).
