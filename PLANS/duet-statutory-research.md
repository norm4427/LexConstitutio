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
- Defined terms are not cross-referenced yet.
- **States**: not built. Every state legislature site refused cloud connections on Dec 21, so state session-law metadata
  could not be checked from here. The model extends without change: a law id with a jurisdiction prefix
  (`il:pa-103-0001`), state code sections as `il/<chapter>/<section>`, and per-state credit parsers (Illinois prints
  "(Source: P.A. 103-1, eff. 1-1-24.)" after every section, which carries the same base/amended relations; Texas,
  California and New York print similar history lines). Illinois is the natural pilot because the site already has its
  compiled statutes.

## What is left, ranked by value

High value, lower effort:
1. Add `build_acts.py --upload` to the weekly U.S. Code job (PC).
2. Popular Name Table on the PC (uscode.house.gov serves it as XML/HTML in the release download); feed it into
   `aliases.json`-style rows with source "Popular Name Table", which would name most of the remaining unnamed laws.
3. Fix the 29 U.S.C. 701–718 outline gap in `build_uscode.py`.
4. Show the act's name in the Code section header and in citing-case lists ("Title VII" next to 42 U.S.C. 2000e-2).
5. Doctrines on act pages, once Antigravity item 28 (doctrines on statute and Code pages) is live: same data, one more
   panel.

High value, higher effort:
6. Defined terms: parse "the term X means" in definition sections into a per-act glossary and link the terms where they
   appear in the act's sections.
7. Classification tables (GovInfo has none; uscode.house.gov on the PC): exact Pub. L. section → Code section for every
   law since 1957, including uncodified and repealed sections, so amending laws get full crosswalks too.
8. Rulemaking chain: Federal Register final rules → the CFR parts → the statute, with effective dates, and court
   decisions that vacated a rule (from the existing citing-case data, matched by the rule's FR citation).
9. Enacted-law text on the site from GovInfo's Statutes at Large and Public and Private Laws USLM (2005 on), so the
   enacted section and today's Code section can be compared side by side.
10. State session laws, Illinois first (see above), when a PC or allowed host can reach the state sources.

Lower value:
11. Bill numbers and sponsors for each public law (Congress.gov is refused from the cloud; GovInfo BILLSTATUS bulk data
    on the PC).
12. Private laws.
