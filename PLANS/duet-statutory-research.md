# Duet stream: connected statutory research (acts of Congress)

Owner's request, Dec 21 2026: make the statute collection a connected research system: named acts and their aliases,
public laws and Statutes at Large, an act page for each law, cross-references both ways, statute-to-regulation links,
statutory history where the data supports it, search that understands how lawyers name statutes, an entity and
relationship model with provenance, federal first and built so the states can follow. No AI classification, no paid APIs,
no fragile scraping. This file records what was built, how, the decisions made without asking, the tests, the limits and
what is left.

Branch `duet/statutory-research`, one PR. Nothing here was looked at in a real browser (the cloud has none): see
"Browser check" below.

## What a reader gets

- **Acts of Congress** (`#/acts`, new tab in the U.S. Code tabs): a finder for 13,153 federal laws by name, nickname,
  initials or Pub. L. number, with letter chips and the 60 most-cited acts.
- **Act pages** (`#/act/<law>`, e.g. `#/act/pl-92-318`, `#/act/pl-111-148`, `#/act/1871-04-20-ch22`), and **part pages**
  for titled parts (`#/act/pl-92-318/title-ix`, `#/act/pl-88-352/title-vii`). Tabs:
  - Overview: every name the law goes by, each with where the name comes from (the Code's short-title note, or the hand-kept
    list with its source); where the act sits in the Code (sections it is the base law of, sections it added to other
    acts, sections restated or derived from it); the act as enacted (date, Congress, Pub. L. or chapter, Statutes at Large
    cite with a GovInfo link to the enacted text, Congress.gov link for Pub. L. 104 on); legislative history when the
    site's GovInfo file for that law is on the mirror; laws that amended it since; top regulations; most-cited sections.
  - Sections: a crosswalk table, act section → U.S. Code section, grouped by title of the act, with "derived from" notes
    for sections the Code revised or restated; sections it added to other acts; sections set out as notes.
  - Amendments: a dated timeline of the laws that amended the act's sections, and which sections each changed.
  - Regulations: CFR parts the Parallel Table of Authorities lists under the act's sections, grouped by CFR title with the
    agency, and live Federal Register documents for the top parts, each labelled by legal effect ("Final rule: binding once
    effective", "Proposed rule: not binding", "Notice: not binding"). Guidance is never shown as law.
  - Cases: court decisions citing the act's most-cited sections (Supreme Court and courts of appeals, with a filter).
  - Articles: law review articles citing the act's sections (the existing article-statute index).
- **"Part of" panel on every U.S. Code section page** (`#/code/20/1681`): the act and act section the section comes from,
  the titled part ("Title IX of the Education Amendments of 1972"), the law that added it to another act (47 U.S.C. 230:
  added to the Communications Act of 1934 by § 509 of the Telecommunications Act of 1996), and for restated sections the law
  they were derived from (42 U.S.C. 1983: R.S. § 1979, derived from the Civil Rights Act of 1871, § 1).
- **Public law citations become links**: in source credits, amendment notes and the section text, "Pub. L. 92–318" opens the
  act page instead of leaving the site (GovInfo links in section text are rewritten to the act page; the act page itself
  links out to the enacted text).
- **Search**: site search and Code search now have an "Acts of Congress" group. Popular names, nicknames and initials
  (Title IX, Obamacare, ACA, PPACA, HIPAA, RFRA, SOX, Dodd-Frank, Sherman Act, APA, Section 1983, Section 230), full short
  titles ("civil rights act of 1964" puts the 1964 act first) and Pub. L. citations ("Pub. L. 92-318", "P.L. 111-148")
  all resolve. A U.S. Code citation in any form (42 USC 1983, 42 U.S.C. § 1983) also lists the Code section itself. An
  exact act name scores 97, just under a Major statutes record (98.7-100) of the same name, so the hand-written statute
  pages keep the best-guess slot and the act page comes next.

## How it is built (reproducible, no network at build time)

`scripts/build_acts.py` reads only files the U.S. Code build already makes on the PC:

| Input | Made by | Used for |
|---|---|---|
| `data/raw/uscode/shards/<T>/<n>.js` (section `src`, `notes`, `h`, `st`) | `build_uscode.py` from the Law Revision Counsel USLM release | source credits, short-title notes, derivation notes |
| `docs/data/usc/t<T>.js`, `titles.js` | `build_uscode.py` | Code order and headings |
| `docs/data/usc/cc.js`, `hist-index.js` | `build_usc_cites.py`, `build_usc_history.py` | citing-case counts, which sections have dated versions |
| `docs/data/usc/r<T>.js` | `build_usc_regs.py` (Parallel Table of Authorities) | statute → CFR parts |
| `data/raw/cfr/out/data/t*.js` or `data/raw/cfr-outline/` | CFR reader build | CFR part headings and agencies |
| `docs/data/stat-art/t-*.js` | `article_statutes.py` | articles per section |
| `docs/data/statutes.js` | hand-kept Major statutes | links to the 140 hand-written statute pages |
| `data/acts/aliases.json` (new, committed) | hand-kept, each entry with its source | nicknames and initials the Code does not print |

`scripts/usc_credits.py` is the parser: source credits ("Pub. L. 92–318, title IX, § 901, June 23, 1972, 86 Stat. 373;
amended Pub. L. 93–568, …") into the base law, the "as added" law and dated amendments with verbs (renumbered,
redesignated, transferred, repealed, enacted, reenacted); short-title notes into names with the law, part and scope
("This title may be cited as …"), including renamings ("title IX of … shall be known as the Patsy Takemoto Mink …"),
"popularly known as", two names joined by "or" and enacting-clause dates; and derivation tables in revision notes.

Outputs (gitignored, served from the statutes mirror):

- `data/raw/uscode/acts/<0-255>.js` (`window.USC_ACTS`): one record per law, bucketed by an FNV-1a hash of the law id
  that `app-acts.js` computes the same way. 31.3 MB in 256 files, largest 387 KB.
- `docs/data/usc/acts-find.js` (`window.USC_ACTS_FIND`): 8,690 names in 798 KB (about 180 KB gzipped), loaded only when a
  search or the finder needs it.

`python scripts/build_acts.py --check` prints the test acts; `--strict` fails on an alias that names a law or part the Code
does not have; `--upload` gzips and copies to `r2:statutes/usc/acts/` and `usc/data/` through `r2_statutes_sync.py`
(new part `acts`). The build takes about 20 seconds.

### Entities and relations

Law ids are stable and readable: `pl-92-318` (public laws, 1957 on), `1946-06-11-ch324` (chapter laws before public law
numbers), `res-1871-02-21-3` (resolutions), `rs` (Revised Statutes). A part is a slug path (`title-ix`, `div-a/title-v`).

| Entity | Where | Source |
|---|---|---|
| Act / public or session law | act record: label, date, Congress, Stat. cite, names | source credits; short-title notes |
| Part of an act (title, subtitle, division) | `rec.p[slug]` | credits ("title IX, § 901") |
| Codified provision | U.S. Code section `T/K` | USLM |
| Historical version | `hv` (sections with dated versions on the site) | existing `build_usc_history.py` |
| Regulation (CFR part) | `rec.cfr`, `rec.p[slug].cfr` | Parallel Table of Authorities, CFR outline |
| Federal Register document | fetched live on the Regulations tab | federalregister.gov API |
| Opinion | Cases tab | existing citing-case files |
| Scholarship | Articles tab | existing article-statute index |

| Relation | Field | Provenance |
|---|---|---|
| codifies (law is the base of the section) | `m` [section, act §] | first law in the source credit |
| adds a section to another act | `a` | "as added" in the credit |
| amends / renumbers / repeals / transfers | `am` [section, part, act §, verb, date] | credit, after "amended" |
| set out as a note | `n` | Code notes |
| derived / restated from | `dv` | revision-note derivation tables, Codification notes, "derived from" |
| is named | `nm` [name, part, kind, scope, source, section] | kind `s` short-title note, `c`/`x` hand-kept list (with source), `p` generated "Title IX of the …", `a` initials made from a short title |
| implements (regulation under statute) | `cfr` | Parallel Table of Authorities (the agency's own listing) |

Every name and link says where it came from; generated names (initials, "Title IX of the …") are marked as such and rank
below source names. Nothing is classified by a model.

## Decisions made without asking (defaults; easy to change)

1. **Source of names.** The Popular Name Table and the classification tables are not reachable from the cloud
   (uscode.house.gov refused; GovInfo's USCODE collection has neither table, checked for 2012-2024). The Code's own
   short-title notes cover 6,232 short titles and are in data the site already has, so they are the main source. A small
   hand-kept list (`data/acts/aliases.json`, about 90 entries, every one with a source line) adds nicknames the notes don't
   print (Obamacare, Section 1983, Ku Klux Klan Act) and older acts with no short-title note (APA, Sherman via its 1890
   chapter, Clayton, Exchange Act). The PC can add the Popular Name Table later (see below).
2. **"Civil Rights Act" alone** opens the Civil Rights Act of 1964; the 1866, 1870, 1871, 1957, 1960, 1968 and 1991 acts
   are listed next to it.
3. **Title IX's name.** The 2002 renaming (Patsy Takemoto Mink Equal Opportunity in Education Act) is shown as an alias;
   the page heading stays "Title IX of the Education Amendments of 1972".
4. **Acronyms** are made only from short titles with 3-7 significant words and are ranked below every real name, so a
   collision (two "CRA"s) never hides a named act.
5. **Section 1983 and the Revised Statutes.** 42 U.S.C. 1983 is credited to R.S. § 1979; the page says so and links the
   Civil Rights Act of 1871 as the law it was derived from, which is how the Code's own note reads.
6. **Positive-law titles** (e.g. title 5) are labelled "Pub. L. 89–554 (enacting Title 5)" and the APA page shows the
   title 5 sections restated from it, rather than calling the APA the base law of those sections.
7. **Search weight.** An exact act name scores 97 (below Major statutes, above most other kinds); a partial name is capped
   at 58. The search test set is unchanged with or without acts.
8. **Data placement.** Built files go to the statutes mirror like the rest of the Code data; nothing large is committed.
9. **Legislative history** reuses the existing GovInfo files from `build_leg_history.py` (shown when present for that
   law); no new legislative-history harvest in this PR.

## Testing

- `python3 -m unittest tests.test_acts` (16 tests): credit parsing, short titles (CDA, bracketed scope, the Patsy Mink
  renaming, the Sherman Act's enacting-clause date, NCLB § 1, FCRA "as added", possessives, two names, "popularly known
  as"), derivation tables, initials and hash buckets, and the aliases file.
- `node tests/acts.cjs`: bucket parity with Python, Pub. L. link rewriting, matching, act page, part page, Sections,
  Regulations and Cases tabs, an unknown part and an unknown law, the "Part of" panel.
- `node scripts/search_eval.js`: identical numbers with and without acts (MRR 0.973, S@1 0.950, best guess right 0.945,
  statute category 1.000). `--no-acts` turns acts off for comparison.
- All other `tests/*.cjs` pass except `tests/argument.cjs`, which fails the same way on main.
- Against the Code's own credits and notes (fetched from the statutes mirror):
  - Title IX: Pub. L. 92–318, June 23, 1972, 86 Stat. 235; title IX = 20 U.S.C. 1681–1688 (8 sections); also added
    7 U.S.C. 326a; amended by 10 laws; regulations include 34 CFR 106 and the other agencies' Title IX rules (45 CFR 86,
    6 CFR 17, 7 CFR 15a, 10 CFR 1042 and 5, 13 CFR 113).
  - Title VII: Pub. L. 88–352, 78 Stat. 241; 42 U.S.C. 2000e–2000e-17; 29 CFR 1601 (EEOC) first.
  - ACA: Pub. L. 111–148, 124 Stat. 119; 82 sections it is the base of, 185 it added to other acts (e.g. PHSA § 2701,
    42 U.S.C. 300gg), 291 it amended, 213 notes; 45 CFR 144/146/147/148/150; nicknames Obamacare, ACA, PPACA.
  - Section 1983: R.S. § 1979, derived from the Act of Apr. 20, 1871, ch. 22, § 1, 17 Stat. 13; 670 Supreme Court
    citing cases on the act's top section.
  - Also checked: APA (5 U.S.C. 551–559, 701–706 restated by Pub. L. 89–554), RFRA (42 U.S.C. 2000bb–2000bb-4),
    Section 230 (added to the Communications Act by the Telecommunications Act of 1996, title V, § 509).

## Browser check (not done; needs a real browser at 1200 and 360 px, light and dark)

`#/acts`; `#/act/pl-92-318/title-ix`; `#/act/pl-88-352/title-vii`; `#/act/pl-111-148` (all six tabs; the ACA is the
largest record); `#/act/rs`; `#/act/1871-04-20-ch22`; `#/code/42/1983`, `#/code/20/1681`, `#/code/47/230` (the "Part of"
panel and the History tab's linked Pub. L. numbers); site search for Title IX, Obamacare, RFRA, Section 1983,
42 U.S.C. § 1983, Pub. L. 92-318, Civil Rights Act; Code search for the same.

## PC steps (after merge)

1. `python scripts/build_acts.py --check` (after any `build_uscode.py` run; uses `data/raw/cfr/out/data` for CFR headings
   when present).
2. `python scripts/build_acts.py --upload` (or `python scripts/r2_statutes_sync.py acts data`).
3. Stamp and push as usual (`stamp.sh`), so `app-acts.js` and the changed app files get a new version.
4. Re-run `build_acts.py --upload` whenever the Code, citing cases, regulations table or articles are rebuilt; it is
   included in nothing automatically yet. Adding it to the weekly U.S. Code job is a one-line change.

## Limits and gaps

- **No Popular Name Table or classification tables** from the cloud. Laws whose only name is in the Popular Name Table
  (mostly very old acts and nicknames) are found only by Pub. L. number or by the hand-kept list.
- **Session-law text** is linked (GovInfo Statutes at Large PDF and Public and Private Laws), not stored or shown on
  the site; original versus current text is shown by linking the enacted text next to the current Code text and the
  site's dated Code versions (`hv`), not as a redline of the enacted law.
- **Uncodified provisions** appear only where the Code sets them out as notes.
- **Regulations** come from the Parallel Table of Authorities, which agencies maintain and which lags; a CFR part listed
  there may have been removed. Federal Register documents are live and labelled by type; nothing says a rule is in force.
  Court decisions that set aside a rule are not linked yet.
- **29 U.S.C. 701–718** (Rehabilitation Act, Title I) is missing from the site's U.S. Code outline (an existing
  `build_uscode.py` gap), so those sections don't show under the act.
- **Acronyms** can collide (two acts can share initials); exact source names always rank first.
- Defined terms are found by wording ("the term … means"); a definition worded another way is missed, and the unit a
  definition covers is read from its lead-in, so a definition "for purposes of this title" in a law whose title does not
  match the Code's outline is applied to the whole act.
- **States**: not built. Every state legislature site refused cloud connections on Dec 21, so state session-law metadata
  could not be checked from here. The model extends without change: a law id with a jurisdiction prefix
  (`il:pa-103-0001`), state code sections as `il/<chapter>/<section>`, and per-state credit parsers (Illinois prints
  "(Source: P.A. 103-1, eff. 1-1-24.)" after every section, which carries the same base/amended relations; Texas,
  California and New York print similar history lines). Illinois is the natural pilot because the site already has its
  compiled statutes.

## Round 2 (Dec 21, after the owner asked for more): PR on duet/statutory-research-2, stacked on #141

- **Names the Code's text uses.** References in Text notes ("The Civil Rights Act of 1964, referred to in subsec. (a),
  is Pub. L. 88–352") name the law each section's text names. 872 names come from them (Sherman Act, Social Security
  Act, Bank Secrecy Act, Federal Power Act, McKinney-Vento Homeless Assistance Act ...), kept only when the notes agree
  on the law (at least 4 in 5 uses) and at least two notes use them, or one note for a law with no other name. Pieces of
  other laws ("subchapter I of chapter 81 of title 5"), two laws in one phrase and "as amended" tails are skipped. Kind
  `r` in the name list, ranked with titled parts, below short titles.
- **Related acts tab** from the same notes: laws this act's sections name, and laws whose sections name this act
  (Civil Rights Act of 1964: named by 68 laws; Social Security Act: names 77, named by 149).
- **Act line under each Code section heading**: "Part of Title IX of the Education Amendments of 1972, § 901", with
  "derived from" (R.S.), "restated from" (positive-law titles) or "added by".
- **Defined terms.** `usc_credits.definitions()` reads "(b) The term “employer” means ..." with the unit its lead-in
  names ("For the purposes of this subchapter", "In this subsection:"), about 35,700 terms in 1,650 acts. Each act page
  has a Defined terms tab; each Code section page lists the defined terms its text uses from elsewhere in its act,
  taking the definition whose Code unit is closest. A definition with no stated scope stays in its own section; in the
  Revised Statutes and positive-law titles "this title/Act" stays within the Code chapter. Separate files
  `usc/acts-terms/<n>.js` (7.4 MB), so act records stay the same size.
- **Earlier text** links on the act's Sections tab for sections the statute-history pilot has (the full Code history
  run is still the PC job in roadmap B9).
- **Wilson Tariff Act fix**: a short-title note that names sections "of act Aug. 27, 1894" is the 1894 act's, not the
  amending law's.
- **State acts by name** (`scripts/build_state_acts.py`, `#/acts/states`, a State acts group in site search when the
  query names a state). From each state code's own short-title sections; the unit each name covers comes from the code's
  outline. A cloud run (only the shards holding short-title sections, about 2.3 GB fetched from the mirror) found 14,680
  names in 48 codes (Illinois 2,538, Oklahoma 1,000, New Jersey 949 ...). On the PC the script reads every section of
  every title, so codes that put the name in an untitled section (Florida's "Purposes; construction; title") gain more.
  California gives few names because its sections have no headings. Session laws and their numbers are not linked:
  each state's history lines need their own parser (Illinois "P.A. 97-1108", Texas "Acts 2003, 78th Leg., ch. 1276"),
  which is the next state step.

Decisions made without asking (round 2): a name from References in Text needs two agreeing notes unless the law has no
other name; state acts load only on the state finder and for queries naming a state (a 1.5 MB file is too much for
every search); a state act opens the part of the state code it names, not a page of its own, until session laws are
parsed; site search shows state acts as their own group ("State acts"), never as Acts of Congress.

Separate PR on duet/usc-outline-groups (base main, independent): `build_uscode.py` keeps sections that sit in an
unnumbered grouping. The USLM puts 29 U.S.C. 701-718 ("General Provisions") in such a grouping before chapter 16's
subchapters, so those 18 sections were missing from the outline, text and search. Any element that directly holds
sections now becomes an outline node of kind `group`; notes and quoted content are never walked. Fixture test
`tests/test_uscode_groups.py`. The real element name could not be checked from the cloud (uscode.house.gov refused);
the fix does not depend on it, but the PC rebuild should be checked for 29 U.S.C. 701.

Round 2 PC steps (after #141 and the round 2 PR merge; the outline PR can merge any time):
1. `python scripts/build_uscode.py` (for the 29 U.S.C. 701-718 fix), then check `#/code/29/701` exists.
2. `python scripts/build_acts.py --check` then `--upload` (now also uploads `acts-terms`).
3. `python scripts/build_state_acts.py --check` then `--upload` (reads every state shard; a few minutes).
4. Stamp and push.

## Round 3 (Dec 21, the owner asked for state session laws): PR on duet/state-session-laws, stacked on #142

- **Session laws from history lines.** `scripts/state_session_laws.py` reads each state section's history line (its
  source credit as printed) with patterns kept as data in `data/state_laws/rules.json`, one or more per state: Illinois
  "P.A. 97-1108" (and the bare "; 103-605" after it), Texas "Acts 2023, 88th Leg., R.S., Ch. 765", Minnesota
  "1990 c 391", Florida "ch. 81-142", Maine "PL 1989, c. 536 (NEW)", Ohio "House Bill 195 - 136th General Assembly",
  California "Stats. 2006, Ch. 254", and 28 more. Each law gets an id within its state (`tx:88-ch765` is
  `#/state-law/tx/88-ch765`), its citation as the code prints it, a year and the sections it enacted or added, amended
  or repealed. The verb comes from the line ("Added by", "am.", "Repealed", "(NEW)"); otherwise the first law in a line
  enacted the section and later ones amended it, except in Illinois, Ohio and California, whose lines list only the
  latest laws.
- **The same parser in the browser.** `docs/app-state-laws.js` applies the same rules file (served as
  `usc/state-laws/rules.js`); `tests/state-laws.cjs` checks it gives exactly what the Python gives on 412 real history
  lines from every state (`tests/fixtures/state_law_lines.json`, made by the Python parser from the mirror's text).
- **Pages:** `#/state-laws` (states), `#/state-laws/<st>` (laws by year, filter by citation or act name),
  `#/state-law/<st>/<id>` (the sections a law enacted, amended or repealed, grouped by code, with the state act names it
  enacted and, for Minnesota, Texas and Virginia, the official link the history line carries).
- **State code section pages:** a line under the heading, "Part of the Colorado Consumer Protection Act" or "Enacted
  by Acts 2023, 88th Leg., R.S., ch. 765, amended by 2 later laws" (in Illinois, Ohio and California, "Latest change:
  P.A. 103-605"), and the History tab's lines link each session law.
- **State acts tied to their laws:** each state act name gets the session law that enacted its short-title section
  (7,488 of 14,680 in the cloud run), shown in the state acts finder.
- Data: `usc/state-laws/<st>/<n>.js` (64 files per state, FNV-1a of the law id), `usc/state-laws/<st>/index.js`
  and `rules.js`; 85 MB for the cloud run. `r2_statutes_sync.py` has a `state-laws` part.

Cloud run (the 6,900 shards fetched for short titles, which hold most sections of most codes): Texas 62,546 of 62,599
sections' lines read (100%), Florida 100%, Illinois 99%, Indiana 99%, Ohio 99%, Kansas, Maine, Utah, New Mexico,
Idaho, Rhode Island, Oregon, Washington, South Dakota, Hawaii, Michigan 92-96%, California 86% (two codes fetched to
test it), Connecticut 80%, North Carolina 82%. Lower: Minnesota 51% (many sections print only Revised Laws section
numbers), Oklahoma 57% (pre-1961 lines cite pages of the session laws), Nebraska 66% (Revised Statutes numbers),
Pennsylvania 34% (most of Purdon's titles print no history here), West Virginia 10% (most of its sections have no
history line in the site's copy). Unread parts of a line are compilations (Code 1950, R.S. 1913, Iowa's C51/C73)
rather than session laws, and are skipped on purpose.

Left out (no history lines in the site's copies of these codes): Alabama, Alaska, Arizona, Arkansas, Colorado,
Georgia, Kentucky, Maryland, Massachusetts, Mississippi, Missouri, New York, North Dakota, Tennessee, Wyoming. Nevada is
left out because its lines cite pages of the Statutes of Nevada, not chapters, so a page does not name a law. Delaware
laws have no year (its lines cite "70 Del. Laws, c. 186" by volume).

Decisions made without asking (round 3): the first law in a line counts as enacting the section unless the line says
otherwise (in Virginia and Iowa the first item can be a code compilation, which is skipped, so the first session law
named is the earliest the code prints, not always the original enactment; the page says "Enacted or added" and the
attribution line says how it is read); Illinois and Ohio years are the first year of the General Assembly; one PR,
no subagents (the per-state work is one rules file and the parser must match in Python and JavaScript, so splitting
it across sessions would not have been faster).

Round 3 PC steps (after #141 and #142):
1. `python scripts/build_state_acts.py --upload` (its rows are rewritten by the next step, so run it first).
2. `python scripts/state_session_laws.py --check`, then `--upload` (reads every state shard).
3. `python scripts/r2_statutes_sync.py data` (the updated state-acts.js), stamp and push.

## Round 4 (Dec 23, the owner asked for official text links for more states' session laws): PR on duet/state-law-links

Every state site tried refused this cloud session (the agent proxy answers 403 for each one: Wisconsin,
Minnesota, Illinois, New Jersey, D.C., Rhode Island, Iowa, Hawaii, Florida), so no state site could be opened from here.
What could be tested in the cloud was tested against the links the state codes themselves print beside their history
lines (from the statutes mirror: every section of the Minnesota Statutes, Code of Virginia, California Codes and Texas
Statutes, 351,132 linked history items).

- **`data/state_laws/links.json`**: link patterns built from a law's id (`{y}`, `{n:4}` zero-padded, `{y:yy}`,
  `{y:odd}`/`{y:odd1}`/`{y:even}` for two-year sessions, `{year}` the law's year), with the years each site covers and a
  status. `state_session_laws.py` uses only status `ok`, and only for a law whose history line gives no link.
- **Tested (status ok):** Minnesota (regular, special and extra sessions, `revisor.mn.gov/laws/{y}/{0|1|2}/{n}/`): the
  pattern gives the printed link for 132,136 of 132,166 history items (the other 30 print a link to a different law).
  Virginia 1994–2024 (`legacylis.virginia.gov/cgi-bin/legp604.exe?{yy}{1|2|3}+ful+CHAP{nnnn}`): 52,038 of 52,055
  regular-session items, 2,124 of 2,227 Special Session I, 12 of 14 Special Session II (the rest print the
  regular-session link for the same chapter number, a different law). Before 1994 Virginia has no such page; from 2025
  the Code links bill pages, which need the bill number.
- **California:** the code build already made a Legislature bill link from the bill named in each history line
  (`build_state_codes.ca_hist`, 1999 on), but the law records never used it. It is now the law's link when the bill
  follows that law's own citation in the line ("Stats. 2019, Ch. 497, Sec. 25. (AB 991)"): 49,257 of 49,912 linked
  items; the other 655 name the bill after a different citation ("as amended by Stats. 2024, Ch. 497 ... by Stats. 2025,
  Ch. 67, Sec. 2. (AB 1170)") or are extraordinary-session laws, whose bills are numbered differently. In the mirror's
  current law records California has no links, Minnesota 14,213 of 14,232 laws, Virginia 18,464 of 32,373 (13,897 of the
  rest are before 1994), Texas 5,012 of 21,263.
- **Candidates, not used until tested (status candidate):** D.C., Florida (1997 on), Hawaii, Iowa, Illinois (89th
  General Assembly on), Maine (public laws), Michigan, North Carolina (S.L. numbers), New Jersey, Ohio (bill pages),
  Oregon, Pennsylvania, Rhode Island, Wisconsin. These are the address patterns of each legislature's (or, in Florida,
  the Department of State's) session-law pages, written from how those sites name their files; none has been opened.
  `scripts/check_state_law_links.py` tests each on real laws from the state's index (oldest, newest and between),
  follows robots.txt, waits 2 seconds between requests, stops a state on a 401, 403, 429, bot check or refused
  connection, and with `--write` marks each entry `ok` (with the earliest passing year as `from`) or `failed`.
- **Left out (no pattern):** the address needs the bill number, which the history lines don't print, or an id only the
  site knows: Texas (its lines carry bill links already), Connecticut, Idaho, Indiana, Kansas, Louisiana, Montana,
  Nebraska, New Hampshire, New Mexico, Oklahoma, South Carolina, South Dakota, Utah, Vermont, Washington, West Virginia,
  Delaware (cited by volume), Illinois before 1995.
- **Page wording:** a link to a bill page (California, Texas, Virginia from 2025) reads "The enacted bill at the state's
  site"; other links read "The law at the state's site".
- Tests: `tests/test_state_session_laws.py` (links built for 204 real history items, `tests/fixtures/state_law_links.json`,
  against the printed link) and `tests/test_check_state_law_links.py` (what counts as a working link, local server).

Round 4 PC steps:
1. `python scripts/check_state_law_links.py`, read what each link gave, then `python scripts/check_state_law_links.py
   --write` (one request every 2 seconds; 14 states × 8 laws, about 5 minutes).
2. `python scripts/state_session_laws.py --check`, then `--upload` (California's links and the Minnesota and Virginia
   gap-fillers need no step 1; the candidates that passed are added too).
3. `sh scripts/stamp.sh code` for `docs/app-state-laws.js`, and push.

Link check, Dec 24, 2026 (Kiro, on a machine that can reach the state sites; `check_state_law_links.py` on 8 laws per
state spread over the years covered, with the robots.txt and footer terms of each host read first). The verdicts and
`from` years were written into `data/state_laws/links.json` by hand (running `--write` would have repeated every
request). Still needs step 2 (`state_session_laws.py --check` then `--upload`) before readers see the links.
- **Passed (status ok), from the year given:** Hawaii 1999, Iowa 1990, North Carolina 1995, Ohio 1997 (enrolled-bill
  pages), Pennsylvania 1972 (the oldest sampled; the pattern likely reaches further back), Rhode Island 1994, Wisconsin
  1995 (all 8 of 8); Michigan 2008 (the 1997–2005 acts return a non-PDF; 5 of 8); New Jersey 2004 (older PDFs 404; 6 of
  8); Oregon 2013 (older laws 404; 4 of 8). One sample per state was opened and matched by number and year (e.g. Hawaii
  Act 10 of 1999, Iowa 1990 ch. 1001, Michigan 2008 PA 476, N.C. S.L. 1995-507, N.J. P.L. 2004 c.154, Ohio 122nd G.A. HB
  117, Oregon Laws 2013 ch. 307, Pa. Act 331 of 1972, R.I. P.L. 1994 ch. 10, Wis. Act 10 of 1995).
- **Failed:** Maine. 1975–2017 open as the law (confirmed 1983 c293), but 1965 is not in the Law and Legislative Digital
  Library and 2025 failed because recent years zero-pad the chapter to 3 digits (the directory lists `2025_PL_c099.pdf`,
  not `c99`) while the pattern uses `{n}` unpadded. Fix before use: `{n:3}` and a later `from`.
- **Refused or not usable, left as candidates (no requests sent for the law pages):** Florida — the laws.flrules.org
  Terms of Use reserve all rights and bar copying, reproducing, republishing, transmitting or distributing the material
  except a personal single-computer download, and bar its use on any other website; left out under the owner's
  reserve-all-rights / bar-republishing rule. Illinois — www.ilga.gov gave an SSL certificate error
  (CERTIFICATE_VERIFY_FAILED); not worked around. D.C. — code.dccouncil.gov (Open Law Library) states the codes are
  public domain but asks "Please do not scrape" and offers bulk HTML/XML on GitHub, and its Cloudflare robots.txt bars
  the named AI crawlers; honored the no-scrape request, so the pattern is unconfirmed (a later step can check it against
  the bulk data).
- `tests/test_state_session_laws.py` was updated to match the new ok/candidate split (Wisconsin, Michigan and New Jersey
  are now used by default; D.C. is the untested-candidate example). `tests/test_check_state_law_links.py` and
  `tests/test_state_session_laws.py` both pass.

## What is left, ranked by value

Done in round 2: the 29 U.S.C. 701–718 outline gap, the act name under each Code section heading, defined terms,
state act names.

High value, lower effort:
1. Add `build_acts.py --upload` and `build_state_acts.py --upload` to the weekly U.S. Code job (PC).
2. Popular Name Table on the PC (uscode.house.gov serves it as XML/HTML in the release download); feed it into
   `aliases.json`-style rows with source "Popular Name Table", which would name most of the remaining unnamed laws.
3. Done Dec 22: act names beside the sections a decision cites (`build_act_names.py`).
4. Doctrines on act pages, once Antigravity item 28 (doctrines on statute and Code pages) is live: same data, one more
   panel.
5. Done Dec 22: defined terms marked inside the section text (`LexActs.markTerms`).

High value, higher effort:
6. State session laws: done in round 3 for 35 codes. Official links, round 4 (Dec 23): California added, Minnesota and
   Virginia patterns for laws whose line has no link, and 14 more states' patterns waiting for a PC test
   (`check_state_law_links.py`). Still left: history lines for the 15 codes printed without them here.
7. Classification tables (GovInfo has none; uscode.house.gov on the PC): exact Pub. L. section → Code section for every
   law since 1957, including uncodified and repealed sections, so amending laws get full crosswalks too.
8. Rulemaking chain: Federal Register final rules → the CFR parts → the statute, with effective dates, and court
   decisions that vacated a rule (from the existing citing-case data, matched by the rule's FR citation).
9. Enacted-law text on the site from GovInfo's Statutes at Large and Public and Private Laws USLM (2005 on), so the
   enacted section and today's Code section can be compared side by side.
10. State session-law text, when a PC or allowed host can reach the state legislature sites.

Lower value:
11. Bill numbers and sponsors for each public law (Congress.gov is refused from the cloud; GovInfo BILLSTATUS bulk data
    on the PC).
12. Private laws.

## Review, Dec 21

- Omnibus and appropriations acts had taken the name of a small act inside them (Pub. L. 103-322 was "Senior Citizens Against
  Marketing Scams Act"). A name quoted from inside a title of a law is now a name of that part (kind `t` in the finder,
  which says which law it is in), and `main` in data/acts/aliases.json names 21 whole laws the Code's notes don't.
- The act list wraps on phones.
- `LEX_ACTS_OFF` in docs/app.js hides the tab, panels and search group until the data is on the mirror.
