# Clause crosswalk (brainstorm idea 8)

Built by Duet, Dec 20, 2026, branch `duet/clause-xwalk`. First of four stacked streams from the data-integration
brainstorm: 8 clause crosswalk, then 2 splits tied to clauses and doctrines, 3 statutory splits on U.S. Code pages,
9 clause pages as hubs.

## What it is

The site names a constitutional provision two ways: clause slugs (`commerce`, `due-process-14`) in the Annotated
Constitution panels, articles, drafting history and analogues; and constitution keys (`a1s8c3`, `am14s1`) in the
constitution text, circuit decisions and circuit splits. `docs/data/clause-xwalk.js` (23 KB) maps one to the other and
adds each clause's doctrines and Corner topics, so pages can link across without loading the 2 MB constitution.js.

- `c`: slug -> [key, name, location, doctrine ids, Corner topic ids]
- `u`: key -> slugs (Amendment I has five)
- `a`: alias key -> key (`a1s1` -> `a1s1c1`, `am14` -> `am14s1`)

## Sources

- Slugs, keys, names: `docs/data/constitution.js`.
- Doctrines: the clauses each doctrine page already lists under "The text" (`doctrine-texts.js`, picks in
  `scripts/doctrine_texts.py`), reversed. A narrower doctrine with no picks of its own inherits its parent's, as the
  doctrine page does.
- `data/clause_xwalk.json`: hand-checked additions and removals, and the Corner topics.

## For the owner to check

Additions (a clause plainly supports the doctrine, but no "The text" pick names it):
counsel and confrontation -> trial-rights; inferior-tribunals -> article-iii-courts, federal-jurisdiction;
appropriations, direct-taxes, origination -> spending-taxing; orders-resolutions -> legislative-veto;
define-punish, raise-armies, navy-clause, military-regulation, militia -> war-foreign-affairs;
twenty-first-section-2 -> dormant-commerce; twenty-fourth and twenty-sixth amendments -> voting.

Removals (inherited from a parent doctrine but not resting on this clause):
privileges-or-immunities: qualified-immunity, section-1983 (via state-action);
habeas and original-jurisdiction: Younger, Pullman, Rooker-Feldman, adequate state grounds (via federal-jurisdiction);
ninth-amendment: parental rights, marriage, abortion, intimacy, right to die (via substantive due process; the Ninth
Amendment's own picks stay); religious-test: religious funding and displays (via establishment).

Corner topics were chosen by hand from the 37 topics; 28 clauses have none (mostly procedural clauses such as the
Twentieth Amendment's sections).

## Page change

`#/corner/constitution?c=` now also takes a constitution key. Circuit decision pages and judge pages already linked
`?c=am4`, `?c=a1s8c3` and so on, which opened the page with no clause selected. A key with one clause now opens that
clause; a key with several (Amendment I, the Fifth and Sixth Amendments, XIV §1, Art. II §2 cl. 1-2) scrolls to the
text and marks it.

## Checks

- `node tests/clause-xwalk.cjs` (every clause, key, doctrine and topic exists; all 1,022 split keys resolve; the
  page's key resolver).
- No browser in the cloud session: check `#/corner/constitution?c=am4` (opens the Fourth Amendment panel) and
  `?c=am1` (marks Amendment I) on the PC preview before merging, desktop and phone width.
- `sh scripts/stamp.sh` and `python scripts/fix_text.py` (0 repairs); stamp changes to `docs/index.html` and
  `docs/data/asof.js` reverted as in the other Duet streams, so re-run the stamp when merging.
