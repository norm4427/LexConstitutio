# Practical research guides (Duet, Dec 22, 2026)

Storyboard: new feature ideas 4. Owner's go-ahead Dec 22 ("yes you can start on those"); he reads each guide before it
goes live.

## Live (Dec 22, 2026)

The owner read the drafts and approved all four ("looks good, these can go live"). All four are `"status": "approved"`
and show at `#/research-guides` without `?preview=1`. Links: a "Research guides" page in the Learning section's Read group
(docs/site-menu.js; a tab and an All pages entry, not in the short dropdown), a chip on the Guide page's hero, and
`'research-guides': 'quiz'` in app.js so the Learning tab lights up.

1. `constitutional-litigation`: Bringing a federal constitutional claim (9 steps).
2. `appellate-jurisdiction`: Appeals and Supreme Court review (7 steps).
3. `exhaustion`: Exhaustion (4 steps).
4. `preservation`: Preserving issues for appeal (8 steps).

- Text: `data/practice_guides.json`. Builder: `scripts/build_practice_guides.py` writes `docs/data/practice-guides.js`.
- Page: `docs/app-practice-guides.js`, route `#/research-guides[/<id>]`.
- A new guide added later starts as `"draft"` and shows only with `?preview=1` until the owner approves it.
- Tests: `node tests/practice-guides.cjs`, `python -m unittest tests/test_practice_guides.py`, `node tests/site-menu.cjs`.
- Not done: a browser check at desktop and phone width, light and dark (the cloud session has no browser).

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

## Later

- More guides only if the owner asks (ideas: removal to federal court, Rule 11 and sanctions, the state-court route for
  federal claims, amicus briefs).
