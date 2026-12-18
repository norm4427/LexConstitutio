# Lex Constitutio: Research Features Roadmap (what is still to build)

Rewritten Dec 18, 2026 from an outside review of the repo (ChatGPT's "Development Priorities"), merged with what was left of
the Dec 10 version of this file. Everything the site already does, and everything the owner dropped, was taken out (listed at
the end so nobody rebuilds it). Each item says only what is left. Work through it over several weeks, top to bottom within each
group; S = a day or two, M = about a week, L = several weeks.

Rules that apply to every item: only sourced, free-to-reuse material; AI output labelled and quotes checked; no accounts, no
server (the site is static), so nothing needs sign-in, sync or email.

## A. Small wins (S each)

1. **Find in this document.** A find bar with match count and next/previous in the opinion reader, statute reader and book
   reader (only the PDF viewer has one today).
2. **Case previews on every case link.** The opinion reader already shows a hover/tap card for cited cases; reuse it for case
   links everywhere else (search results, citing lists, doctrine pages): name, court, year, short holding with its source, and
   the citator flag.
3. **Recently viewed.** A local list of the last cases, articles, statutes and books opened, in My list, with clear/delete.
   (Today only articles marked read are kept.)
4. **Coverage and source notes.** On citator flags and citing lists say what was checked and when, and that no flag does not
   mean good law; on readers, name the text source and whether it is OCR.
5. **Keyboard shortcuts.** "/" to focus search, keys to move between tabs and search hits; a "?" panel listing them.
6. **More export formats.** CSL-JSON next to the existing CSV, RIS and BibTeX, and export of a whole folder or casebook at once.
7. **Phone pass.** Touch targets, fewer taps to the main research actions, checked at phone width in light and dark.

## B. Bigger projects (in priority order)

1. **Findable by search engines (M to L).** Every page is a `#/` hash route, so Google sees one page. Give cases, articles,
   doctrines and statutes real URLs (pre-built static stubs with title, description and canonical link that load the app), a
   sitemap and robots.txt, and keep old `#/` links working. Then measure load time on phones and lazy-load the heavy parts.
   Probably the largest gain in readers for the effort.
2. **Finish full-text search (M).** The opinion-text index with terms and connectors is built; still to do: upload the full
   index to R2 when the PC build finishes, text snippets in results, case filters (court, judge, date, opinion type), and the
   same search over statutes and article texts we may show. Keep a fixed set of test queries to check relevance and speed.
3. **Citator gaps (M).** Circuit "questioned / limited" flags (waiting on the local-model checks, launcher items 29 and 31); a hand-checked sample
   aimed at missed negative treatment; label binding vs persuasive vs unpublished authority on circuit pages.
4. **Opinion reader coverage and passage links (M).** Put the remaining Supreme Court opinions into the reader from R2,
   stable paragraph links that can be shared, and "cited at this passage" counts where the citing data has a pin cite.
5. **Research projects (M).** Build out the existing Projects tab: add quotations and an outline to a project, export a
   project as Markdown or HTML, and a backup file to download and re-import (no cross-device sync: no accounts).
   Tags/labels across saved items and shareable folders belong here too.
6. **Circuit courts phase 4 and older years (L).** Already on the Storyboard as a Major Project: the "likely to go to the
   Supreme Court" score, the watchlist, older years; add en banc and unpublished labels, and on split pages each side's test
   with a quote.
7. **Follow and alerts (M).** Follow a case, doctrine, statute or split; a notice when a saved case is cited by a new
   decision; a feed per saved search (saved searches already count new matches; author and topic feeds exist).
8. **Scholarship maps (L).** Article-to-article citation links and a graph mixing cases, articles, scholars and clauses (the
   network shows cases only); "articles your neighbours cite that you don't"; cases that discuss an article, with the passage.
   Mark matches from full text apart from title/abstract matches.
9. **Doctrine evolution and argument maps (L).** Doctrine timelines exist; add which test replaced which, current vs
   historical standard, open questions, and competing positions side by side with quotes. Start with 2-3 doctrines.
10. **Structured article summaries (M, local model).** Thesis, arguments, method, key authorities, criticisms, each line
    linked to its source passage. Comes after the current abstracts and tags jobs.
11. **Interpretive-method tags (L, local model).** Mark opinion passages as text, history, structure, precedent,
    consequences; then method over time and by justice. Feeds item 12.
12. **Justice profiles (M).** Extend justice pages with positions by doctrine, key opinions and method over time, each with
    its source. Depends on item 11.
13. **Statute history (L, PC only).** Older versions of U.S. Code sections with dates and a compare view, and the version in
    force when a case was decided. The release points are public domain but sit on sites the cloud can't reach.
14. **Oral argument analysis (M).** Searchable speaker turns and question counts from the Court's own transcripts (public
    domain). Oyez transcripts can't be mirrored (CC BY-NC), only linked.
15. **Legal analytics (M).** Opinion length and citation patterns over time.
16. **Research assistant phase 3 (L).** Approved Dec 11-14 (incl. the in-browser model test); check its status in
    PLANS/research-assistant.md before starting. Synthesis across sources, searching only a chosen project or casebook.

## C. Parked (keep the idea, don't start)

- **Quotation and brief-to-opinion tracing**: tracing quotes between opinions is doable; comparing briefs needs brief texts
  whose reuse terms are unclear.
- **Constitutional hypotheticals**: AI-written scenarios carry accuracy risk; the Socratic quizzes cover some of it.
- **Reader prediction game**: the Forecast record already scores the model; a reader game adds little.
- **Usage measurement**: needs a third-party analytics script; owner to decide whether to add a privacy-friendly one.

## Already on the site or dropped (do not rebuild)

- Pin cites and Bluebook copy (Dec 18); copy quote with citation; RIS, BibTeX, CSV export and Zotero tags.
- Opinion reader with opinion parts and authors, star pages, footnotes, linked citations, table of authorities.
- Citator treatment flags with the citing sentence; circuit good-law status; citing lists with sentences (Dec 18); courts of appeals citing each Supreme Court case, with depth and treatment (Dec 18).
- Opinion-text search with terms and connectors (/s, /p, /n, !, *), exact phrases, highlighted matches.
- Saved searches, folders, read history, research trail, custom casebooks, side-by-side reading, circuit compare.
- RSS feeds (authors, topics, new, decided, overruled); data downloads with CITATION.cff.
- Founding-era word search and the Companion dictionary; course outlines, class syllabi, flashcards, quizzes.
- Doctrine pages with camps and timelines; related articles; citation trends; forecasts and the Forecast record.
- Dropped: a reader error-report form (owner, Dec 11); cross-device sync and email digests (the site has no server or accounts).
