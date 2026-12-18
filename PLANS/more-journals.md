# More journals (Major Project, go-ahead Dec 14)

Goal (owner, Dec 13): constitutional law articles from journals beyond the ones on the site, with every feature the existing
articles have: citation counts, cited-by links, case and doctrine links, summaries, free-copy links, author pages, search.
Only sourced, free-to-reuse material; link out where a license is unclear; never re-host in-copyright articles.

## What already exists (checked Dec 14)

- **Nov 13 harvest.** `scripts/sources_new.tsv` lists 39 more journals (28 Digital Commons via OAI-PMH, 4 WordPress,
  7 OpenAlex). The harvest ran on the PC and `build.ps1` kept 13,879 articles as constitutional law
  (`data/raw/new_articles.js`). `merge_new.py` then let in only "high-impact" ones (OpenAlex citations at the 75th
  percentile of the index for their decade), and `cite_lookup.py` had only looked up 1,080 titles (no OpenAlex key then).
  Result: about 750 articles live, mostly from the OpenAlex journals; 31 journals have 0 or 1 article on the site.
- **Codex, Dec 13.** `scripts/import_journals.py` + `data/journal-expansion.json`: a hand-reviewed path for open-access
  articles with an explicit license. Six CC BY articles from the Journal of Law and Religion and the Journal of Law and
  Courts (Cambridge) are live. Keep it for small open-access journals; it does not scale to thousands.
- **Court-cited stubs.** 1,847 `ct-` records for articles the Court cites in journals outside the index (`x-` journals,
  no abstract, Scholar link). New journals should absorb the matching stubs so there is one record per article.

## Journals

Wave 1 (now): the 39 already harvested. Digital Commons journals: Duke J. Const. L. & Pub. Pol'y, Notre Dame J. Legislation,
ND J. Law, Ethics & Pub. Pol'y, Cornell J. L. & Pub. Pol'y, BYU J. Pub. L., Mich. J. Race & L., Minn. J. L. & Inequality,
North Carolina, Florida, Georgia, Indiana, Maryland, Cardozo, Pepperdine, Case Western, Catholic U., Florida State, Brooklyn,
Missouri, Kentucky, Colorado, Louisiana, Seton Hall, Loyola L.A., Miami, Marquette, American U., Hofstra. WordPress: Harvard
CR-CL, Harvard L. & Pol'y Rev., Illinois, Southern California. OpenAlex: Supreme Court Review, Harvard JLPP, Washington,
Utah, SMU, Law & Contemporary Problems, J. Crim. L. & Criminology.

Wave 2 (after wave 1 is live): specialist and widely cited journals still missing, checked one by one for a harvestable
source (Digital Commons OAI, WordPress API, OpenAlex/Crossref) before adding: e.g. U. Penn J. Const. L., Georgetown JLPP,
Texas Rev. L. & Pol., Seton Hall Circuit/Const., Boston U., Iowa, Ohio State, Wisconsin, Washington U., GW, Emory's
specialist journals, plus Cambridge/OUP open-access journals through Codex's reviewed path.

## How each feature is produced

| Feature | How | Claude usage |
|---|---|---|
| Records, abstracts | OAI / WordPress / OpenAlex metadata already harvested; author-written abstracts, same as the current index | none |
| Con-law relevance | Already filtered by `build.ps1`. 9,202 of 13,879 match on title or are from specialist journals; the other ~4,700 got in on abstract keywords only, so the local model checks those (yes/no with a quoted reason), dropped when unsure | spot-check 30 |
| Citation counts | `cite_lookup.py` with the OpenAlex key (title + year + shared surname), then DOI/Crossref for misses. Book reviews get no count. Running now | none |
| Cited-by and works cited | `fulltext_cites.py`: footnote citations from free full texts (CORE texts, Wayback raw copies of the Digital Commons PDFs, journal sites). Add the 39 journals' Bluebook abbreviations to `build_crosslinks.ABBR`, so the 27,795 existing articles' footnotes also link to the new ones | scripts + spot-check |
| Case links | `build_crosslinks.py` (case names and U.S. Reports cites in abstracts and footnotes) | none |
| Doctrine links, topics | `build.ps1` topic rules, then `build_doctrines.py` | none |
| Summaries | author abstract; where none, the local-model summary from the CORE text, labelled AI (`local_llm_abstracts.py`) | none |
| Free copies | the journal's own repository page/PDF (link out); Wayback raw copy for the in-site viewer (approved exception); nothing re-hosted on R2 | none |
| Author pages | `merge_authors.py`, `author_openalex.py`, `build_authors.py` | none |
| Search, counts, blurbs | `site_stats.py`, search index rebuilds; journal counts computed from data | none |

## Order

1. Citation counts for all 13,879 (running Dec 14; under an hour on the key).
2. Local-model relevance check on the ~4,700 abstract-only matches (about 35 GPU hours at ~135/h; queued behind current jobs).
3. Merge into `articles.js` under the rule the owner picks (below), absorbing matching `ct-` stubs; authors; topics; doctrines.
4. Full texts: CORE first (key expires about Dec 29), then Wayback raw PDFs; `fulltext_cites.py fetch/build` for cited-by.
5. AI summaries for articles without an abstract (local model, after the relevance check).
6. Stamp, fix_text, preview check at desktop and phone width (Articles list, a new article page, an author page, a case page
   Citations tab), push. Then wave 2.

## Usage estimate

Claude work is scripting, spot-checks and preview checks: about 8-12% of a week for wave 1 (weekly usage 31% on Dec 14, budget
80%). Bulk reading and writing runs on the local model; OpenAlex/CORE/Wayback fetches run as detached jobs on the PC.

## Open decision

Inclusion rule: all constitutional-law articles from these journals (as for the 44 journals already indexed) or only the
high-impact ones (the Nov 13 rule).

## Appendix: gap list (Dec 18, 2026)

`scripts/journal_gap.py` writes `ops/journal-gap.csv`: 215 American constitutional-law journals that Westlaw lists as having a
free source and that the site does not index yet (71 specialist, 144 general law reviews), after dropping foreign,
other-field and online-companion titles. Impact measure: Supreme Court citations to the journal (the Court-cited `ct-`
stubs already in `articles.js`); `--openalex` on the PC adds OpenAlex h-index and mean citedness and averages the two
percentiles. Waves of 30: wave 1 is the 30 most cited; wave 2 is the core specialist journals (constitutional law, public law
and policy, legislation, civil rights, federal courts), which the Court's citations undercount because many are young; waves
3 to 8 follow the ranking. Licence for every row: titles, authors and abstracts indexed and linked, never re-hosted; the
free copy stays on the journal's own site or repository.

### Wave 1 (most cited by the Court; routes checked Dec 18)

| # | Journal | Court cites | Route | Source |
|---|---|---|---|---|
| 1 | The George Washington law review | 78 | wp | www.gwlr.org |
| 2 | Iowa Law Review | 59 | openalex | ilr.law.uiowa.edu |
| 3 | Boston University Law Review | 41 | oai | scholarship.law.bu.edu set `bulawreview` |
| 4 | Arizona law review | 36 | openalex | journals.librarypublishing.arizona.edu/arizlrev |
| 5 | American Criminal Law Review | 35 | openalex | www.law.georgetown.edu/american-criminal-law-review |
| 6 | Ohio State law journal | 35 | openalex | kb.osu.edu |
| 7 | Hastings law journal | 34 | oai | repository.uclawsf.edu set `hastings_law_journal` |
| 8 | Tulane law review | 30 | openalex | www.tulanelawreview.org |
| 9 | Administrative Law Review | 25 | oai | digitalcommons.wcl.american.edu set `alr` |
| 10 | University of Cincinnati law review | 24 | oai | scholarship.law.uc.edu set `uclr` |
| 11 | U.C. Davis law review | 23 | openalex | lawreview.law.ucdavis.edu |
| 12 | University of Pittsburgh law review | 22 | openalex | lawreview.law.pitt.edu |
| 13 | Buffalo law review | 21 | oai | digitalcommons.law.buffalo.edu set `buffalolawreview` |
| 14 | Depaul law review | 20 | oai | via.library.depaul.edu set `law-review` |
| 15 | Oregon law review | 19 | openalex | scholarsbank.uoregon.edu |
| 16 | Temple law review | 19 | wp | www.templelawreview.org |
| 17 | Rutgers law review | 17 | openalex | rutgerslawreview.com |
| 18 | Nebraska law review | 16 | oai | digitalcommons.unl.edu set `nlr` |
| 19 | Boston College Law Review | 15 | oai | lawdigitalcommons.bc.edu set `bclr` |
| 20 | Villanova law review | 14 | oai | digitalcommons.law.villanova.edu set `vlr` |
| 21 | Houston law review | 12 | openalex | houstonlawreview.org |
| 22 | Wake Forest law review | 12 | openalex | www.wakeforestlawreview.com |
| 23 | Wayne law review | 11 | wp | waynelawreview.org |
| 24 | Alabama law review | 10 | oai | scholarship.law.ua.edu set `ualaw_alr` |
| 25 | Arkansas law review | 10 | oai | scholarworks.uark.edu set `alr` |
| 26 | University of Kansas law review | 10 | wp | kansaslawreview.ku.edu |
| 27 | West Virginia law review | 10 | oai | researchrepository.wvu.edu set `wvlr` |
| 28 | Albany Law Review | 9 | openalex | albanylawreview.org |
| 29 | Connecticut law review | 9 | oai | digitalcommons.lib.uconn.edu set `law_review` |
| 30 | Howard law journal | 9 | openalex | library.law.howard.edu |

13 Digital Commons (OAI), 4 WordPress, 13 OpenAlex (journals whose archive is DSpace, OJS, Janeway, Scholastica, PubPub
or a hand-made site, which the existing scripts cannot harvest directly).

### Wave 2 (core specialist journals; routes to check)

Constitutional law journal, Administrative law journal, Alabama civil rights & civil liberties law review, Cardozo public law, policy, and ethics journal, Cato Supreme Court review, First Amendment Law Review, George Mason University civil rights law journal, Hamline journal of public law, Harvard journal on legislation, Journal of the National Association of Administrative Law Judges, Mid-Atlantic Journal on Law and Public Policy, New York University journal of legislation and public policy, Saint Louis University public law review, Seton Hall legislative journal, Stanford Journal of Civil Rights & Civil Liberties, Supreme Court Economic Review, Syracuse Journal of Legislation and Policy, Temple political & civil rights law review, Texas administrative law journal, Texas Journal on Civil Liberties & Civil Rights, Texas Review of Law & Politics, The American journal of jurisprudence, The federal courts law review, The Georgetown journal of law & public policy, The Journal of law & politics, The Kansas journal of law & public policy, University of Pennsylvania journal of constitutional law, University of St. Thomas Journal of Law & Public Policy, Washington University jurisprudence review.

Waves 3 to 8 (156 journals) are in `ops/journal-gap.csv`. To run a later wave: check its routes and add them to `ROUTES` in
the script, then `python scripts/journal_gap.py --openalex --apply N` and the chain in README "Additional journals".
