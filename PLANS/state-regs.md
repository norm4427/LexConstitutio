# State regulations (state administrative codes)

Reader: `#/code/regs` (states), `#/code/regs/<st>` (chapters, heading search, go to a citation), `#/code/regs/<st>/<chapter>?s=<section>`. State statute pages get a Regulations tab listing the rules issued under the section. Code: `docs/app-state-regs.js`, wired in `docs/app-code.js`.

- `scripts/fetch_state_regs.py` downloads chapter pages from the official site (one request a second; stops on 401, 403 or 429).
- `scripts/build_state_regs.py` parses them (one small parser per state) and writes `data/raw/regs/out/<st>/` and the state's entry in `docs/data/state-regs.json`. Links go only to sections that exist on the site. It refuses to publish when a state has fewer chapters or sections than its `min`.
- `scripts/r2_state_regs.py` uploads to R2 `opinions/regs/<st>/`. No text goes in `docs/`.
- `.github/workflows/state-regs.yml` does all of this on GitHub, by hand for a new state (Actions > State regulations > Run workflow, e.g. `nv`) and on the first of each month for every state already published.

Reuse basis: regulations have the force of law, and the sources are the states' own publishers, the same ones the state statutes here come from. Nevada's site carries a State of Nevada copyright line, as the NRS site does. Each page names the source and says it is not the official edition.

To add a state: check robots.txt and terms, record both in `ops/state-admin-codes.csv`, add a fetch function, an INFO entry and a parser, a CHAPTER rule and citation shape in the app, then run `--check` and compare the parsed sections with the source's own contents list before publishing.

Checks for Nevada (Dec 22, 2026): every section in each chapter's own contents list was parsed (all 412 chapters compared); 412 chapters, 30,786 sections; chapters 377 and 437 have no sections.

South Carolina (Dec 22, 2026): one Word file per chapter; chapter 61 is 18 files. The site says the unannotated regulations "may be copied from this website ... without need for permission". Chapter 111 is listed but its file is missing on the state's site.

Iowa (Dec 22): one Word file a chapter, named .rtf. A rule starts "11—1.4(8A) Title."; the code writes it 11-1.4. The closing line "These rules are intended to implement Iowa Code ..." becomes the authority of the rules above it; without one, the statute in the rule's parentheses does. The filing history at the end of each chapter is left out.

Kentucky (Dec 22): one page a regulation, so a chapter ("16 KAR 1") is assembled from its regulations. Only those marked current or emergency are read; repealed, expired and recodified ones are listed without text; proposed and withdrawn ones are left out.

North Carolina (Dec 22): one page a chapter with Word's paragraph styles as class names. The reader's chapter is the subchapter where there are any (15A NCAC 02B). Rules printed one under another share the history note that follows. A rule with no text of its own (repealed, expired, moved) is listed as not in force.

Louisiana (Dec 22): 153 Word files, one for each title or range of parts, with a named style for every kind of paragraph. The reader's chapter is title, part and chapter (33:III.5). Where a file repeats its title page without naming the part, the table of contents does. Checked: every part in the tables of contents was found.

These two read files that hold several chapters (WHOLE in build_state_regs.py), and their links carry the chapter, since it can't be told from the number.

North Dakota (Dec 22): one PDF a chapter, read with PyMuPDF: bold lines that start with the chapter's number are the sections, ruled tables become rows. Checked against each chapter's own contents list. A chapter repealed as a whole keeps only its note.

Missouri (Dec 22): one PDF a chapter, typeset in two columns (three in older chapters). Words broken at a line's end are joined unless the code writes them with a hyphen elsewhere. Forms set in other type show as a picture note. The site answered 429 after 116 files at one a second, and again after about 285 at one in eight seconds, so its pace is one in twenty. Live since Dec 22. The PDF library crashes on some ten files when it looks for tables; those are read without tables. Some titles' list pages leave out chapter names, which are then taken from each PDF's title page. If the site refuses again, stop refreshing Missouri.

Indiana (Dec 22): the JSON the state's own page loads, one article at a time, with a class for each depth. The reader's chapter is the article (410 IAC 1), and the rule is the subheading. Articles repealed as a whole are left out.

Michigan (Dec 22): one PDF for each rule set, listed by department. The statutes in the opening "By authority" note stand as the authority of every rule in the set, leaving out those after an executive reorganization order. R 285.641.1 to 285.641.18 is listed but its file is missing on the state's site.

West Virginia (Dec 22): one search lists the active rules; each rule's page lists its filings, newest first. The reader takes the Word file of the latest final filing or technical amendment. LibreOffice converts the older Word and WordPerfect files. Section signs and quotation marks set in WordPerfect's symbol fonts are put back, and Word's automatic numbers are worked out. Rules that exist only as scans are listed with a link to the official copy. The statutes in the "Authority" paragraph stand for every section of the rule. Pace: one request in two seconds.

Connecticut (Dec 22): not used. Its site runs a bot-protection script on every page.

Montana (Dec 24): lists of titles, chapters and subchapters, then a record and an HTML text for each rule; the text's address is its checksum, so a refresh downloads only changed ones. Citations are marked by the site itself and become links. The reader's chapter is the state's (20.13), with subchapters as headings. Repealed and transferred rules are listed without text. Its Disclaimer PDF answers 403; Jack cleared publishing on Dec 24, the state's own rule text only. The site then refused: after about 380 chapters it answered HTTP 405 to three sections in a row (Dec 24), so Montana is left out. Try again only if the state agrees.

Kansas (Dec 24): not used. Same system as Montana, but the site shows a captcha to GitHub's machines.

Wisconsin (Dec 24): not used. The Legislature says it restricts automated traffic for now and will post guidance (docs.legis.wisconsin.gov/document/help/machine-readable-data).

Delaware (Dec 24): the JSON the site's own page loads. The reader's chapter is the regulation (5 DE Admin. Code 101) and its sections are the "1.0" headings; one printed without numbered sections stands as a single section. Older pages have lost their section signs in the state's own copy, which are put back only where a number follows. Statute links use the title named in the citation, since Delaware's section numbers start again in every title.

New Hampshire (Dec 24): Word pages saved as HTML, one or more chapters in each, 11 seconds between requests as robots.txt asks. The state's chapter (Env-Wq 1000) is the reader's. Statutes come from the table in each chapter's appendix. Revision notes list rules by number too: a number without a "Source." note is put back among the notes. The site's policy page answers 403; Jack cleared publishing on Dec 24, the state's own rule text only: `borrowed()` takes out a private group's text that a rule reprints by permission.

Rhode Island (Dec 24): a subchapter's page lists its parts, and a part's page holds the whole regulation with its Word styles as classes, which give the sections and depths. The reader's chapter is the part (100-RICR-40-00-1). Every section carries the authority named on the page's Overview tab. Parts marked inactive are left out.

To look at a new state before it goes live, run the workflow with `hold` ticked: it builds, keeps the files with the run and publishes nothing.

Arkansas (Dec 24): the tree the site's menu loads gives titles, chapters, subchapters, parts and subparts; each section is a page of its own, about one a second, so the first download takes several runs. The reader's chapter is the part (3 CAR pt. 1). Depth comes from runs of seven hard spaces. The Notes tab gives the authority and the codification notes. Some appendixes are PDFs only and say so. Published Dec 28: 123 parts have no text on the site yet (only a file marked temporary, e.g. 8 CAR pt. 81, hazardous waste), so they are missing here too.

Utah (Dec 24): the site's JSON lists 2,387 rules in force and gives each one's Word file. The reader's chapter is the rule (R51-3). Its last lines name the law behind it, which every section carries. Depth follows the order in which kinds of numbering appear, because older rules use A., 1., a. where newer ones use (1), (a), (i); the coal rules count in three digits (131.200).
