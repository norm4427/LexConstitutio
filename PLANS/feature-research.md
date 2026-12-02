# Feature research: aggregators, court statistics, Lexis/Westlaw mechanics

Research and planning only (Dec 2, 2026). About 13 searches of public product and help pages, no paid content, no logins.
Method: skimmed README.md, ROADMAP.md, Storyboard.txt and the routes in `docs/app.js`, then compared. Search snippets were
secondary-source summaries in places; items marked (verify) should be checked against the product's own page before the build.

Effort: S = under a day, M = a few days, L = a week or more. Value: H / M / L for this site's audience (students, scholars, enthusiasts).
Free-sources rule: anything that needs paid data (Westlaw/Lexis headnotes, KeyCite flags, Hein download data) is "not feasible".

## 0. What the site already has (do not rebuild)

- Articles (~25,900): full-text search, topic taxonomy, filters, author pages (being expanded), Bluebook/BibTeX, OpenAlex counts with decade
  percentiles, "Most cited" sort, rankings by topic/decade/journal, article pages with Summary / Citations tabs (cites, cited by, Court cites),
  My list (Saved / Read / Notes).
- Supreme Court (~29,100 cases): Authorities, Parties & advocates, In the media, Citations, Precedents panel, `case_impact.js` (later Court
  citations + PageRank per case), Statistics tab per Term (Harvard-style tables, vote splits, agreement matrices, `precedentAlteration` count),
  justice pages (SCDB direction, Martin-Quinn by term, institutionalism), vote model with predictions for pending cases, current docket, statutes.
- Originalist's Corner, library reader with highlights/notes, annotated Constitution, Companion dictionary, Books, Learning (guide, outlines, flashcards).
- Missing: cross-term trend charts, clickable lists behind counts, text-level analysis of opinions, alerts, citator-style treatment of cases,
  unified search, export of lists, downloadable data.

## A. Article aggregators: common features

| Feature | Who does it | Site already has? | Free data source | Effort | Value |
|---|---|---|---|---|---|
| "Cited by" with a click-through list, plus "Related articles" | Google Scholar, Semantic Scholar, arXiv Bibliographic Explorer | Cited by: yes (`artrefs-*.js`). Related: no | OpenAlex `related_works` and shared references/topics (already have OpenAlex IDs) | S | M |
| Search within citing articles ("search within articles citing X") | Google Scholar | No | Existing `artrefs-*.js` + current search index | S | M |
| Influential citations / citation context (how the citing work uses it) | Semantic Scholar (intent: background/method/result; "influential" flag) | No | Semantic Scholar API is free with a key (verify terms); or the local Ollama model on the sentence around a citation, checked mechanically | M-L | M |
| One-line TLDR on every result | Semantic Scholar | Summaries exist on article pages, shown only on the page | Existing summaries; shorten with the local model, label AI | S-M | M |
| Author profile with downloads/citations/h-index, sort by recent popularity | SSRN, Hein ScholarCheck, Google Scholar | Author pages in progress ("author-pages" session); counts exist | OpenAlex author works counts (cites, h-index computed locally); school/field from OpenAlex author affiliation | M | H |
| Top-10 / rankings lists by recent downloads | SSRN eJournal Top Ten, Hein ScholarRank (monthly top 250 authors) | Rankings by topic/decade/journal exist; no author ranking | Author rankings from OpenAlex counts (citations only; SSRN/Hein download data is not free: not feasible) | S | M |
| Journal prestige metric (h5-index and similar) | Google Scholar Metrics | Journal rankings by cited counts exist | Compute from OpenAlex (5-year, 2-year mean citations) | S | L-M |
| Alerts for new items on a topic, author or cite | Google Scholar, SSRN, Semantic Scholar feeds | No | Static site: offer RSS/Atom feeds per topic, author, and "new articles" generated at build time; no accounts, no email | M | M |
| Saved library with folders/tags, export (RIS, BibTeX, CSV) | Google Scholar My Library, Zotero-style tools | My list with Bluebook + BibTeX; no folders | All local (localStorage) | S | M |
| Browse by category plus facet counts | SSRN networks, PhilPapers (thousands of topics) | Taxonomy (5 areas, 29 topics) and filters | Existing tags | S | L |
| "Readership map" and live download activity | Bepress/Digital Commons dashboard | No | Needs repository logs: not feasible | - | - |
| Linked artifacts ("Code" tab, data tab on a paper) | arXiv / Papers with Code | Analogue: "Court cases that cite this article", free copies | Possible analogue: SSRN/author page links, replication data via OpenAlex | M | L |
| Open API / bulk data download | Semantic Scholar, OpenAlex, Papers with Code (CC BY-SA) | No | Our own data: publish `articles` and `cases` as CSV/JSON downloads with credits (check that each field is free to redistribute; counts from OpenAlex are CC0) | S | M |

## B. Court statistics: how others report, and metrics to add

Sources reviewed: SCOTUSblog Stat Pack (per-Term since OT1995: opinions by sitting, circuit scorecards, vote splits, unanimity,
justice agreement), Empirical SCOTUS (Adam Feldman: argument statistics, dissent tone, deference, attorney demographics), Supreme
Court Database and its `precedentAlteration` flag (per case, not per precedent), Martin-Quinn scores (through the 2021 Term in
the version the site uses; a newer file for the 2024 Term was noted), Oyez (case records, free CC BY-NC text), Kalshi and FantasySCOTUS style
prediction markets (not free data; Kalshi's own litigation is a news item, not a data source).

The site already matches the HLR/Stat Pack core (the Statistics tab). The Storyboard's concern is that everything is within one Term.

| Metric / visual | Who does it | Site data now | Free source | Effort | Value |
|---|---|---|---|---|---|
| Subject matter share over time (stacked area by decade/Term) | SCDB papers, Epstein-Landes style research | `stats.js` per-Term subject counts (SCDB `issueArea`) | SCDB (already loaded) | S | H |
| Overrulings / precedent alterations over time, and click-through to the cases | SCDB `precedentAlteration`; Wikipedia "list of overruled Supreme Court decisions" | Count per Term shown; the list of cases is not clickable | SCDB flag (case-level) plus Wikipedia list (CC BY-SA) to name the precedent overruled; verify by reading the opinion text | M | H |
| Direction (liberal/conservative share) over time and by Chief Justice era | Martin-Quinn, SCDB | Per-Term direction exists | SCDB | S | M |
| Unanimity and 5-4 rate over time, with cases behind each point | Stat Pack, Empirical SCOTUS | Per Term tables | SCDB | S | M |
| Median justice and Court-ideology line (Martin-Quinn "median") | Martin-Quinn, Epstein-Segal | Justice pages have MQ by term; no Court median chart | Martin-Quinn file (free; extend past 2021 Term with the newer file if the licence allows) | S | M |
| Reversal rate by lower court / circuit scorecard | Stat Pack | Dispositions by lower court exist per Term | SCDB | S | L-M |
| Time from argument to decision, days from cert to decision, by Term | Empirical SCOTUS | Dates exist for argued/decided; not charted | SCDB `dateArgument`, `dateDecision` | S | M |
| Opinion length, readability, citation counts per opinion | Empirical SCOTUS, text-analysis literature | Opinion texts cached (`data/raw/aibriefs/op`) | Opinion text (public domain) | M | M |
| Argument metrics: justice talk time, who speaks to whom, advocate win rates, repeat advocate counts | Empirical SCOTUS, Oyez | Transcripts linked; advocates in Parties tab | Oyez transcripts (CC BY-NC, credit) and Court transcripts (public domain) | L | M-H |
| Justice-to-justice agreement over time (heatmap) | Stat Pack (per Term) | Per-Term matrices | SCDB | S | M |
| Number of cited authorities per Term; most-cited precedents each Term; "most cited law review articles by the Court" | Hein, HLR, legal scholarship | Case citations built; Court-cited articles built | Existing data | S | M |
| Amicus briefs filed per case and by organisation | Empirical SCOTUS, Legalytics | Parties tab has briefs on cases with docket data | Court docket pages (already scraped) | M | M |
| Crowd/market probability next to the model | FantasySCOTUS, Kalshi | Model predictions exist | Not free or licensable: not feasible | - | - |

## C. Lexis / Westlaw mechanics (public product pages only)

| Mechanic | What it does | Replicable free? | Site starting point | Effort | Value |
|---|---|---|---|---|---|
| Citator (KeyCite red/yellow flags, Shepard's signals: red, orange, yellow, green, blue "A") | Colored status showing whether a case is still good law and how later cases treated it | Partly. Free proxy: "Overruled / limited by" from SCDB `precedentAlteration` plus later Court citations from `case_impact.js` and the Court's own language ("overruled", "abrogated", "limited") in citing opinions, checked mechanically | `case_impact.js`, `case_cites*.py`, citing-opinion texts | L | H |
| "Reason for the signal" (cites the passage behind the flag) | Quotes the citing sentence that drove the flag | Yes once the proxy above works | Same | M (after citator) | H |
| Citing references list with depth of treatment, sortable (Shepard's "analysis" blue A, KeyCite depth stars) | Ranks later cases by how much they discuss the case | Yes: count mentions per citing opinion (already counting mentions for Authorities) | Authorities/mentions data | M | H |
| Headnotes and West Key Numbers / Lexis Topics | Editorial classification of each point of law (Westlaw: 400+ topics, 98,000+ issues) | West's numbers are proprietary: not feasible. Free analogues: SCDB `issue` codes, the site's topic tags, CAP reporter headnotes pre-1930, official syllabus | `case_summaries`, `issue` in `stcases-*.js` | S-M (surface existing codes as "Legal issues" chips linking to lists) | M |
| Annotated statutes / Notes of Decisions | Statute text with the cases applying each section | Yes: Constitution Annotated and the site's Statutes (137) and annotated clauses already do much of this; extend to U.S. Code sections via SCDB statute codes and CourtListener cites | `statutes.js`, `clause-articles.js`, `constitution.js` | M | M |
| Secondary-source linking (treatises, law reviews at a point of law) | "Secondary sources" panel on every case or statute | Yes: link articles to the cases and clauses they discuss | Article side pane, `clause-articles.js` | M | H |
| Brief Analyzer / Quick Check (upload a brief, get recommended cases, warnings on cited authority, table of authorities) | Citation extraction + citator check + suggested missing authority | Core is feasible entirely client-side: paste text, extract case cites, match to site cases, show status and "also cite" suggestions. Never uploads or stores | Cite parser exists (`cite_lookup.py`; needs a JS port) | M-L | M-H |
| Alerts (KeyCite alerts, Lexis alerts) | Email on new treatment | Static feeds only (see A) | Daily refresh scripts | M | L-M |
| Folders, history, annotations, sharing | Workspace for a research project | My list/notes are localStorage; add folders and "research trail" (recent views) | `#/saved` | S-M | M |
| Natural-language / AI research assistant (Westlaw Edge/Advantage, Lexis+ AI) | Answers with linked authority | Out of budget and out of the free-sources rule for a hosted LLM. Possible: semantic search over existing summaries using a precomputed embedding index built locally | Local model | L | M |
| Docket tracking and analytics (Lexis Context judge analytics, Legalytics-style) | Statistics per judge, counsel | Paid data: not feasible for lower courts. Supreme Court only, from SCDB and Oyez, is possible and overlaps B | Justice and advocate pages | M | M |

## D. Cross-cutting enhancements that overlap existing storyboard items

1. **Unified smart search (storyboard: smarter search).** Search currently returns articles only. Add typed result groups (Cases, Justices,
   Articles, Authors, Books, Statutes, Corner texts, Guide), detect case-name and citation patterns ("410 U.S. 113", "Roe v. Wade"),
   rank the best guess first. All local, no new data. S-M, value H.
2. **Integrated opinions (storyboard: opinions with hyperlinks).** Citator, mentions and "Cited by" depend on parsed opinion text. Doing the
   parse once (cites, quotations, footnotes, page breaks) feeds opinion hyperlinks, citator proxy, Brief Analyzer, argument metrics. L, value H.
3. **Author pages (storyboard).** Add school/affiliation, areas, h-index, "cited by Court", amicus briefs signed, co-authors. M, value H.

## E. Ranked shortlist: next steps

1. **Trends charts across terms with click-through lists** (subject share over time, overrulings over time, unanimity/5-4 over time, direction over time). Data already loaded; closes the Storyboard's "click the count and see which cases". S-M, H. Owner: the stats-trends work already running; extend rather than restart.
2. **Overruled-precedents list and case flags** ("Overruled by ..." badge and a page listing every alteration with the overruled case named, verified from opinion text). SCDB flag plus Wikipedia list. M, H. Becomes the foundation for item 5.
3. **Unified typed search** (D1). S-M, H. Overlaps storyboard "smarter search".
4. **Integrated opinion reader with hyperlinks** (D2), starting with the most-cited 500 cases and those with free text already cached. L, H. Overlaps storyboard.
5. **Free citator proxy**: treatment signal, "reason" passage, and citing references ranked by depth of discussion, on each case page. L, H. Needs 2 and 4.
6. **Author pages upgrade** (affiliation, areas, h-index, amicus, Court citations). M, H. Overlaps storyboard author pages and the author-pages session.
7. **Related articles, "cited by" search and TLDRs** (OpenAlex related works, label AI where model-written). S-M, M.
8. **Paste-a-brief checker** (client-side Quick Check analogue: extract cites, show status, suggest also-cite cases). M-L, M-H. Needs 5.
9. **My list upgrade**: folders, export to RIS/CSV, "research trail"; static RSS feeds for new articles, topics, authors. S-M, M.
10. **Open data downloads** (CSV/JSON of articles, cases, trends) with credits. S, M.

Not feasible under the free-sources rule: West Key Numbers and headnotes, KeyCite/Shepard's flags themselves, Hein download and ScholarRank data,
SSRN download counts, Bepress readership maps, prediction-market prices, Lexis/Westlaw judge and counsel analytics for lower courts.
(CourtListener citation data needs an account key that the owner already supplied; use it only through documented API terms.)

## Sources consulted (public pages)

SSRN author/ranking help (Elsevier), Semantic Scholar product/API pages, Google Scholar help and library guides, arXiv and Papers with Code,
Digital Commons help center, HeinOnline ScholarCheck and Villanova guide, SCOTUSblog Stat Pack archive, Empirical SCOTUS stat pack and Legalytics,
Supreme Court Database (precedentAlteration), Martin-Quinn scores site, Thomson Reuters (Key Numbers, Quick Check), LexisNexis (Shepard's signals and
Brief Analysis), UC Davis law library guide. Not found by search: Oyez feature list, FantasySCOTUS accuracy figures.
