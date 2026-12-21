# Duet stream: article writer, step 1 (branch duet/article-writer)

Jack asked on 2026-12-21 for an article writer: "a screen like microsoft word, but with a research pane on the side to allow
you to look for articles that fit the topic. you could then easily include citations or quotes from those articles that you
find. a research project would automatically be created that included all the citations from articles or cases. then, once
you were finished, there would be the option to export to PDF in the format that law schools use." He approved the mockup
(full editor, click anywhere to insert a footnote, Tab indents, insertions land exactly at the cursor: "Works now") and asked
to "go through all three steps of the build". This branch is step 1: the editor, the research pane and the research project
made from each draft. Step 2 (duet/article-writer-cites) and step 3 (duet/article-writer-export) stack on it.

## What changed
- docs/app-writer.js (new, `#/write`): the drafts list (`#/write`) and the editor (`#/write/<id>`).
  - Editor: the browser's own editing with the mockup's rules: Tab inserts a tab and nests lists, Shift+Tab takes it out or
    outdents, Ctrl+[ and Ctrl+] indent, Ctrl+Alt+0/1/2 set Normal / Part heading / Subheading, Ctrl+Shift+7/8 lists,
    Ctrl+Shift+L/E/J alignment, a style menu with Block quote, Insert footnote (Ctrl+Alt+F) at the cursor, Ctrl+Z right after
    an insertion takes it out, pasted text comes in as text.
  - Footnotes: a marker in the text and a rich-text note below the page; markers renumber as they move; deleting a marker
    takes its note out of the list; the number on a note takes you back to its marker and Esc does too.
  - Citations are atoms inside a note (`span.wc`); their text is drawn by app-writer-cite.js from source records kept in the
    draft, so Id., supra and short case forms follow the order of the notes. Click one to set the signal, pin page,
    parenthetical, a case's short name, or an article's first page; or remove it.
  - Research pane: one search box for topics, case names and U.S. Reports cites. Topics are ranked by the research
    assistant's index (LexAsk._search; app-assistant.js now also exports `_texts`), names and cites are matched in
    data/caseindex.js, article records come from data/art/<xx>.js (no 11 MB article list). Opening a case lists the
    sentences of its opinion that match, each with its U.S. Reports page (data/op or the opinions host via data/op-index.js),
    and "Search this opinion". Insert quote puts the quotation in the text at the cursor with a footnote citing the page
    (and a parenthetical for a dissent or concurrence); selecting part of a passage first quotes only that part, with the
    pin computed from where the page turns. Insert citation adds a footnote at the cursor; with the cursor in a footnote it
    goes into that footnote. Articles link to the PDF reader, whose Copy quote keeps the page.
  - Storage: `cl-drafts` (the list) and `cl-draft:<id>` (one per draft). Stored HTML is cleaned when a draft opens: only
    paragraphs, two heading levels, block quotes, lists, bold/italic/underline, footnote markers and citation atoms, with an
    indent and an alignment, survive.
- docs/app-writer-cite.js (new): Bluebook forms, as runs (text, italic, small caps) shared by the editor and, in step 3, the
  exports. Full case cites (and the slip-opinion form when there is no U.S. Reports cite), Id. (rule 4.1, same footnote or a
  previous footnote with only that authority), short case form within five footnotes (rule 10.9), supra for articles
  (rule 16.9, with a short title when one author has two cited works), signals in italics and capitalised only when they open
  a sentence, opinion parentheticals ("(Roberts, C.J., dissenting)").
- docs/styles-writer.css (new; loaded by the module).
- docs/app.js: route `#/write`, the My list tab is highlighted there, `LexCore.journalAbbr(id)` (the ABBR table).
- docs/index.html: "Article writer" in the My list menu, the phone menu and the site map.
- docs/app-projects.js: `LexProjects.syncDraft()`: a project per draft, made on its first citation and named after the draft
  until renamed; it lists "Cited in the draft" (each source, with its footnote numbers), the draft's quotations (marked
  `d: <draft id>`, replaced on each sync; quotations added by hand stay) and "Open the draft in the article writer". The
  Markdown and HTML exports include the cited sources. Drafts are in the research backup; restore adds only drafts missing
  here; the backup check refuses malformed drafts and project citation links outside the site.
- tests/article-writer.cjs (node): citation forms, parentheticals, passages and pin pages, the draft store. README lists it.

## Checked
- `node --check` on the changed scripts; all tests/*.cjs pass except tests/argument.cjs, which fails on main too.
- A jsdom run against the site served locally (not committed; jsdom isn't a repo dependency): new draft from the list page;
  "Massachusetts EPA" finds Massachusetts v. EPA (549 U.S. 497); its card lists six opinion sentences with pages; Insert
  quote put the quotation at the cursor mid-sentence with footnote 1 citing 549 U.S. 497, 515; Insert citation with the
  cursor in footnote 1 added the article there after a space; the citation settings changed the pin to 519; the project
  appeared in cl-folders with both sources, the quotation and the draft link; the draft reloaded with its notes; Insert
  footnote, Ctrl+Z after an insertion, Tab, "See id. at 520" in the next note, cleaning of script, link and handler markup,
  and the backup check (drafts accepted, a bad draft id refused).

## Not checked / left for the integrator
- No real browser here. Please try in Chrome (desktop at 1280px, phone at 390px, light and dark): typing, Enter, lists,
  Tab, Undo/Redo, the toolbar state, the citation popover position, the pane scrolling beside the page, and the toast.
- The research assistant's ranking favours summaries, so a topic search may list cases whose summaries match better than
  the leading case (for "special solicitude" the opinion text has the words but the summaries don't). Case names and cites
  always work. A later pass could add the opinion text index to the pane.
- Two tabs editing the same draft: the last save wins.
- If a draft's project is deleted on the projects page, the next citation in the draft makes a new one.
- Journal abbreviations come from the site's ABBR table for the main journals; others show the journal's name until step 2.
