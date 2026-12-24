# Research features: the working list (Claude Code, from Dec 22, 2026)

Jack (Dec 21): find ways to make the site more useful (speed, connections between parts, easier research, the article
writer, the look, search and assistant accuracy), then build them without waiting for review. Top to bottom, one at a
time, each published when its checks pass. Remove an item from "To build" and add a line to "Live" when it ships.
Out of scope: anything marked Codex, Antigravity or Duet in ops/Storyboard.txt, and everything parked there.

## Live
- Rulemaking history on Code pages (`#/code/cfr/<t>/<p>/rules`, `#/code/fedreg/rin/<RIN>`): Dec 22.
- One Connected panel on case, U.S. Code, act and regulation pages (`build_connected.py`): Dec 22.
- Everyday words: a "Start here" card on search (96 topics, `data/plain_topics.txt`) and the same topics in the assistant,
  which now opens with the controlling decision and marks passages that rest on an overruled case. Assistant test set:
  58 of 60 questions get a good source in the top five (was 50); a few of the patterns were added after seeing misses: Dec 22.
- Connected statutes: act names beside the Code sections a decision cites, defined terms marked in section text with
  their definitions, and 60 more names in act search (FOIA, Clean Water Act, Hobbs Act): Dec 22.
- Agency guidance: 9,700 documents since 1994, each labelled by what it says about its own force
  (`#/code/guidance`, PLANS/agency-guidance.md): Dec 22.
- Assistant sources: 868 circuit splits (labelled AI-generated), 176 CRS reports with dates (older than five years: listed,
  not quoted) and whole sentences that later opinions quote. Headnotes with scanning slips are no longer quoted: Dec 22.
- Terms and connectors: every opinion that can match is found from the index, not only the top-ranked ones; the page says
  how many were read of how many; `word!` and `wo*d` look up every word; connectors work in the main search box: Dec 22.

## In progress
- DONE (Dec 22): text for 14,286 Supreme Court opinions the site lacked, from CourtListener's bulk files (build_opinions_cl.py); citing lists,
  quoted passages, "Often cited together" and reading orders rebuilt with them. Then: word index and assistant index.

## To build, ranked
Search and assistant accuracy
2. DONE (Dec 22): full lists for the very common words; results say Exact or Approximate; node scripts/search_eval.js --recall
   checks 22 connector searches against 3,411 opinions (none missed).
4. Assistant test set. Fifty graded questions, a score per change, and fixes for the misses (recent decisions first,
   overruled law labelled, a plain "nothing on the site answers this").
5. SHIPPED Dec 22: agency guidance, 2,437 most-cited U.S. Code sections (a section named in the question is quoted first), and 2,607 key
   passages as whole sentences from the opinion.
6. SHIPPED Dec 22, with subject words for cases (search by subject: 38% to 92% in the top five). "Why this result": which words matched and where, on tap.
7. SHIPPED Dec 22 (`#/coverage`; data/manifest.json lists every collection, and scripts/check_shards.py fails when a file is missing here or on R2). Coverage page: what each collection holds by court and year, what has full text, how fresh it is.

Statutes and agencies
11. SHIPPED Dec 22 for 42 U.S.C. § 1983, Title VII and 28 U.S.C. § 2254: notes of decisions by issue (scripts/build_issue_notes.py; 165 of 182
    known cases land under the expected issue). Other sections group by subsection. Next sections: Voting Rights Act § 2, 5 U.S.C. § 706.
12. WITH the administrative law thread since Dec 22. Court decisions that set aside a rule, on the rule's history.
13. SHIPPED Dec 22 (app-code-refs.js: a section's references to its own parts, ranges, "of subsection (a)", and "Limited by" notes; linked
    only when the part exists). Subsection links and ranges ("subsections (b) through (d)") checked and fixed across the Code.

Connections
14. DONE (Dec 22): split, circuit and doctrine pages list their cases, statutes and doctrines themselves; each CRS report page lists the Supreme Court cases it cites (docs/data/crs-cases.js, from build_connected.py).
15. WITH the administrative law thread since Dec 22. Agency decisions (GAO, immigration, labor) as sources in the panel and on Code sections.
16. SHIPPED Dec 22 (Citations tab), with "Cites the same cases" beside it: of 13,642 suggested pairs 74% share a hand-made doctrine page
    (cited together: 76%), and it covers 212 of the 232 decisions since 2023, against 34. "Cases cited together with this one", ranked so that famous cases don't drown the rest.
17. SHIPPED Dec 22 for the 2,437 most-cited Code sections, clauses and doctrines (left: regulations). Hover previews for statutes, regulations, clauses and splits, as cases have now.

Case research
18. SHIPPED Dec 22 (depth, treatment and years were there; added court, and majority, concurrence or dissent). Filters on citing lists: majority or dissent, court, years, depth of discussion.
19. SHIPPED Dec 22 (#/compare). Compare two cases side by side: votes, holdings, tests, cases cited by both.
20. SHIPPED Dec 22 (app-review.js: keep or rule out, New since the last recorded run, compare two searches; project files with a manifest
    that open in another browser). Results you have reviewed or ruled out in a project, and what is new since you last ran a search.
21. SHIPPED Dec 22 as the "Reading order" tab on doctrine pages. Reading list from any page: the shortest path through a doctrine, in order, with why each case matters.
22. SHIPPED Dec 22 (#/spotter, and a button in the article writer's Research tab): paste facts, get the doctrines they may raise, the words that raise them, and cases. 34 of 40 fresh
    test problems have the main issue in the first five with meaning on. Next: more patterns, a link from the article writer.

Article writer
23. SHIPPED Dec 22: statute, regulation, constitution, circuit decision, book, web and typed-in citations in Bluebook form.
24. SHIPPED Dec 22: Check flags overruled cases, quotations with no footnote, and quotations from the Constitution and circuit opinions that don't match.
25. SHIPPED Dec 22 (closest opinion sentences; it does not say which way they cut). Find support: select a sentence, get passages that back it or cut against it.
26. SHIPPED Dec 22 (Authorities view). Preemption check: articles on the site closest to the draft's title and abstract.
27. SHIPPED Dec 22. Outline view, version history, find and replace, and comments to yourself.
28. SHIPPED Dec 22. Import a Word file with its footnotes.
29. SHIPPED Dec 22. Table of authorities for the draft.

Check a brief
30. SHIPPED Dec 22 (and says which opinion a quotation comes from, warns when a dissent isn't labelled, and keeps "text not on the site"
    apart from "the opinion didn't load"). State, circuit and regulation cites, short forms and Id., quotations from circuit opinions.

Speed
31. SHIPPED Dec 22 (alerts on still load the full list; case pages also load 1.2 MB less). Research assistant, projects and research alerts without the full article list.
32. DONE (Dec 22) for justice pages, the docket, the network, issue lists and the statutes list (scotus-lite.js). Guide topics, single statute pages and the games still need the full list, for its summaries.
33. **Done Dec 22:** a size budget test (`tests/page-size.cjs`), so a page that grows past its limit fails a check.

Look and ease
34. FIRST PASS SHIPPED Dec 22 (axe-core on 30 pages: about 290 findings to about 20; left: some heading levels). Accessibility and phone pass against public checklists (WCAG 2.2; Vercel's web interface guidelines, read for reference):
    focus order, labels, contrast, tap targets, motion.
35. SHIPPED Dec 22 (styles-print.css, all pages; 31 pages of Miranda became 21). Print and PDF styles for case, statute, doctrine and split pages.
36. LOOKED AT Dec 22: search, opinion search, code search, finder and citing lists already share one pattern (name, then a small line of facts, then
    a quotation); no rewrite needed.
37. **Done Dec 22:** Ctrl+K opens the header search from anywhere; it finds pages, cases and sections.
38. SHIPPED Dec 22 (not-found page). Better empty and "not found" pages that suggest the nearest record.

Bigger, after the above
39. SHIPPED Dec 23 (#/elements, 39 tests, 118 elements; scripts/build_elements.py). Elements and standards directory (section 1983, standing, qualified immunity, preliminary injunctions), each element
    tied to the passage that states it.
40. SHIPPED Dec 22 as a page-by-page citator for every decision (scripts/build_page_citator.py: 226,075 page cites of 17,519 decisions; where the
    citing sentence quotes the case, the quotation is on the cited page 92% of the time). Not shipped: labels such as "limited" or "overruled" per
    passage; a word search for them was right about one time in six on 45 read by hand.
41. SHIPPED Dec 22 (#/asof, "The law on a date"): a statute's text, the decisions citing it by then, a case's status and a regulation's
    official text on one day, with approval, edition, decision and revision dates named apart.

Added Dec 22: U.S. Reports cites for 437 recent decisions the site had only by S. Ct. cite or none (us_cites.py), so "597 U.S. 215" opens Dobbs in
search, Check a brief and the writer. 92 stay without one: later opinions give no page yet.
42. SHIPPED Dec 22: 152 misspelled or cut-off case names corrected (scripts/fix_case_names.py; found by comparing each name with how later
    opinions cite the case).

Added Dec 22, evening (left for Duet, do not start: local rules and jury instructions for more circuits, precedent survival for the courts of
appeals, hearings for the bills section)
43. SHIPPED Dec 23 (10,250 cases): "How later courts describe it" on case pages, from the parentheticals of later opinions ("holding that ..."). Kept only when
    its quotations, numbers and 7 in 10 of its words are in the decision itself (scripts/build_parentheticals.py).
44. SHIPPED Dec 23: Find authority for a point (#/authority): a legal point in, the cases courts cite for it out; the same in the article
    writer's Find support (scripts/build_points_index.py).
45. SHIPPED Dec 22: every opinion of a case with its author and first page (scripts/build_opinion_authors.py).
46. SHIPPED Dec 23: the same two for 36,341 appeals decisions, with a note when one was reversed or overruled (the "circuits" half of parentheticals.yml).
47. SHIPPED Dec 23 for Voting Rights Act section 2 (17 of 19 known cases under the expected issue), 5 U.S.C. section 706 (21 of 25) and Sherman Act section 1 (26 of 32): notes of decisions by issue. Then labor (29 U.S.C. section 158, 34 of 36), ERISA (29 U.S.C.
    section 1132, 40 of 44) and mail and wire fraud (18 U.S.C. section 1341, 16 of 19). Then arbitration (9 U.S.C.
    section 2, 40 of 43), securities fraud (15 U.S.C. section 78j, 27 of 30), 18 U.S.C. section 924 (36 of 38), tort claims (28 U.S.C. section 2680, 33 of 34),
    wages and hours (29 U.S.C. section 207, 32 of 37) and attorney's fees (42 U.S.C. section 1988, 28 of 31).
48. SHIPPED Dec 23: main search and the research assistant show the cases courts cite for a point, only when the match is strong (on the 60 test
    questions everyday wording and case names matched poorly, so those keep their present answers).
49. SHIPPED Dec 23 for 73 of 125 doctrines: how courts state each rule, from the same descriptions (scripts/build_doctrine_rules.py). The others have
    too few descriptions that three or more decisions share, or are too wide to have one rule.
50. DROPPED Dec 23: points on which later courts describe a case in opposite ways. Of 30 sampled pairs about one was a real contradiction; the
    rest said the same thing with and without a "not".
51. SHIPPED Dec 23: a case with no summary (or only a question) shows how later courts describe it on its link card and in the Companion, and links
    to appeals decisions get a card with that description and any reversal.
52. SHIPPED Dec 23: accessibility round two: headings in order on browse, flashcards, doctrines, Code sections and the Annotated Constitution;
    underlined links in statute source notes; names on the unlabelled table columns.
53. SHIPPED Dec 23: Guide topics, statute pages, book pages, course outline weeks, Advanced doctrine parts and clause pages load only the records
    they name (scripts/build_page_picks.py), not the 3 MB article list: a Guide topic went from 6.2 MB to 0.8 MB, a game from 2.6 to 1.3.
54. SHIPPED Dec 23: the 161 issues under fifteen statutes can be found by name. A search for "class arbitration" or "hostile work environment"
    opens with the statute, the issue and its cases; case pages list the statute issues a case is filed under (scripts/build_issue_index.py).
55. SHIPPED Dec 23: eight more by issue: federal question jurisdiction (28 U.S.C. section 1331, 21 of 25 known cases under the expected issue), diversity
    (1332, 24 of 27), review of state courts (1257, 20 of 28), appealable orders (1291, 29 of 36), FOIA (5 U.S.C. section 552, 25 of 26), the ADA
    (42 U.S.C. section 12112, 24 of 26), patents (35 U.S.C. section 101, 37 of 45) and class actions (Rule 23, 29 of 34). The misses are mostly not
    listed at all, because the opinion names the section too few times. Search finds these issues by name too.
56. SHIPPED Dec 23: text for 216 more opinions, among them Buckley v. Valeo, Herrera v. Collins, Vacco v. Quill, eBay and Ex parte Quirin. The build had picked
    a second CourtListener record without page numbers. Still without: Taylor v. Riojas, McKesson v. Doe and some other per curiams since 2020.
57. SHIPPED Dec 23: a question to the research assistant that names an issue in the lists shows the Court's sentences on it, with a link to all the decisions.
58. SHIPPED Dec 23: lighter pages again: Code sections with an overview 2.0 MB to 0.7 MB, regulation pages with guidance 0.4 MB less, case pages 0.2 MB less.
59. SHIPPED Dec 23: words the Court has defined (#/defined): 1,832 sentences that say what one of 1,373 words or phrases means, with the page and
    whether the Court or a separate opinion said it. In main search and the research assistant for questions about a word, and on case pages.
60. SHIPPED Dec 23: text for nine recent rulings read from the Court's own PDFs (Taylor v. Riojas, McKesson v. Doe, Texas v. New Mexico, Goldey v. Fields,
    Hamm v. Smith, Pitts v. Mississippi, Clark v. Sweeney, District of Columbia v. R.W., Zorn v. Linton). A new file in data/opinions_from_print goes to R2
    with the "Opinion text repair" workflow (split=true, upload=true). The rest without text are dismissals and one-line orders.
61. SHIPPED Dec 23: fourteen more by issue (117 issues): habeas corpus (28 U.S.C. sections 2241 and 2255), Rules 12 and 56, trademarks, copyright, deportation, RICO, railroad
    and seaman injuries, age discrimination, removal, sections 1981 and 1982, bankruptcy and NEPA. 327 of 362 known cases under the expected issue; "dense" in
    data/notes_topics.json keeps out opinions that only mention the statute.
62. SHIPPED Dec 23: course outlines 1.9 MB to 0.5-1.0 MB, the Annotated Constitution 1.9 to 0.5 MB, clause pages 2.1 to 0.7 MB, book pages and the Originalist's Corner
    1.2 to 0.5 MB, the Advanced doctrine parts 1.3 to 0.6 MB, the Books list 1.2 to 0.7 MB. Text compared with the live pages.
63. SHIPPED Dec 23: every page names itself in the browser tab, and article and case pages give Zotero and other reference managers their citation again.
64. SHIPPED Dec 23: definitions from the courts of appeals: 10,777 sentences defining 5,149 words, on the Words defined page, in main search and the research
    assistant when no Supreme Court opinion defines the word, and as "How courts define its terms" on 370 U.S. Code sections.
65. SHIPPED Dec 23: a quoted phrase or NEAR/n search of opinion text works from every opinion that can hold it, not only the top-ranked ones. Checked against
    6,357 opinions read in full: no match missed.
66. SHIPPED Dec 23: appeals decision pages 1.9 MB to 0.8 MB, state decision pages 1.3 to 0.7 MB, Overruled precedents 1.1 to 0.5 MB: they load the few
    case names they show (LexCore.casesOf), not the 600 KB list. The Opinion tab still loads it, because the text can name any case.
67. SHIPPED Dec 23: justice pages 2.0 MB to 0.75 MB (docs/data/justice-cases/) and split pages 1.4 to 0.85 MB.
68. SHIPPED Dec 23: the article writer's search shows how courts define the word searched for, and inserts a definition as a quotation with its footnote.
70. SHIPPED Dec 23: 1,458 decisions that are not appeals decisions (almost all from the federal district court in Washington, 2012 to 2019) left the courts of appeals lists, counts, citing lists and search, and 84 filed under the wrong circuit or twice were put right (scripts/fix_circuit_courts.py, data/circuit_fixes.json; the same rules now run in build_circuits.py --index). Left over: the Code's citing lists on R2 (build_usc_cites.py, PC only) still hold them; the page labels them D.D.C.
69. SHIPPED Dec 23: an appeals decision's page lists the words it defines, with the sentence and page (site-data/defined-by).
71. SHIPPED Dec 23: 4,772 appeals decisions were listed twice (the court's slip copy and the reporter's); they are joined, after comparing the full texts (scripts/find_circuit_doubles.py). 100,205 separate decisions remain. An opinion and its amended version, each with its own cite, both stay. Next: rebuild the citing lists and good-law records from the opinions on GitHub, so counts past the end of a list are exact too.
72. SHIPPED Dec 23: all 98 state courts rebuilt: about 12,000 second copies joined, missing names read from the opinion, old addresses redirected. 468,620 decisions.
73. SHIPPED Dec 23: good-law marks on 13,789 state decisions, each with the later court's sentence (scripts/build_state_citator.py), and the state
    decision under review on 498 Supreme Court case pages, from the last line of the U.S. Reports syllabus.
74. SHIPPED Dec 23: hover cards on links to state decisions.
75. SHIPPED Dec 23: excerpts under text search results show the passage where the searched words come together, not the first place one of them stands.
76. SHIPPED Dec 23: full-text search of 468,620 state court decisions (#/search?type=stateop, scripts/optext_job.py --state, workflow state-index.yml), by state, court level and date.
77. SHIPPED Dec 23: state citations. 656,000 reporter citations lead to their state decision from opinions, the search box and Check a brief, which also compares name and year and shows the good-law mark (scripts/build_state_cite_index.py).
78. SHIPPED Dec 23: tables of authorities link state decisions on the site with their good-law marks, and state decisions have one too.
79. SHIPPED Dec 23: "Cited by" on state decisions from every other court (scripts/build_state_cited_by.py, workflow state-cited.yml, lists on R2 under state/cited/).
80. SHIPPED Dec 23: Supreme Court case pages list the state decisions citing them (1.16 million citations of 18,231 cases), by state and decade (scripts/build_state_sc_cites.py).
81. SHIPPED Dec 23: clause pages of the Annotated Constitution list the state decisions filed under the clause, leading ones first, by state and decade.
82. SHIPPED Dec 23: 11,870 state case names out of capitals (scripts/case_names.py); clause pages keep one section order (LexCore.clauseSection); Words defined
   groups decisions that repeat a definition; nothing on the site is printed smaller than 11px.
83. SHIPPED Dec 23: a question that names a state also gets that state's decisions in the research assistant, its highest court first (statesFor in docs/app-assistant.js).
84. SHIPPED Dec 23: lighter pages. Rare search words load only when needed (sx/vocab-rare.js); case pages no longer fetch every decision's list of regulations,
   the state code list or, for cases outside the citation graph, the full case list (data/cfr/bycase/). NEXT: scotus-lite.js (600 KB) on case pages, #/compare.
85. SHIPPED Dec 23: state by state. One question, the leading decision of every state with its passage and a spreadsheet download (docs/app-state-survey.js), from 50-state surveys, State courts and the assistant.
86. SHIPPED Dec 23: circuit by circuit, the same view for the Supreme Court and the 13 circuits, and opinion search limited to one circuit; linked from splits, Compare circuits and the assistant.
87. SHIPPED Dec 23: the article writer searches inside appeals and state court opinions (LexSurvey.leaders), takes a state reporter cite, quotes with the page or paragraph, cites state decisions (court in the parenthetical, public domain cites), and the draft check reads them and names later reversals.
88. SHIPPED Dec 23: names in copied citations: people by surname (42,600 names changed of 404,000), a state's own party as State/People/Commonwealth, Copy citation on decisions of every state (only a few reporters were recognised). tests/case-citations.cjs.
89. SHIPPED Dec 23: follow a search of the opinions (docs/app-follow-search.js). New appeals, Supreme Court and state decisions that match are listed with their passages under Following; searches limited to recent months are complete and quick (data/optext-recent.js, statetext-recent.js: 124 requests down to 13 on "legislative /p prayer" since August).
90. SHIPPED Dec 23: "Newest first" on opinion searches (by=new; every match, newest at the top, plain words together in one paragraph), and searches limited by year answered from a list of each opinion's year (y in optext-recent.js), so none is missed.
91. SHIPPED Dec 23: #/circuits/compare loads 0.8 MB instead of 2.5, and the Citations tab of a case 1.1 MB less (docs/data/circuit-sc/, scripts/build_circuit_sc.py).
92. SHIPPED Dec 23: "Search inside the decisions citing this case" on Supreme Court, appeals and state case pages (docs/app-citing-search.js): writes a connector query from the citation, the short name and the reader's words. tests/citing-search.cjs.
93. SHIPPED Dec 23: everyday questions. The "Start here" table grew from 98 to 296 topics (narrow ones after #narrow, distinctive words with ~!), and a question no topic fits gets the cases later courts cite on it, ranked by fit and by how often they are cited (LexAuthority.box loose). On 40 questions kept apart, a leading case is in the top three for 31 in the assistant and 28 in the search.
94. SHIPPED Dec 23: doctrine timelines read their own cases (about 0.2 MB) instead of the full case list (1.4 MB), and My casebooks reads the short list; "Show holdings" adds Oyez's summary where the Court's site has no holding (36 of 53 cases in the first course outline, before 1). LexCore.casesOf(ids, true).
95. SHIPPED Dec 23: search the state constitutions (#/code/constitutions; scripts/build_const_search.py): 11,700 sections of all 50, the closest section of every state side by side with a spreadsheet download, or one state's sections; plain words are also read as the constitutions put them (guns: bear arms). A question to the assistant that names a state now opens the state's own provision.
96. SHIPPED Dec 23: a "Federal law" card in search and the research assistant for everyday questions a statute answers: 101 laws (data/plain_laws.txt, scripts/build_plain_laws.py), each quoted word for word from the Code with a link to the subsection. First when the question asks for a law or no topic fits, otherwise after the topic. On 20 fresh questions it named the right law for 13 and a wrong one for none, before the gaps were filled. tests/plain-laws.cjs.
97. SHIPPED Dec 23: 21 more everyday topics (317 in all) found by asking 115 new questions: spousal testimony, passports, mail, business inspections, grand juries, courtroom cameras, mental hospitals, tribal courts and others. Known gaps, no Supreme Court case to lead with: filming police, drag shows, the number of justices, Senate votes on nominees.
98. SHIPPED Dec 23: the editors' footnotes of the U.S. Code ("So in original ...", "See References in Text note below.") are lifted out of the law's words into numbered notes under the text (docs/app-code-notes.js, tests/code-notes.cjs), also in search excerpts. In a sample of 4,497 sections, 547 carried 788 of them in line. The search index itself still holds their words.
99. SHIPPED Dec 23: 29 clause pages and 7 of the 50-state surveys link to the state constitution search with words that find the clause's counterparts.
100. SHIPPED Dec 23: "What the sources say" in the research assistant. On a known topic it quotes the leading case and up to two others by their holdings; sentences on who wrote the opinion, what became of the judgment, the facts or the question put are left out or ranked down; other sources are quoted only when they use most of the question's words; the names of a case's parties count only when the question names the case. Read by eye on 115 everyday questions (58 for tuning, 57 kept apart). tests/assistant-quotes.cjs. Weak spot left: questions no topic fits (filming police).
101. SHIPPED Dec 23: state constitutions as sources. The constitution search copies every section it lists as one Bluebook string citation for a footnote (untick a state to leave it out), and the article writer finds, cites and quotes state constitution sections ("Tex. Const. art. I, § 23", "Texas constitution bear arms", "state constitutions privacy"); its quote check compares them with the section's text.
102. SHIPPED Dec 23: statutes and federal rules as quotable sources in the article writer. A typed citation to any state code, the U.S. Code or the federal rules ("Cal. Penal Code § 187(b)", "CPLR 3211(a)(7)", "Fed. R. Civ. P. 12(b)(6)") shows the section's text, searchable part by part; a quotation fills in its own subsection when the code's numbering is certain and says so when it isn't; the quote check covers them. Old editions (Tennessee, Mississippi, Arkansas) carry a warning. Maryland's code pages now cite each article by its own name.
103. SHIPPED Dec 23: regulations as quotable sources in the article writer: the section's text with the subsection of each paragraph worked out from its labels (regPins in app-writer-sources.js; no pin where a label could stand at two levels), and the quote check covers them.
104. SHIPPED Dec 23: when the federal law card answers a question, the assistant no longer quotes other Code clauses beside it, quotes a case only when it speaks to the question's own words, and drops the "None of the site's sources answers this" box.
105. SHIPPED Dec 23: Check a brief compares quotations from statutes, federal rules and regulations with their text, says when the words stand in another subsection than the one cited, reads "§ 922(g)" and "Id. § 187(b)", and lists the state statutes and federal rules cited, with a warning when a number isn't in the code or the site's copy is old.
106. SHIPPED Dec 23: Federal Rules of Civil Procedure 1 to 8 showed the Social Security supplemental rules that carry the same identifiers in the official files. Those now have their own pages (Civil-SS1 to SS8), the five other U.S. Code numbers used twice show both sections, editors' footnotes are out of the headings, and the Code can be rebuilt on GitHub (workflow "U.S. Code rebuild").
107. SHIPPED Dec 23: "Cases courts cite for this point" reads files of 32 descriptions instead of 256 (r-<n>.js), so a search, an assistant question and Find authority download about a fifth of what they did (3.8 MB to 0.9 MB on one search) with the same results.
108. SHIPPED Dec 23: citations to provisions in the site search. The Constitution, state constitutions, U.S. Code, state codes, federal rules (a bare "rule 12" lists each set that has one), regulations and the Federalist open with the words cited; a public law shows its name. Of 45 typed citations 28 used to lead with stray cases.
109. SHIPPED Dec 23: seven more "Start here" topics for doctrinal searches that led nowhere (substantial effects, exactions, foreign affairs preemption, ERISA preemption, expressive association, what counts as a search, questioning children). 140 new doctrinal searches read.
110. SHIPPED Dec 23: a typed citation ("rule 403", "art. I, § 8, cl. 3", "what does the 14th amendment, section 3 mean") opens the research assistant's answer with the words cited and comes first in the search box's drop-down.
111. SHIPPED Dec 23: a clause page reads one small file for its clause (scripts/split_clause_data.py) instead of every clause's drafting history and state provisions.
112. SHIPPED Dec 23: eight more "Start here" topics (limits on court jurisdiction, interstate compacts, grand jury selection, rational basis, jail for unpaid fines, suing cities, jurors' deliberations, union organizers on private land) and new wording for nine others. Of 59 fresh questions, 19 led nowhere or next door; now 3.
113. SHIPPED Dec 23: 35 "Start here" cards quote the clause of the Constitution they are about and open its page (4th field in data/plain_topics.txt); a topic comes before a record that only shares the search's words; the assistant skips syllabus sentences that don't touch the question.
114. SHIPPED Dec 23: U.S. Code search puts the section a search names first, by its heading, how often courts cite it, and everyday names ("mail fraud", "automatic stay"; data/usc_names.txt), and finds other endings of a word. On 40 fresh searches written afterwards the right section comes first for 23 (15 before) and in the top five for 31 (25 before). Test: tests/usc-heads.cjs.
115. SHIPPED Dec 23: 100,002 published appeals decisions the site has no opinion for (United States v. Emerson, Collin v. Smith) can be found by name or cite in search; each has a page (#/appeals/<cite>) with how later courts describe it (42,945 have descriptions), a link to the opinion on CourtListener and a search inside the decisions citing it. Check a brief verifies their names, courts and years too. Data: scripts/build_older_appeals.py; test: tests/older-appeals.cjs.
116. SHIPPED Dec 23: a court of appeals citation in an opinion that the site has no opinion for shows a card with its name, year and how a later court describes it.
117. SHIPPED Dec 23: Find authority covers 79,274 appeals decisions (36,341 before): the older ones the site only describes are in (scripts/build_points_index.py --older).
