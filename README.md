# Lex Constitutio

A PhilPapers-style hub for constitutional law. It is a static site (`docs/`) built from openly published metadata.

## Sections
- **Articles:** about 25,900 constitutional law articles from 44 journals. Includes full-text search, a topic taxonomy (5 areas, 29 subtopics), filters, author pages, and Bluebook and BibTeX citations.
- **Most influential (in Articles):** OpenAlex citation counts with a percentile within each decade, a "Most cited" sort, and rankings by topic, decade and journal.
- **Supreme Court:** about 29,100 cases: about 8,500 from Oyez, plus every other Supreme Court Database case (1791–2025) with a name, citation, date and recorded vote (about 20,600, mostly before 1955; `add_scdb_cases.py`). Those show the citation, date, each justice's vote, and links to the opinion in the *United States Reports* (Library of Congress) and on Justia. The Oyez cases have a summary, the official one-line holding (recent terms), and an opinion PDF (supremecourt.gov or Library of Congress). Argument and opinion-announcement audio plays on the page with a synced, click-to-seek transcript.
- **Justice ratings (Justices):** each justice's page shows a liberal–conservative score (share of liberal votes as coded by the Supreme Court Database, the same measured against the colleagues in the same cases, and Martin–Quinn scores through the 2021 Term) and an institutionalism score (voting with the majority, not writing separately, not concurring only in the judgment, not joining overrulings of precedent or decisions striking down laws, each measured against colleagues). The method is described on the page (`build_ratings.py`).
- **Vote prediction (Justices):** for each sitting justice, a model of their vote (for the petitioner or the respondent), following the forecasting literature (Katz, Bommarito & Blackman 2017; Martin, Quinn, Ruger & Kim 2004; research notes on what moves accuracy in the build's docstring): the average of Court-wide boosted trees and a random forest, chosen on the 2016–2021 Terms over boosted trees alone, the forest alone, regularized logistic regression and a per-justice choice of model; tested on the 2022–2025 Terms, each Term predicted only from earlier ones (`build_models.py`). Predictors: issue, lower court and its recent reversal rate, parties, the direction of the decision below (estimated for pending cases), the justice's record and lean against that direction, the justice's Martin–Quinn score from the previous Term, the United States' side, amicus briefs per side (docket pages, `build_case_facts.py`) and oral argument: questions and words to each side, interruptions of counsel and who asked each side's first and last question (transcripts, `build_arguments.py`). Each pending case's page shows each justice's predicted vote, each side's chance of winning, the chance of each split and the likeliest split, from a joint model that keeps the nine probabilities exactly (unanimous either way, up to the most those probabilities allow, or contested with a Court-wide and a lean-weighted factor; fitted to the 2016–2021 splits). Test, 226 cases of 2022–2025: winning side 73.0% (always reversing: 66.4%; the Nov. 25 version 68.1%, the Nov. 17 version 71.2%), Brier 0.186; individual votes 72.0% (each justice's past reversal rate: 61.4%), log loss 0.562; the actual split got 14.7% average probability (past frequencies 12.2%). Naming the likeliest split was right in 37% of test cases, against 29% for naming the likeliest divided split whenever unanimity is under 50% and 23% for counting the justices above 50%.
- **Statistics (in Supreme Court):** term-by-term tables after the *Harvard Law Review*'s annual "The Statistics" for every Term 1791–2025: opinions written, dissenting votes, agreement matrices, unanimity, vote splits, 5–4 coalitions, dispositions by lower court, subject matter, and every case classed by direction and by an institutionalism index (`build_stats.py`).
- **Case pages: Authorities & quotes tab.** For every case whose merits briefs supremecourt.gov links (cases e-filed from about November 2017 on, decided and pending), and for argued cases of OT1982–2017 in which the federal government filed a merits brief (as a party or amicus curiae; from the Solicitor General's brief archive at justice.gov/osg, the government's briefs only, labelled as such), the authorities each brief relies on are read from its Table of Authorities (or, for the 1980s briefs the archive holds as retyped text without one, from the full citations in the text): cases (linked to this site's case page when the case is here, otherwise Justia or CourtListener), the Constitution (with the text and links to the Annotated Constitution clause pages), U.S. Code sections (Cornell LII, with the section's text from govinfo for each case's most-cited sections), public laws, regulations and federal rules. Above the lists, the passages of those authorities as actually quoted, verbatim and attributed, in the briefs, the Court's opinion (the slip opinion, or for older cases the U.S. Reports text from the Library of Congress) and at oral argument (`briefs_fetch.py`, `osg_briefs_fetch.py`, `build_authorities.py`). The case page has tabs: Overview (summary, opinions, briefs, audio), Authorities & quotes, and for pending cases the Predicted outcome.
- **Case pages: Parties & advocates tab.** The parties as Oyez and the docket name them, the lawyers who argued (the appearances page of the official transcript, OT2004 on, or Oyez), and counsel of record on the briefs by side, with firm or office (docket pages; contact details left out) (`build_parties.py`).
- **Headnotes and syllabi** for cases with no Oyez summary: the reporter's headnotes from the U.S. Reports for cases decided through about 1930 (Caselaw Access Project, Harvard Law School Library), and the official syllabus from the Library of Congress scans of the U.S. Reports for later cases; OCR text, labelled as such (`cap_headnotes.py`, `loc_syllabus.py`, `build_headnotes.py`). `case_summaries.py` fills the holes that pass left: CAP headnotes it misread (a headnote placed before the "Appeal from" line), LoC syllabi it misread (stopped at a page's running head, or too short for it: per curiam orders, decrees, "affirmed by an equally divided Court"), cases whose first page on the site is wrong (the true page taken from CAP's volume metadata, then the LoC PDF fetched from it), the full text of very short orders that have no syllabus (CAP, labelled "Order"), and, for important cases only, the opening of the case's Wikipedia article (CC BY-SA, attributed and linked; accepted only when its infobox gives the same U.S. Reports citation). OCR that is mostly noise is left out. Only about 3,800 Oyez cases have Oyez's facts or conclusion; the rest show these texts. About 300 cases (4 of the important ones, three of them unreported cases printed in appendices) still have no summary of any kind.
- **AI-generated case briefs** for cases with no Oyez summary: facts, procedural history, question, holding, reasoning, separate opinions and disposition, written by Claude from the opinion PDF and shown under a prominent AI-generated notice. Quotations are checked verbatim against the opinion text; a brief that fails is regenerated once, then dropped. Queue: most-cited cases first, then the most recent, then the rest (`build_ai_briefs.py`; generation needs the `anthropic` package and Claude API credentials).
- **Case pages: In the media tab.** Podcast and show episodes that discuss the case (Advisory Opinions, SCOTUSblog, Strict Scrutiny, Divided Argument, 5-4, SCOTUScast, SCOTUStalk, We the People, Amarica's Constitution, More Perfect, Amicus, C-SPAN Landmark Cases, Make No Law, Constitutional, Bound By Oath, Opening Arguments, The Citizen's Guide to the Supreme Court and others), starting at the episode's chapter on the case when its description marks one; other videos whose titles name the case; and, for cases decided before 1964, newspaper pages printed in the weeks after the decision (Chronicling America, Library of Congress, public domain). Videos use the site's generated thumbnails and YouTube's privacy-enhanced embedded player; matching errs on the side of leaving an episode out (`media_fetch.py`, `build_media.py`). Without a YouTube Data API key only each show's latest 15 episodes (RSS) are read; with `YT_API_KEY` the full back catalogs and searches for older cases.
- **Current docket:** undecided cases for the current Term with the Court's argument calendar, status, questions presented, merits and amicus briefs, transcript PDFs, and argument audio (Oyez, or the Court's own MP3 until Oyez posts it). Every case page has a Precedents panel listing cases named in the Oyez summary and the most closely related decisions.
- **Lectures:** about 360 lectures and debates from law schools, universities and constitutional institutions, embedded from YouTube. There is no Lectures tab; the Beginner's Guide shows the ones that fit each topic under "Lectures and debates" (`scripts/guide_lectures.py`). The old `#/lectures` page still works for existing links.
- **Beginner's Guide:** 20 beginner topics (overview, Wex link, explainer videos, landmark cases, starter books and articles), followed by an advanced doctrine section in 14 parts and 52 sections. The advanced section has original doctrinal summaries, black-letter tests, 179 linked cases, and excerpts from the opinions (`scripts/advanced/*.md`).
- **Originalist's Corner:** 37 topics with passages from Blackstone, Tucker, Story, Kent, Vattel, Locke, The Federalist, Madison's Notes, founding documents and the acts of the first five Congresses, plus an on-site library of full texts.
- **Originalist's Companion:** a button in the bottom-right corner of every page with the Constitution (searchable; select a word to look it up; annotated clauses link to their annotation, opening beside the page) and one dictionary searching Johnson (1755), Bailey (1755), Webster (1828), the law dictionaries of Bouvier (1856), Burrill (1860) and Black (1891), and the legal glossary together (`docs/app-companion.js`).
- **Library and reader:** full texts read in a book reader (contents drawer, progress bar, text size, remembered place), grouped on the library page and the Originalist's Corner into philosophical foundations, English law and colonial precedents, the Revolutionary argument, framing and ratification, and early practice (a first row per section, "View all" for the rest), then later historical documents and Congress's legal research. Founding era: Story, Blackstone (all four books), Locke (complete 1690 first edition), Sidney's *Discourses*, Harrington's *Oceana*, the Anti-Federalists (Centinel, the Federal Farmer, the Pennsylvania Minority, Randolph, Warren, Monroe), Federalist pamphlets (Wilson's State House Yard speech, Coxe, Hanson), Paul Leicester Ford's *Pamphlets on the Constitution* (Warren's Columbian Patriot, Jay, Noah Webster, Melancton Smith, Dickinson's Fabius, Mason's Objections and Iredell's reply, the Federal Farmer) and *Essays on the Constitution* (Agrippa, Cato, Sydney, Luther Martin, the Landholder, Sherman), state papers of 1789–1800, Madison's *Journal of the Debates*, Farrand's *Records* (vols. I–III), *Elliot's Debates* (the state ratifying conventions, vols. II–IV), the *Annals of Congress* for 1789–90 (the Bill of Rights debates), Kent's *Commentaries* (vol. I), Wilson's *Lectures on Law* (1804 edition, complete), Montesquieu (all 31 books), Jefferson's *Notes on the State of Virginia* and *Summary View*, Tocqueville, Paine's *Common Sense*, Dickinson's *Letters from a Farmer*, Adams's *Novanglus* and *Thoughts on Government*, Otis, *Cato's Letters*, Grotius, Hume's *Political Discourses*, *Constitutions and Charters from Other Countries* (French 1791 with the 1789 Declaration, Weimar 1919, Irish Free State 1922, Japan 1946, the Universal Declaration; Wikisource, public-domain or government-work texts; the German Basic Law and the European Convention were left out because their translations' licences are unclear), Aristotle's *Treatise on Government* (Ellis trans.), Machiavelli's *Discourses* (Thomson trans.), Hobbes's *Leviathan* and Rousseau's *Social Contract and Discourses* (Cole trans.; Project Gutenberg), Milton's *Areopagitica*, Paine's *Rights of Man* and *American Crisis*, McKechnie's *Magna Carta* commentary, Hallam's *Constitutional History of England*, Burke's American speeches, Price's *Two Tracts on Civil Liberty*, Curtis's *History of the Origin, Formation, and Adoption of the Constitution*, the annual messages of Washington, Adams, Jefferson and Madison, Marshall's *Life of George Washington* and Tucker's *Dissertation on Slavery*; later documents: Webster's *Select Speeches*, the complete Lincoln–Douglas debates of 1858, Douglass's writings and addresses on Reconstruction and civil rights, the *Dred Scott* opinions (Howard's report), Ross's *History of the Impeachment of Andrew Johnson*, Blaine's *Twenty Years of Congress* (vol. II), Lynch's *The Facts of Reconstruction*, and documents from Webster and Jackson to Lincoln, Douglass, Du Bois, Wilson, Truman, Eisenhower and Johnson (Wikisource, Project Gutenberg and the Text Creation Partnership's CC0 transcriptions of Evans and EEBO imprints; `library_books.py`), plus the whole *Constitution Annotated* and every downloaded CRS Legal Sidebar (`library_gov.py`). Select text to highlight it (four colours, a note per highlight); a Notes pane beside the text takes notes per chapter with "insert quote" (cited), copies them as rich text for OneNote and downloads .md/.html; highlights list in the contents drawer and on the book page, and export as text or Markdown. All of it is kept in the browser's localStorage (`docs/app-annot.js`); **My notes** (★ menu, `#/notes`) gathers every chapter's notes by book, to copy for OneNote or download as Markdown/HTML.
- **Side by side:** links in a page's text to the Originalist's Corner or the library from other sections, and to justices, articles and other cases from a case page, open beside the page instead of replacing it (navigation, such as the header, breadcrumbs and tab rows, never does; right-click a header link for "Open side by side"). Each side has browser-style tabs (drag them between sides or along a side, close them, close either side; the last page left becomes the ordinary page again), the divider resizes, and the layout survives a reload (sessionStorage). Ctrl/Cmd/Shift/middle-click and screens under 900px behave as before. Tabs are the site in frames (`?embed=1` hides the header and footer, and frames reuse the page's article index rather than loading it again) (`docs/app-split.js`). OneNote itself can't be embedded (it sends `frame-ancestors 'self'`), so "Open OneNote" opens it in a window alongside.
- **Quizzes:** 5 multiple-choice questions at the end of each beginner topic, and 4–8 Socratic-style case questions at the end of each advanced part (`scripts/quizzes/*.txt` → `build_quizzes.pl`). Answers show explanations, and the best score is kept in the browser.
- **Statutes (in Supreme Court):** 137 federal statutes the Court has interpreted, each with a multi-paragraph summary (Wikipedia, CC BY-SA), its Congress, public law and Statutes at Large citation, a link to its text (uscode.house.gov, GovInfo or Wikisource), area tags, and the cases that turned on it (Supreme Court Database statute codes) or name it (case summaries and Oyez facts). Statute names in case summaries show a two-sentence description on hover and link to the statute page (`build_statutes.py`).
- **Learning Center:** flashcards and games.
  - *Flashcards:* "The Basics" (the 100 most important cases), the topic decks, and "Every case, term by term": a deck for each Term with every other decided case that has an Oyez summary, grouped by Chief Justice (`build_flashcards_terms.py`; loaded only when a Term deck is opened).
  - *Games* (essential cases only): Match-up, Choose the Ruling (decoys are the ruling reversed plus other cases' rulings on the same subject, at least as long as the real answer), Overruled, Current Events (cases on the current docket), Who Wrote It?, and Timeline (`build_games.py`). Best scores are kept in the browser.
- **Narration:** a Listen button on each guide topic and advanced section plays a Kokoro (open-weight) narration and highlights each paragraph as it is read; click a paragraph to jump to it. Names and terms are checked against Wikipedia, Wiktionary and the CMU dictionary first (`pron_scan.py`, `narrate_all.py`). Constitution Annotated narration is written to `../audio-r2/` and plays once a public bucket URL is set in `LC_AUDIO_BASE`.
- **Annotated Constitution (Originalist's Corner):** every one of the text's 134 clauses and sections opens a panel (149 panels, `clauses.py`) with the Constitution Annotated commentary, a Wikipedia overview for the best-known clauses, leading cases by impact, scholarship, founding-era commentary and early statutes where they exist (a part with nothing behind it is left out), and a verified Cornell LII link (`build_constitution.py`, `lii_links.py`), and a word inspector with definitions from Johnson (1755), Bailey (1755), Webster (1828), Bouvier (1856), Burrill (1860) and Black (1891), including multi-word terms such as "letters of marque and reprisal" and "bill of attainder" (`build_dictionaries.py`).
- **Article pages:** a side pane lists the Supreme Court cases and indexed articles named in the article's title and abstract. The repositories serve full-text PDFs behind bot protection, so full text is not scanned.
- **Topic flashcards (Learning Center):** 1,794 spaced-repetition flashcards for 560 essential Supreme Court cases in 20 topic decks. Cards are graded Again / Hard / Good / Easy (Anki-style SM-2 scheduling), with daily limits, sibling burying and per-profile progress in localStorage (export/import to move devices), plus a stats view. "What did the Court decide?" answers have three parts: Background (Oyez facts of the case, including what the law at issue says), Ruling (Oyez description and conclusion, plus the vote) and Importance (the advanced-section notes, the Constitution Annotated, and Congressional Research Service Legal Sidebars published after the decision; both public domain). Oyez text is CC BY-NC 4.0, so it is credited and linked on every card and the site must stay non-commercial.
- **Books:** about 290 scholarly works on constitutional law, history and the Court, 73 of them marked essential (`scripts/books.json`) with covers, Goodreads ratings, matched law review book reviews, and Amazon, publisher, Goodreads and Open Library links. Guide topics link 1–2 introductory books each.
- **My list:** a saved bibliography with Bluebook and BibTeX export.
- **Research assistant (`#/ask`; Supreme Court menu, header search, search results):** type a question and get the passages from the site's own sources that answer it, ranked and linked, with "What the sources say" above them: up to five sentences quoted word for word from the best human-written sources (supremecourt.gov holdings, Oyez summaries and rulings, U.S. Reports syllabi, the *Constitution Annotated*), each numbered to its source. Nothing is generated; questions, scholars' abstracts and AI-written passages are listed but never quoted; overruled cases are flagged and the overruling case is pulled in. Lay words are tried as the sources' terms ("fire" as "removal"). Runs entirely in the browser on a lazily loaded keyword (BM25) index of about 67,000 passages (`build_research_index.py`); a query downloads about 300 KB the first time and about 20 KB per word after. Offline check: `research_eval.py --test` (50 questions in `research_questions.json`; a relevant source in the top five for 45 of 50).

## Data sources
| Source | Used for | Script |
|---|---|---|
| Digital Commons OAI-PMH | 16 law reviews (Michigan, Chicago, Duke, Cornell, Constitutional Commentary, …) | `harvest.sh` |
| WordPress REST API and article pages | NYU, Texas, UCLA (and their bylines) | `harvest.sh`, `enrich.sh` |
| OpenAlex API | Harvard, Yale, Columbia, Virginia, California, Penn, Stanford, Georgetown, plus citation counts | `openalex.sh`, `openalex_flatten.pl` |
| Oyez API | Case lists (build time); facts, audio, transcripts (fetched live in the browser) | `scotus.sh` |
| supremecourt.gov | Slip-opinion PDFs and holdings (OT2017–), argument transcript PDFs | `scotus.sh` |
| Library of Congress | *U.S. Reports* PDFs (through vol. 576) | constructed in `build_extras.pl` |
| YouTube | Lecture and explainer search, embeddability check via oEmbed | `youtube.sh`, `yt_search.pl` |
| Wikipedia REST API | Guide overviews (CC BY-SA) | `wiki.sh` |
| Lonang Institute, Gutenberg, Avalon Project, Wikisource | Originalist's Corner texts and early statutes | `corner.sh`, `wikisource_retry.sh` |
| Wikisource (CC BY-SA), Project Gutenberg (public domain; official mirrors when gutenberg.org is down, plain text when there is no HTML), Internet Archive scans (public domain; OCR text cleaned automatically), the Avalon Project (Blackstone Books III–IV), Text Creation Partnership (Evans-TCP and EEBO-TCP Phase I, CC0; TEI from the TCP GitHub repositories) | Full texts in the library's book reader (Internet Archive scans, OCR cleaned automatically: Farrand I–II, Elliot, the *Annals*, Kent vol. I, Wilson's *Lectures on Law*, Montesquieu Books XX–XXXI; the Avalon Project: Blackstone Books III–IV; Gutenberg: Madison's *Journal*, Tocqueville, Ford's ratification pamphlets and essays, Hume, Webster, the Lincoln–Douglas debates, Douglass, Magna Carta, Hallam, Curtis, Marshall, Paine, Burke, Price, *Dred Scott* and more) | `library_books.py` |
| Constitution Annotated, CRS Legal Sidebars (U.S. government works) | The library's government texts | `library_gov.py` (after `conan_extract.py` and `crs_fetch.py`) |
| U.S. Reports PDFs (LOC), slip opinions, Wikisource | Opinion excerpts in the advanced section | `build_advanced.pl` (needs `pdftotext`) |
| Constitution Annotated (CRS / Library of Congress, GovInfo PDFs, public domain) | In-depth commentary in the advanced section | `conan_extract.py` (needs `pip install pymupdf`), `build_conan.pl`, `conan_map.tsv` |
| Open Library API | Book covers, ISBNs, page counts | `books.sh` |
| Goodreads search suggestions (unofficial; Goodreads has no public API) | Book ratings, descriptions | `books.sh` |
| Open Library, Goodreads, Google Books, Amazon catalog images | The sharpest available cover for each book | `book_covers.py` |
| Wikipedia (CC BY-SA), uscode.house.gov, GovInfo, Wikisource | Statute summaries and text links | `build_statutes.py` |
| Wex (Cornell LII, CC BY-NC-SA) and the U.S. Courts glossary | Hover definitions in the Beginner's Guide | `build_glossary.py` |
| OpenStax *American Government 3e* (CC BY 4.0) | The basics in each guide topic | `build_foundations.py` |
| LEME transcriptions (Johnson 1755 and Bailey/Scott 1755, CC BY 4.0); Webster 1828 (transcription from the webster1828 project, CC BY-SA 4.0); Bouvier 1856 (public domain, constitution.org); Burrill 1860 and Black 1891 (public domain, OCR of Internet Archive scans, shown only where it reads cleanly and marked OCR) | Period dictionaries: the word inspector and the Companion's dictionary | `build_dictionaries.py` |
| National Archives transcription, Constitution Annotated | Annotated Constitution | `build_constitution.py`, `clauses.py` |
| Supreme Court Database (Spaeth et al.), 2026 Release 01 and Legacy Release 07; its online codebook | Older cases, justice ratings, the Statistics tab, vote models | `scdb_codebook.py`, `add_scdb_cases.py`, `build_ratings.py`, `build_stats.py`, `build_models.py` |
| Martin–Quinn scores (Martin & Quinn, 2021 release, mqscores.quantitative.emory.edu) | Ideal-point scores by term, 1937–2021 | `build_ratings.py` (CSV in `data/raw/mq/justices.csv`) |
| supremecourt.gov docket pages | Lower court and counsel for pending cases; amicus briefs per side, the United States as amicus, CVSG for argued cases since OT2004 (vote models) | `docket.sh`, `dockets_fetch.py` (cache), `build_case_facts.py`, `build_models.py` |
| supremecourt.gov merits briefs and slip opinions (docket PDFs, e-filed cases from late 2017); U.S. Code (govinfo, 2024 ed.) | Tables of Authorities, quotations and statutory text for the Authorities tab | `briefs_fetch.py`, `build_authorities.py` |
| Office of the Solicitor General brief archive (justice.gov/osg; OT1982 on; plain-text OCR to about 2004, then PDFs; read through its title filter, as robots.txt disallows its paged listing) and U.S. Reports per-case PDFs (tile.loc.gov) | Federal government's merits briefs and the opinion text for the Authorities tab of argued cases before e-filing | `osg_briefs_fetch.py`, `build_authorities.py` |
| supremecourt.gov oral argument transcripts (OT2004–) | Each justice's questioning of each side and the United States' side (vote models) | `transcripts_fetch.py`, `build_arguments.py` |

`scripts/sources.tsv` lists the journals. `scripts/guide.json` defines the guide topics and their landmark cases. `scripts/yt_queries.tsv` defines the lecture searches.

## Rebuilding
Run these from the project root. The shell and Perl steps need Git Bash, and `build.ps1` needs Windows PowerShell.

```bash
bash scripts/harvest.sh                 # repository and WordPress journals (about 15 min)
bash scripts/openalex.sh                # OpenAlex journals and citation counts (about 250 requests)
perl scripts/openalex_flatten.pl
bash scripts/scotus.sh                  # Oyez lists and supremecourt.gov listings
bash scripts/youtube.sh                 # lecture and guide video searches
bash scripts/wiki.sh                    # guide overviews
bash scripts/books.sh                   # book metadata and ratings (cached; delete data/raw/books/<id>.* to refresh)
powershell -ExecutionPolicy Bypass -File scripts/build.ps1     # writes docs/data/articles.js
bash scripts/enrich.sh                  # bylines for new WordPress articles, then re-run build.ps1
python scripts/merge_authors.py --apply   # one author page per person: merges variant names ("Cass R. Sunstein" / "Cass Robert Sunstein"), tidies bylines, stores old-URL redirects in DATA.authorAliases; run after build.ps1/enrich.sh (omit --apply for a report in data/raw/authors/)
python scripts/author_openalex.py       # author pages: finds each article's OpenAlex work (DOI, else title search) and the OpenAlex author records; resumable, cached in data/raw/authors/, stops at the day's OpenAlex budget (re-run next day; --dois-only/--titles-only/--authors-only/--passes N)
python scripts/author_photos.py         # author pages: Wikipedia portraits from Wikimedia Commons (free licences only, credited on the page); resumable, cache data/raw/authors/photos.json; run before build_authors.py
python scripts/build_authors.py         # author pages: writes docs/data/author-info.js (photo, affiliation "per OpenAlex" with year, OpenAlex topics, amicus briefs from the Parties & advocates data); run after merge_authors.py and build_parties.py
perl scripts/build_extras.pl            # writes scotus.js, lectures.js, guide.js, books.js
python scripts/guide_lectures.py           # adds a "Lectures and debates" shelf to each guide topic (after build_extras.pl)
bash scripts/corner.sh && bash scripts/wikisource_retry.sh   # founding-era sources (Wikisource rate-limits; the retry script backs off)
perl scripts/build_corner.pl           # writes corner.js and library-*.js
python scripts/corner_curated.py       # then adds the hand-picked passages in scripts/corner_curated.json (from the library's full texts)
python scripts/library_books.py         # full texts for the book reader (docs/data/lib/, lib-index.js) from Wikisource and Project Gutenberg; cached in data/raw/library/
python scripts/library_gov.py           # the Constitution Annotated and CRS Legal Sidebars in the book reader (after conan_extract.py and crs_fetch.py)
python scripts/site_stats.py            # writes site-stats.js: the counts quoted in the home page, section intros and About (run after rebuilding data)
perl scripts/build_advanced.pl         # writes advanced.js from scripts/advanced/*.md
bash scripts/conan_fetch.sh && python scripts/conan_extract.py && perl scripts/build_conan.pl   # Constitution Annotated commentary (PDFs in data/raw/conan from GovInfo)
perl scripts/build_quizzes.pl          # writes quizzes.js from scripts/quizzes/*.txt
python scripts/build_votes.py          # writes votes.js: each justice's vote (SCDB 2026_01 + Legacy 07 CSVs in data/raw/scdb/csv/, then opinion PDFs, then Oyez)
python scripts/build_justices.py       # writes justices.js: all justices with portraits (Wikimedia Commons) and Wikipedia bios; run build_votes.py again after
python scripts/justices_facts.py       # adds each justice's nomination, confirmation (Senate vote) and commission dates, education and career (Federal Judicial Center directory export; tallies from senate.gov)
python scripts/cap_fetch.py            # caches Caselaw Access Project citation data for Supreme Court cases (data/raw/cap/)
python scripts/courtlistener.py cites  # CourtListener citation counts for cases decided after CAP's data ends (needs COURTLISTENER_TOKEN; the token's 125 requests a day make this a multi-day, resumable run)
python scripts/courtlistener.py audio  # cl_audio.js: CourtListener argument recordings, played when Oyez has none or is unreachable
python scripts/build_case_impact.py    # writes case_impact.js: later Supreme Court citations + citation PageRank per case (CAP; CourtListener counts for later cases)
python scripts/build_precedents.py     # writes precedents/<year>.js: cases cited, later citing decisions, related decisions (citation coupling + co-citation), overruled by / overrules
python scripts/cap_text_fetch.py       # caches Supreme Court opinion texts from CAP's volume zips (data/raw/cap/text/, about 180 MB)
python scripts/build_crosslinks.py     # writes xl/: articles naming cases, law review articles cited in the opinions (by majority, concurrence, dissent)
python scripts/build_opinions.py --fetch   # integrated opinion text: caches CAP volume HTML (page labels, footnotes) for the most-cited and essential cases (data/raw/opinions_html/)
python scripts/build_opinions.py --build   # writes docs/data/op/<id>.js + op-index.js (parsed opinions with star pages, footnotes, linked citations; format in PLANS/opinion-reader.md); --check ID spot-checks
python scripts/build_opinions_r2.py --all   # the rest of the opinions (U.S. vols 1-572, S. Ct. 134-140): shards in data/raw/op_r2/, uploaded to r2:lex-audio/scotus/op/, index in docs/data/op-index.js (resumable)
python scripts/build_opinions_slip.py --all   # opinions of 2014-2025 not in CAP: the Court's own preliminary-print PDFs from supremecourt.gov (data/raw/slip_pdf/), parsed to shards in data/raw/op_r2/ and uploaded to R2 (resumable; never replaces a CAP shard)
python scripts/build_opinions.py --syllabi   # syllabus/headnotes from the cached opinion HTML for cases with no summary (data/raw/opinions_syl.json); then python scripts/build_case_index.py
python scripts/crs_fetch.py           # caches CRS Legal Sidebars (public domain) from EveryCRSReport in data/raw/crs/
python scripts/flashcards_fetch.py     # caches Oyez case details (facts, conclusion, vote) in data/raw/oyez/cases/
perl scripts/build_flashcards.pl       # writes flashcards.js (run after build_extras.pl and build_advanced.pl)
perl scripts/flag_reviews.pl           # confirms book reviews via Open Library so they leave the article rankings
bash scripts/books_impact.sh && perl scripts/books_impact_merge.pl   # citation counts for books (Books tab only)
python scripts/books_enrich.py          # fills missing book fields: publisher and cover (Open Library), notes (books_notes.tsv), reviews (index and OpenAlex), citation counts (OpenAlex)
python scripts/books_cites.py            # book citation counts: one OpenAlex type:book query per book (cached data/raw/books/<id>.oa3.json), strict title+author match, editions summed; resumable, stops when the daily OpenAlex budget ($1 = about 1000 calls) is spent, re-run next day (--fetch N, --report)
python scripts/books_citers.py           # 'Cited on Lex Constitutio': site articles that cite each book (OpenAlex cites: filter, cached <id>.citers.json, matched to the index by title+year) -> books.js `sc`
bash scripts/docket.sh && perl scripts/build_docket.pl   # current docket, calendar, briefs (re-run weekly during the Term)
python scripts/fix_citations.py         # real citations for "584 U.S. ___" placeholders; corrects mistyped S. Ct. volumes; fills missing opinion-PDF and transcript links (checked; caches in data/raw/scotus/)
python scripts/scdb_codebook.py          # caches SCDB variable labels in data/raw/scdb/codebook/
python scripts/add_scdb_cases.py         # adds SCDB cases the site lacks to scotus.js (re-runnable; after fix_citations.py)
python scripts/build_votes.py            # again, so the added cases get their votes
python scripts/build_ratings.py          # writes ratings.js (needs data/raw/mq/justices.csv from the Martin-Quinn site)
python scripts/build_stats.py            # writes stats.js and stcases-<decade>.js (the Statistics tab)
python scripts/build_overruled.py         # writes overruled.js: every overruled/overruling pair (Constitution Annotated table from GovInfo's 2022 edition + Wikipedia's list), matched to cases, checked against opinion text; needs pdftotext and cap_text_fetch.py's cache; run after build_stats.py
python scripts/build_issues.py             # writes issues.js: SCDB issue/issueArea codes for the "Legal issues" chips on case pages and the #/issue/<code> lists (needs pandas: use Python310)
python scripts/build_citator.py [--no-cache]  # writes docs/data/citator/<year>.js + citator-index.js: later-citation depth, treatment labels and flags from the cached CAP opinion text (data/raw/cap/text); caches mentions in data/raw/citator/
python scripts/local_llm_citator.py        # local model confirms each orange/yellow candidate sentence (resumable, data/raw/citator/llm_verdicts.json); rerun build_citator.py afterwards
python scripts/local_llm_citator.py --strict  # second, stricter pass plus a mechanical proximity/agent check; the export keeps a flag only if both passes agree
python scripts/build_statute_notes.py      # docs/data/statute-notes.js: cases whose majority opinion names a statute 2+ times (statute pages, 'Also naming this statute')
# Citation network (#/network and the case-page Network tab): docs/app-network.js + docs/styles-network.css; no build script. It reads docs/data/citator/<year>.js, precedents/<year>.js, case_impact.js and overruled.js, so rebuilding those (above) refreshes it.
python scripts/build_feeds.py             # writes docs/feeds/*.xml (Atom: new articles, decided cases, overruled, one per topic, one per author with 15+ articles) and data/feeds.js; run automatically by scotus_daily.py whenever scotus.js changes, otherwise rerun after refreshing articles.js
python scripts/build_downloads.py         # writes docs/downloads/ (articles, cases, overruled, trends as CSV/JSON) and data/downloads.js for the Data page (#/data); also run by scotus_daily.py when scotus.js changes
python scripts/transcripts_fetch.py && python scripts/build_arguments.py   # argument transcripts OT2004- (supremecourt.gov) -> questioning of each side per justice
python scripts/argument_transcript_links.py   # link-only: official transcript PDF URL (1968-2003 terms) -> case "tr" field; then stamp.sh + fix_text.py
python scripts/dockets_fetch.py && python scripts/build_case_facts.py   # docket pages of argued cases OT2004- (+ pending ones from docket.sh) -> amicus briefs per side, US amicus, CVSG
python scripts/briefs_fetch.py && python scripts/build_authorities.py   # merits briefs + opinions (after docket.sh/dockets_fetch.py) -> data/auth/<docket>.js, auth-index.js (~2 h first run; resumable)
python scripts/osg_briefs_fetch.py & python scripts/osg_briefs_fetch.py --opinions --follow   # SG briefs + U.S. Reports text, OT1982-2017 (~5 h first run; resumable), then build_authorities.py
python scripts/build_parties.py         # parties, counsel of record, who argued -> data/parties/<term>.js
python scripts/build_ai_briefs.py --generate 50   # AI briefs for the next 50 cases without an Oyez summary (pip install anthropic; ANTHROPIC_API_KEY)
python scripts/brief_disposition.py --apply   # holds AI briefs whose outcome (affirmed/reversed) contradicts the Supreme Court Database; then build_ai_briefs.py --publish (--import runs this check too)
python scripts/brief_holding_check.py          # (not in use: local model too unreliable) compares local-model briefs with the official syllabus/headnotes
python scripts/cap_headnotes.py 1 350 && python scripts/loc_syllabus.py && python scripts/build_headnotes.py   # headnotes / syllabi for cases without an Oyez summary
python scripts/syllabi_both.py fetch && python scripts/syllabi_both.py build   # U.S. Reports syllabus beside the Oyez summary (docs/data/syllabi/, loaded by decade)
python scripts/build_syllabi.py   # the course outlines (docs/data/syllabi.js) from scripts/syllabi.txt. P lines: P|ref|label|note|clause ids|basis; the clause ids (site clause ids) become the "Informs" links of the Philosophical Foundations course, each with a link to the clause's page in The Founders' Constitution (University of Chicago Press / Liberty Fund; all rights reserved, so linked out and never copied; the page map is FC_PAGE in the script) and the basis, taken from that listing or the Constitution Annotated
python scripts/case_summaries.py oyez && python scripts/case_summaries.py cap && python scripts/case_summaries.py loc && python scripts/case_summaries.py wiki && python scripts/case_summaries.py recite && python scripts/case_summaries.py orders && python scripts/courtlistener.py summaries && python scripts/case_summaries.py build   # fills what build_headnotes.py left (~1.5 h first run; resumable) -> data/summaries/; `case_summaries.py coverage` prints the coverage table
python scripts/build_case_index.py   # the companion's Supreme Court case lookup: data/caseindex.js (a light row per case) and data/casesum/<decade>.js (question, summary and ruling copied from Oyez, supremecourt.gov, the U.S. Reports or labelled AI briefs, with the source named); run after case_summaries.py or any brief import
python scripts/build_search_index.py   # the smart site search (docs/app-search.js): data/search-index.js, a small index of justices, statutes, books, Guide topics, Corner topics, clauses and library texts; cases come from caseindex.js; run after rebuilding any of those
python scripts/build_research_index.py   # the research assistant (docs/app-assistant.js, #/ask): docs/data/rs/ (meta, keyword shards, text shards) from case summaries, AI briefs, commentary, constitution, articles and abstracts, Federalist, corner and statutes; run after rebuilding any of those
python scripts/research_eval.py --test     # offline ranking check for the research assistant (mirrors app-assistant.js scoring)
python scripts/media_fetch.py && python scripts/build_media.py   # In the media tab (YT_API_KEY=... for full show catalogs; LOC_N=600 for more newspaper searches, ~30 s each)
python scripts/build_models.py           # writes models.js: per-justice vote models + pending-case predictions (needs scikit-learn, scipy; ~15 min; re-run after docket.sh)
python scripts/oyez_fetch_all.py        # caches Oyez records for every case without a summary (slow; resumable)
python scripts/build_flashcards_terms.py   # writes fc-terms.js and fc-court-*.js (term-by-term decks)
python scripts/build_games.py           # writes games.js and essential.js
python scripts/build_constitution.py    # writes constitution.js (annotated Constitution) and clause-articles.js; needs data/conan_essays.json and the SCDB CSVs, and fetches the National Archives transcriptions and Wikipedia leads into data/raw/constitution/ if missing
python scripts/build_dictionaries.py    # downloads the dictionaries to data/raw/dict/; writes founding-dict.js and founding-dict-more.js
python scripts/build_glossary.py        # writes glossary.js
python scripts/build_foundations.py     # writes foundations.js (OpenStax basics for each guide topic)
python scripts/build_statutes.py        # writes statutes.js (Wikipedia is rate-limited; the script backs off and caches)
python scripts/book_covers.py           # picks the sharpest cover for each book (cached)
python scripts/pron_scan.py && python scripts/narrate_all.py guide doctrine   # narration (CPU; hours). Then: python scripts/narrate_all.py --manifest
python scripts/lii_links.py               # links each annotated clause to its Cornell LII Constitution Annotated page (verified)
python scripts/fix_indirect_links.py     # replaces Dialnet/Questia links with confirmed direct ones (or drops the article); trims book-review titles
python scripts/hlr_site.py               # Harvard Law Review pieces from harvardlawreview.org (vol. 120+), with direct links; cached
python scripts/journal_sites.py          # same for Yale, Penn, Columbia, Virginia, California, Stanford, Harvard JLPP, Cornell, Georgetown (their own sites)
bash scripts/harvest_recent.sh           # repository/WordPress journals: records added since 2023 (SINCE=YYYY-MM-DD to change), then
powershell -File scripts/build.ps1 -SourcesFile data/raw/recent_sources.tsv -OutFile data/raw/recent_articles.js   # (recent_sources.tsv = the oai/wp rows of sources.tsv)
python scripts/merge_recent.py           #   adds the pieces the index doesn't have yet
python scripts/refresh_cites.py          # citation counts: every DOI article, then title searches newest first (re-run daily; cached 30 days)
python scripts/open_copies.py            # free repository copies for JSTOR-only articles (OpenAlex; ~1,000 lookups a day without an account, cached)
python scripts/lcp_copies.py             # free copies at Duke for Law and Contemporary Problems articles (run after open_copies.py)
python scripts/free_copies.py lookup 2000   # free copies for the most-cited JSTOR-only articles: Unpaywall + journal/author repositories, SSRN checked via Crossref (run after open_copies.py; then `python scripts/free_copies.py apply`)
python scripts/s2_copies.py                # more free copies from Semantic Scholar (batch API; rate limited, rerun later to continue; cached)
python scripts/oa_title_copies.py 900        # OpenAlex title search for articles still without a free copy (~1,000 requests a day; rerun daily, cached)
python scripts/court_copies.py lookup   # phase 4: OpenAlex DOI + batched title searches, Supreme-Court-cited articles first (stops at a $0.15 reserve of the daily allowance; rerun after 00:00 UTC), then `match` and `apply`
python scripts/fix_text.py              # LAST: repairs mojibake, adds ellipses to cut-off abstracts, drops non-abstracts, tidies text
sh scripts/stamp.sh                     # version stamps so browsers load the new files
```

OpenAlex works without an API key, but unkeyed requests share a small daily budget per IP address. If `openalex.sh` starts returning errors, wait a day or add `&api_key=…` to its URL.

## Running
```bash
powershell -ExecutionPolicy Bypass -File scripts/serve.ps1 -Port 8080
```
Then open http://localhost:8080. The site is fully static, so `docs/` can be deployed to any web host. Oyez case details and audio are fetched from api.oyez.org in the visitor's browser.

## Hosting on GitHub Pages
The site is served from the `docs/` folder of the `main` branch (Settings → Pages → Deploy from a branch → `main` / `/docs`).
After rebuilding the data, commit the changed files in `docs/data/` and push, and Pages redeploys automatically.
`data/raw/` is git-ignored because it can be regenerated.

## Known limitations
- Citation counts exist for about 8,000 articles. They are mostly for journals that OpenAlex covers well, and are sparse for BYU, Northwestern, Hastings, W&M and the WordPress journals.
- OpenAlex sometimes credits a reviewed book's citations to its review. Repeated titles are flagged as reviews, but a few single reviews of famous books still rank high.
- Georgetown has little coverage in OpenAlex.
- Opinion PDFs are missing for 30 decided Oyez cases (mostly summary orders with no opinion of their own); those cases link to Justia. `fix_citations.py` fills the rest by citation or docket number, never by name: the Library of Congress U.S. Reports scans (through vol. 577), GovInfo's per-case U.S. Reports PDFs (the docket read from each PDF's caption, for volumes where the Court's citation is not in SCDB yet) and the Court's slip-opinion / preliminary-print listings; every new link is checked to return a PDF; a case filed under a non-lead docket shares the PDF of the case it was decided with (SCDB lists both dockets under one decision), and Library of Congress links found broken (memorandum orders have no file of their own) point to GovInfo or into the volume's orders file at the case's page. Argument transcripts are linked for all but 10 argued cases since 2005 (from the Court's per-Term transcript lists, by docket; a companion case gets its sibling's transcript only if the transcript's cover lists its docket).

## Before each commit

Run `sh scripts/stamp.sh` so visitors get the new files right away (GitHub Pages lets browsers cache files for 10 minutes).

## Narration pronunciations

AI narration (`scripts/narrate.py`, Kokoro voice `am_michael`) uses a pronunciation lexicon so names and legal terms are said correctly (e.g. Lujan = loo-HAHN):

- `python scripts/pronounce_fetch.py` caches sources in `data/raw/pron/`: Wikipedia pages for the case articles, the parties they link, the justices, and same-surname people; plus Wiktionary for legal Latin.
- `python scripts/pronounce_build.py` writes `scripts/pronounce.tsv` (term, phonemes, source). It keeps only words used in the narrated text whose sourced pronunciation differs from the voice engine's guess.
- `scripts/pronounce_manual.tsv` holds hand overrides, which win over the sourced entries; `-` keeps the engine's default.

## Narration

```
python scripts/pron_scan.py            # verify pronunciations of names and unusual words in every narrated section
python scripts/narrate_all.py guide doctrine   # docs/audio/ (in the repo)
python scripts/narrate_all.py conan    # ../audio-r2/ (Constitution Annotated, for Cloudflare R2)
```
Unverified words are listed in data/raw/pron/unverified.tsv; add corrections to scripts/pronounce_manual.tsv.

## Post-build fixes and additions

```
python scripts/fix_titles.py           # ALL-CAPS article titles -> title case (after build.ps1)
python scripts/retopic.py              # Jurisprudence, Democratic Theory, Taxation & Economic Regulation; "General" only as a fallback
python scripts/fix_citations.py        # "584 U.S. ___" -> real page (SCDB) or the S. Ct. citation; then rebuild flashcards
```

### Additional journals (high-impact articles only)

`scripts/sources_new.tsv` lists 39 more journals (Law Review Commons, WordPress sites, OpenAlex). Only articles whose
OpenAlex citations reach the 75th percentile of the existing index for their decade (minimum 3) are added.

```
SOURCES=scripts/sources_new.tsv bash scripts/harvest.sh
bash scripts/openalex.sh scr hjlpp uwlr utahlr smulr lcp jclc && perl scripts/openalex_flatten.pl
powershell -ExecutionPolicy Bypass -File scripts/build.ps1 -SourcesFile scripts/sources_new.tsv -OutFile data/raw/new_articles.js
python scripts/cite_lookup.py          # title lookups, ~20 per request; re-run daily until done (or set OPENALEX_KEY)
python scripts/merge_new.py            # re-runnable; replaces earlier merges of these journals
```

### Books

`scripts/books.json` holds the curated essentials (`essential: true`) plus about 230 more (`python scripts/books_more.py`).
Scope: scholarly works, or serious books by judges and legal scholars, substantially about American constitutional law,
history or theory or the Supreme Court. Books that fail (journalism, memoirs, advocacy, general history or jurisprudence)
are listed with reasons in `scripts/books_excluded.tsv`; `books_more.py` prunes them from books.json and `build_books.pl` skips them.
`bash scripts/books.sh` fetches Open Library and Goodreads data; `perl scripts/build_books.pl` (also run by `build_extras.pl`)
builds books.js, matching Open Library and Goodreads by title and whole-word author surname, and drops non-essential books
that Open Library cannot verify; then `perl scripts/books_impact_merge.pl`; then `python scripts/book_covers.py`, which checks
each ISBN against the book's Open Library work before using it for covers or the Amazon link (`scripts/book_covers_manual.tsv`
holds covers checked by eye, or `none` for the placeholder).
Last, `python scripts/books_enrich.py` fills only what is still missing: the publisher of the earliest dated Open Library
edition, an Open Library cover, the short neutral note from `scripts/books_notes.tsv` (written for the site; publisher blurbs are
not copied), law-review reviews from the article index (`rv` flag, title and author) plus reviews outside the index found through
OpenAlex (`oaReviews`), and OpenAlex citation counts for books that have none (needs OPENALEX_KEY in `.keys.env`).
- **Guide flashcards and outline decks (Learning > Flashcards, Course outlines):** `build_guide_cards.py` writes `docs/data/guide-cards.js`: 148 cards taken only from the Guide's own text (each topic's tagline and Wikipedia overview, its five quiz questions with explanations, and its OpenStax reading sections), tagged "Guide" in the app (case cards are tagged "Case"). At load time the app builds one deck per course outline ("Review all") and one per week (that week's case cards for the cases it cites plus the Guide cards for its Guide topics); each week page ends with its cards, and `#/syllabi/<course>/review` aggregates them with the games (scoped to the course; the new Guide Quiz game draws on the Guide quizzes).
- **Local-model tags for cases (Supreme Court, not live yet):** `enrich_case_tags.py` has the local model (qwen3:8b) pick 1-5 subject tags for each case from a fixed 69-tag doctrine vocabulary, using only text the site already shows with a named source (syllabus, headnotes or summary, question presented, holding). A tag is kept only if the model's supporting phrase occurs verbatim in that text and matches a keyword pattern for the tag. Review store `data/raw/enrich/case_tags.json` (most-cited cases first, resumable); sample precision is about 90% (see the script's docstring). Worker job 18 runs it after the abstracts job; flag file `data/raw/enrich/CASE_TAGS_PAUSED` stops it. **Live:** `python scripts/enrich_case_tags.py --publish` writes `docs/data/case-tags.js` (only cases with 2+ verified tags); rerun it (then `sh scripts/stamp.sh`) whenever the job has added cases. Case pages show the tags as an AI-picked chip row (tap a chip for the quoted phrase), and the Supreme Court list has a Subject (AI-picked) filter.
- **AI abstracts for articles without a real one (Articles):** `abstract_quality.py` classifies each abstract in `articles.js` (none, under 150 characters, citation/review header, JSTOR boilerplate = not real). `local_llm_abstracts.py` has the local model (qwen3:8b) write a 2-4 sentence abstract from the article's CORE full text (`data/raw/core/txt`), kept only if it passes mechanical checks (length, every "X v. Y" and 3-digit number in the text, content words in the text); review store `data/raw/abstracts/local_abstracts.json`, `--publish` writes `docs/data/ab-ai.js`, and article pages show those under the label "AI-generated summary (local model), not the author's abstract". Worker job 17 runs it after the briefs job; flag file `data/raw/abstracts/PAUSED` stops it.
