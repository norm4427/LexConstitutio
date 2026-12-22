# More journals (Major Project, go-ahead Dec 14)

Goal (owner, Dec 13): constitutional law articles from journals beyond the ones on the site, with every feature the existing
articles have: citation counts, cited-by links, case and doctrine links, summaries, free-copy links, author pages, search.
Only sourced, free-to-reuse material; link out where a license is unclear; never re-host in-copyright articles.

## Repository record feeds are off (Dec 22, 2026)

robots.txt on every Digital Commons repository in our lists that answers bars `/do/`, which holds the OAI record feed the waves were built from.
The harvest scripts now check robots.txt first (`scripts/robots_ok.py`) and skip those journals. Articles already listed stay. New
articles come from OpenAlex, Crossref or a WordPress feed the site allows. Also barred: Yale's openyls feed and Southern
California's WordPress feed. Still allowed: Harvard's DASH, Berkeley's lawcat, Penn's repository and 13 WordPress journals.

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
stubs already in `articles.js`); `--openalex` adds OpenAlex h-index, mean citedness and con-law work counts. Waves of 30: wave 1 is the 30 most cited; wave 2 is the core specialist journals (constitutional law, public law
and policy, legislation, civil rights, federal courts), which the Court's citations undercount because many are young; waves
3 to 8 follow the ranking. Licence for every row: titles, authors and abstracts indexed and linked, never re-hosted; the
free copy stays on the journal's own site or repository.

### Wave 1 (most cited by the Court; routes checked Dec 18)

Order: Supreme Court citations, OpenAlex h-index as tie-break. Route rule: a journal goes through OpenAlex when OpenAlex
holds at least 100 of its con-law-topic works (`OA_MIN`), since that needs no harvest from the journal's own host; its own
OAI or WordPress route is kept in `site_route` for later. Thinner journals keep their own-site route, or none.

| # | Journal | Court cites | OpenAlex con-law works | Route | Added Dec 18 |
|---|---|---|---|---|---|
| 1 | The George Washington law review | 78 | 45 | wp www.gwlr.org (PC: host refused in cloud) |  |
| 2 | Iowa Law Review | 59 | 83 | none yet; own site ilr.law.uiowa.edu (no OAI or WordPress) |  |
| 3 | Boston University Law Review | 41 | 156 | OpenAlex `S85562951` (own site: oai scholarship.law.bu.edu bulawreview) | 22 |
| 4 | Arizona law review | 36 | 20 | none yet; own site journals.librarypublishing.arizona.edu/arizlrev (no OAI or WordPress) |  |
| 5 | American Criminal Law Review | 35 | 75 | none yet; own site www.law.georgetown.edu/american-criminal-law-review (no OAI or WordPress) |  |
| 6 | Ohio State law journal | 35 | 6 | none yet; own site kb.osu.edu (no OAI or WordPress) |  |
| 7 | Hastings law journal | 34 | 2602 | OpenAlex `S14279387` (own site: oai repository.uclawsf.edu hastings_law_journal) | 195 |
| 8 | Tulane law review | 30 | 52 | none yet; own site www.tulanelawreview.org (no OAI or WordPress) |  |
| 9 | Administrative Law Review | 25 | 104 | OpenAlex `S205081210` (own site: oai digitalcommons.wcl.american.edu alr) | 5 |
| 10 | University of Cincinnati law review | 24 | 390 | OpenAlex `S58056072` (own site: oai scholarship.law.uc.edu uclr) | 43 |
| 11 | U.C. Davis law review | 23 | 10 | none yet; own site lawreview.law.ucdavis.edu (no OAI or WordPress) |  |
| 12 | University of Pittsburgh law review | 22 | 660 | OpenAlex `S153126227` (own site: own site lawreview.law.pitt.edu (no OAI or WordPress)) | 47 |
| 13 | Buffalo law review | 21 | 593 | OpenAlex `S32111612` (own site: oai digitalcommons.law.buffalo.edu buffalolawreview) | 45 |
| 14 | Depaul law review | 20 | 2257 | OpenAlex `S2764884517` (own site: oai via.library.depaul.edu law-review) | 220 |
| 15 | Temple law review | 19 | 18 | wp www.templelawreview.org (PC: host refused in cloud) |  |
| 16 | Oregon law review | 19 | 23 | none yet; own site scholarsbank.uoregon.edu (no OAI or WordPress) |  |
| 17 | Rutgers law review | 17 | 30 | none yet; own site rutgerslawreview.com (no OAI or WordPress) |  |
| 18 | Nebraska law review | 16 | 1784 | OpenAlex `S2764609088` (own site: oai digitalcommons.unl.edu nlr) | 162 |
| 19 | Boston College Law Review | 15 | 2533 | OpenAlex `S48599909` (own site: oai lawdigitalcommons.bc.edu bclr) | 249 |
| 20 | Villanova law review | 14 | 2079 | OpenAlex `S2764889508` (own site: oai digitalcommons.law.villanova.edu vlr) | 217 |
| 21 | Houston law review | 12 | 319 | OpenAlex `S4306512352` (own site: own site houstonlawreview.org (no OAI or WordPress)) | 15 |
| 22 | Wake Forest law review | 12 | 36 | none yet; own site www.wakeforestlawreview.com (no OAI or WordPress) |  |
| 23 | Wayne law review | 11 | 0 | wp waynelawreview.org (PC: host refused in cloud) |  |
| 24 | West Virginia law review | 10 | 1577 | OpenAlex `S88466033` (own site: oai researchrepository.wvu.edu wvlr) | 142 |
| 25 | University of Kansas Law Review | 10 | 479 | OpenAlex `S4210222763` (own site: wp kansaslawreview.ku.edu posts) | 32 |
| 26 | Arkansas law review | 10 | 281 | OpenAlex `S4306503044` (own site: oai scholarworks.uark.edu alr) | 26 |
| 27 | Alabama law review | 10 | 23 | oai scholarship.law.ua.edu set `ualaw_alr` (PC: host refused in cloud) |  |
| 28 | Albany Law Review | 9 | 740 | OpenAlex `S2764457860` (own site: own site albanylawreview.org (no OAI or WordPress)) | 113 |
| 29 | Connecticut law review | 9 | 103 | OpenAlex `S107875136` (own site: oai digitalcommons.lib.uconn.edu law_review) | 11 |
| 30 | Tennessee law review | 9 | 35 | none yet; own site tennesseelawreview.org (no OAI or WordPress) |  |

16 harvested through OpenAlex in the cloud (1,544 articles added, 901 more waiting for the PC relevance check); 4 have an
own-site route the cloud cannot reach (George Washington, Temple, Wayne: WordPress; Alabama: Digital Commons); 10 have no
harvestable route yet (OpenAlex too thin and no OAI or WordPress site).

### Wave 2 (core specialist journals; routes to check)

Constitutional law journal, The American journal of jurisprudence, Supreme Court Economic Review, University of Pennsylvania journal of constitutional law, Saint Louis University public law review, Texas Journal on Civil Liberties & Civil Rights, Washington University jurisprudence review, Texas Review of Law & Politics, University of St. Thomas Journal of Law & Public Policy, First Amendment Law Review, Harvard journal on legislation, Stanford Journal of Civil Rights & Civil Liberties, Administrative law journal, The Journal of law & politics, Journal of the National Association of Administrative Law Judges, George Mason University civil rights law journal, Seton Hall legislative journal, New York University journal of legislation and public policy, Alabama civil rights & civil liberties law review, Cardozo public law, policy, and ethics journal, Cato Supreme Court review, Hamline journal of public law, Mid-Atlantic Journal on Law and Public Policy, Syracuse Journal of Legislation and Policy, Temple political & civil rights law review, Texas administrative law journal, The federal courts law review, The Georgetown journal of law & public policy, The Kansas journal of law & public policy.

### Waves 3 to 8 (from Dec 22)

Harvested in the cloud with `scripts/journal_harvest.py` from the journals' own Digital Commons repositories (full back files,
better metadata than OpenAlex), with OpenAlex only for citation counts matched by title, year and volume. Clear matches (title
or subject names a constitutional subject) are added at once; the rest wait for the PC's relevance check. Predecessor titles
with their own volume numbering are separate journals (Dickinson and Penn State; Land & Water, Wyoming L.J. and Wyoming L. Rev.;
Texas Wesleyan and Texas A&M; Antioch and UDC). Repositories that date old issues by upload day get the year from the volume
(`VOL0` in `build_new_openalex.py`). Journals whose site refuses automated requests (403) or has no repository, feed or
OpenAlex coverage are left out; `ops/journal-gap.csv` gives the reason for each.

- Wave 3 (Dec 22): 20 journals, 3,650 articles added, 1,320 waiting for the relevance check.
- Waves 4 and 5 (Dec 22): 39 journals, 7,485 articles added, 2,599 waiting. Touro's unsigned yearly case digests are left out.
- Waves 6 to 8 (Dec 22): 33 journals, 3,054 articles added, 898 waiting.

- Finished on the PC (Dec 22): 2,230 of the 4,817 waiting articles added. Claude read the 1,175 yes answers whose title and
  abstract named no constitutional subject and dropped 418 (mostly statutory cases passed for naming the Supreme Court).

Steps on the PC after a wave (ids = its rows of `sources_new.tsv`): `journal_harvest.py --cites`, `build_new_openalex.py`,
`local_llm_relevance.py`, `cite_lookup.py`, `merge_new.py`, `merge_authors.py --apply`, `fix_text.py`, then the README chain with
`build_court_articles.py`, `fulltext_cites.py build` and `build_authors.py`, which need the PC's caches.

All 156 journals of waves 3 to 8 are in `ops/journal-gap.csv`. To add one later: check its routes and add them to `ROUTES` in
the script, then `python scripts/journal_gap.py --openalex --apply N` and the chain in README "Additional journals".
