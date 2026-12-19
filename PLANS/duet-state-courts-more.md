# State courts: eight more states (after the Illinois pilot)

Storyboard content item 1 / roadmap C.1, second step. Built in Claude Duet on 2026-12-19; branch `duet/state-courts-more`,
stacked on `duet/state-cases-pilot` (PR #50). Merge after #50.

## What this adds

Settings, constitution patterns and tests so the PC can build eight more state high courts exactly as it builds Illinois.
No data: the cloud session can't reach CourtListener's bulk-file host, so every state's real build is a PC step, as for #50.

| Key | Court | CourtListener id | Bluebook | Official reporter | Public-domain cite | Constitutions |
| --- | --- | --- | --- | --- | --- | --- |
| ma | Supreme Judicial Court of Massachusetts | `mass` | Mass. | Mass. | none | 1780 (in force) |
| nh | Supreme Court of New Hampshire | `nh` | N.H. | N.H. | none | 1776, 1784 |
| vt | Supreme Court of Vermont | `vt` | Vt. | Vt. | `2011 VT 12` (from 2003) | 1777, 1786, 1793 |
| nj | Supreme Court of New Jersey | `nj` | N.J. | N.J. | none | 1776, 1844, 1947 |
| va | Supreme Court of Virginia | `va` | Va. | Va. | none | 1776 … 1902, 1971 |
| ga | Supreme Court of Georgia | `ga` | Ga. | Ga. | none | 1777 … 1976, 1983 |
| sc | Supreme Court of South Carolina | `sc` | S.C. | S.C. | none | 1776 … 1868, 1895 |
| de | Supreme Court of Delaware | `del` | Del. | Del. (to 1966) | none | 1776, 1792, 1831, 1897 |

The court ids, names and Bluebook strings were checked against CourtListener's courts API
(`www.courtlistener.com/api/rest/v4/courts/<id>/`, no key needed) on 2026-12-19. CourtListener's search and cluster
APIs need a key, and its robots.txt answered 403 to this session, so no decision text was sampled here.

### Why these eight

All eight have their constitution on the site twice: the founding-era text in the library ("The First State Constitutions,
1776–1780": Virginia, New Hampshire, New Jersey, Delaware, Georgia, Vermont, South Carolina, Massachusetts) and the
current text in the state code readers (`#/code/<st>cons`). Massachusetts's 1780 constitution is still in force. In fact
47 states have a current constitution in the code readers (all but California, D.C., New York and Texas show one as
`const` in `usc/data/states.js`), so any other state can follow the same way.

## How it works

- `STATES` in `scripts/build_state_cases.py` gains `rep` (official reporters), `pd` (public-domain court code), `years`
  (the state's constitutions), `current` (the one in force) and, for Massachusetts and Virginia, `polity` ("Commonwealth").
  Illinois gets `rep`, `pd` and `years` with the values the pilot hard-coded; its filter is unchanged (rules 3).
- `const_rx(st)` writes each state's named-reference pattern from those settings: "Mass. Const.", "N.H. CONST.",
  "Massachusetts Constitution", "Georgia's constitution", "Constitution of the State of New Jersey", "constitution of this
  Commonwealth", "State Constitution", "Constitution of 1902", plus a few named extras ("Declaration of Rights" for
  Massachusetts, "Virginia Bill of Rights"). Illinois keeps its hand-written pattern.
- `STPROV`: constitutions not numbered by article and section get their own provision forms, each a named reference too:
  - Massachusetts: "art. 14 of the Declaration of Rights" -> `pt. 1, art. 14`; "Part II, c. 1, § 1, art. 4" ->
    `pt. 2, c. 1, § 1, art. 4`; "art. 89 of the Amendments" -> `amend. art. 89`
  - New Hampshire: "Part I, Article 19" -> `pt. I, art. 19` (articles like 2-a kept)
  - Vermont: "Chapter I, Article 11" -> `ch. I, art. 11`; "Chapter II, § 28" -> `ch. II, § 28`
  - New Jersey: "Article I, Paragraph 7" -> `art. I, ¶ 7`; "art. VI, § 2, ¶ 3"
  - Georgia: "Art. I, Sec. I, Par. XIII" -> `art. I, § I, ¶ XIII`
  - Virginia, South Carolina, Delaware use the pilot's article-and-section search (`1.12` = art. I, § 12).
  An old constitution's year leads the label (`1902 4.52`, `1945 art. I, § I, ¶ II`); the current one's is left off.
  The page prints `<bb> Const.` before it: "Mass. Const. pt. 1, art. 14", "Va. Const. of 1902, art. IV, § 52"
  (Illinois keeps "Ill. Const. 1970, art. I, § 2").
- `best_cite` prefers, among citations of the same type, one in the state's official reporter: "21 Mass. 1" over the
  nominative "4 Pick. 1".
- `--index` writes `rep` and `pd` into each court's entry in `docs/data/state-courts.js`. The page (`docs/app-state-courts.js`)
  reads them for the Bluebook form: the official reporter names the court ("429 Mass. 1 (1999)"), a regional one needs it
  ("700 A.2d 1 (Del. 1997)"), a public-domain cite has no year ("2011 VT 12"). Data built before this PR has neither field and
  falls back to Illinois's values.
- With more than one state built, `#/state-courts` lists the states and the case page's breadcrumb goes to
  `#/state-court/<st>` instead of `#/state-courts`.
- `docs/app-bluebook.js` reads the eight official reporters and N.E., N.E.2d/3d, A., A.2d/3d, S.E., S.E.2d.

## Checked here

- `python -m unittest tests.test_state_cases`: each state's settings; named references; one sample sentence per state and
  the provisions it yields; old-constitution years; a federal "Art. I, § 8" not taken as a state provision; citation choice;
  and the whole pipeline (`--extract`, `--flag`, `--shards`, `--index`) on six hand-written decisions in CourtListener's dump
  format for Massachusetts and Delaware (the Appeals Court and an unpublished decision left out, the headnote field never
  read, a contract case not flagged, "GANTS, C.J." read as Chief Justice Gants, a cited-by link, the regional cite kept for
  Delaware). `tests.test_state_materials` and `tests.test_cfr` still pass.
- `node tests/state-courts.cjs`: provision labels, Bluebook citations for all the new reporters, the Illinois fallback.
- jsdom run of the real `index.html` on that sample output (served locally): the two-state landing page, the Massachusetts
  court page and decade switch, a case page (provisions, Cited by, breadcrumb, "Copy citation" giving "Commonwealth v. Early,
  429 Mass. 1 (1999)") and a Delaware case ("Doe v. State, 700 A.2d 1 (Del. 1997)"). The sample data was deleted afterwards.
- Not checked: real text from any of the eight courts (filter quality, counts, sizes), and a real browser.

## Size

Illinois came to about 6.5 MB of index files on the earlier text. The eight courts together may add several times that to
`docs/`, which is already over GitHub Pages' 1 GB limit. Build and commit one state at a time and check the size; if the
index files belong on R2 with the rest, that is part of the R2 move Claude Code owns.

## PC steps (after #50's own steps, per state)

For each of `ma nh vt nj va ga sc de` (Massachusetts first: it has the most constitutional decisions to show):

1. `python scripts/build_state_cases.py --all <st> --workers 8` (the dumps from #50's step 1 are reused; one pass over each
   dump per state, so this is the slow part).
2. `python scripts/build_state_cases.py --sample <st> 60`, then read `data/raw/statecourts/<st>/flag_sample.md`. Watch for
   provisions read wrongly (a federal article taken as the state's, a wrong year) and adjust `STPROV`/`STATES` if needed.
3. `python scripts/r2_opinions_sync.py state`
4. Commit `docs/data/state-courts.js` and the `docs/data/state-court-index/<st>-*.js` and `docs/data/state-court-cite/<st>-*.js`
   files, then `sh scripts/stamp.sh` and `python scripts/fix_text.py`.
5. Open `#/state-courts`, the court, and one case's Opinion tab.

## Next steps (not started)

- Link state constitution provisions to the code readers (`#/code/<st>cons/...`; keys are described in
  `scripts/state_constitutions.py`: "II-8" = art. II, § 8, with per-state modes for Massachusetts, New Jersey, Georgia,
  Vermont). Left alone here because the Illinois constitution stream may do the same for Illinois.
- The other states: a `STATES` entry each, plus `STPROV` forms where the constitution isn't numbered by article and section.
- Intermediate appellate courts (`massappct`, `njsuperctappdiv`, ...), constitutional decisions only.
