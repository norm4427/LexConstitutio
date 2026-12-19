# Lex Constitutio: Research Features Roadmap (what is still to build)

Rewritten Dec 18, 2026 from an outside review of the repo (ChatGPT's "Development Priorities"), merged with what was left of
the Dec 10 version of this file. Everything the site already does, and everything the owner dropped, was taken out (listed at
the end so nobody rebuilds it). Each item says only what is left. Work through it over several weeks, top to bottom within each
group; S = a day or two, M = about a week, L = several weeks.

Rules that apply to every item: only sourced, free-to-reuse material; AI output labelled and quotes checked; no accounts, no
server (the site is static), so nothing needs sign-in, sync or email.

Items marked **[Codex]** are built by the owner in Codex. Claude sessions must not start or edit them; the owner says when
one is done, then Claude reviews it. The same list is at the top of `Storyboard.txt`.

## A. Small wins (S each)

All done (Dec 18).

## B. Bigger projects (in priority order)

1. **Findable by search engines (M).** Live Dec 18 for Supreme Court cases, doctrines, statute pages and articles
   (scripts/build_seo.py: static pages, sitemap, robots.txt; old #/ links unchanged). Narration audio moved to R2 to stay
   under GitHub Pages' 1 GB limit. Phone load time measured Dec 18 on a slow 4G profile (1.6 Mbps): home 4.5 s, a case page
   or the case list about 14 s, almost all spent downloading data/scotus.js (1.4 MB gzipped), which every Supreme Court page
   waits for; a preload hint now starts it at once (small gain). Still to do: let a case page render from a small per-case
   file before the full list arrives (needs care: the Precedents panel and lists read the whole list). Owner: submit the
   sitemap in Google Search Console.
1b. **Move bulk files to R2 behind Cloudflare (M).** Since Dec 19 lexconstitutio.com runs through Cloudflare (GitHub Pages
   stays the host; Cloudflare caches .js/.css near each reader, Always Use HTTPS on, browser cache follows GitHub's headers).
   The tracked docs/ folder is about 1.1 GB, over GitHub Pages' 1 GB limit. Give an R2 bucket a custom domain on the zone
   (e.g. data.lexconstitutio.com, edge-cached, CORS for lexconstitutio.com), move the biggest data files and folders there
   (gitignored, synced by script like the statute and opinion buckets), and point the site at them. Public-domain or
   site-built data only; never re-host in-copyright articles. Do it after the per-case files above. Workers (server code)
   are not needed for this; keep them for later server features.
2. **Finish full-text search (M).** Done (checked Dec 18): the full index is on R2 (120,292 opinions), results show checked
   passages, filters cover court, author, opinion type and dates, and scripts/search_eval.js keeps fixed test queries.
   Still to do: the same search over U.S. Code text (PC build), and over article texts only where reuse is licensed.
3. **Citator gaps (M).** Circuit "questioned / limited" flags (waiting on the local-model checks, launcher items 29 and 31); a hand-checked sample
   aimed at missed negative treatment. (Binding vs persuasive labels on circuit pages: done Dec 18; unpublished
   dispositions are left out of the circuit data altogether.)
4. **Opinion reader coverage (M).** Put the remaining Supreme Court opinions into the reader from R2. (Shareable passage
   and paragraph links were already there; "cited N×" marks on the most pin-cited pages added Dec 18.)
5. **Research projects (M).** Outline and Markdown/HTML export added Dec 18; backup and re-import were already there.
   "+ Project" in the opinion reader's selection bar keeps a quotation with its pin cite and passage link (Dec 18).
   Still to do: the same button in the library and article readers, and tags/labels across saved items.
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
14. **Oral argument analysis (M).** Speaker turns and question counts from the Court's own transcripts, the transcript
    text turn by turn with search, cases named at argument and each justice's distinctive words. The owner decided on
    Dec 18 2026 that the site may use the transcript text (PLANS/duet-oral-argument.md); Oyez transcripts still can't be
    mirrored (CC BY-NC), only linked. Built on branch duet/oral-argument.
15. **Legal analytics (M).** Opinion length and citation patterns over time.
16. **Research assistant phase 3 (L).** Approved Dec 11-14 (incl. the in-browser model test); check its status in
    PLANS/research-assistant.md before starting. Synthesis across sources, searching only a chosen project or casebook.

## C. New free sources (from the Dec 18 Westlaw inventory check)

The owner's two Westlaw title lists (4,278 legal titles) were sorted by whether a free, reusable copy exists: about 19% have a
free public-domain equivalent, about 28% are in-copyright journals we can only index and link, about 11% are partly free,
about 35% are West's own editorial material (never usable) and about 7% are foreign or out of scope. Per-title verdicts:
`ops/westlaw-free-sources.csv`. In priority order:

1. **State appellate case law (L).** State supreme and appellate court opinions from CourtListener bulk data and the
   Caselaw Access Project (CC0), constitutional cases first, in the circuit-case format with citing references; never West
   headnotes or synopses. The biggest free gap (about 50 Westlaw databases).
2. **Federal bills and legislative history (M to L, PC only).** Bills, public laws, Statutes at Large, committee reports and
   the Congressional Record from govinfo and congress.gov, linked to U.S. Code sections. Shares work with statute history (B13).
3. **More constitutional-law journals (M per wave).** About 100 con-law journals Westlaw carries are not in
   `scripts/sources.tsv` or `sources_new.tsv`; check them against every journal on the site, then add in waves of about 30
   under the more-journals Major Project. Index and link only.
4. **[Codex] State court rules, more states (M).** Live for IA, ME, OH, RI, WV and TX evidence (Dec 18). Civil, criminal, appellate and evidence rules from state court sites; skip any state
   whose terms forbid reuse.
5. **[Codex] State attorney general opinions, more states (M).** Live for CA and OH (Dec 18). Constitutional opinions from AG sites, largest states first, linked to
   the statutes and cases they cite; skip any state whose terms forbid reuse.

Not worth doing: state administrative codes (low constitutional value, many states restrict reuse), agency decisions, state
trial filings and dockets (no free source), federal trial filings beyond RECAP (CourtListener quota), West editorial material,
foreign law.

## D. Parked (keep the idea, don't start)

- **Quotation and brief-to-opinion tracing**: tracing quotes between opinions is doable; comparing briefs needs brief texts
  whose reuse terms are unclear.
- **Constitutional hypotheticals**: AI-written scenarios carry accuracy risk; the Socratic quizzes cover some of it.
- **Reader prediction game**: the Forecast record already scores the model; a reader game adds little.
- **Usage measurement**: needs a third-party analytics script; owner to decide whether to add a privacy-friendly one (e.g. GoatCounter, no cookies).

## Already on the site or dropped (do not rebuild)

- Find in this document, recently viewed, keyboard shortcuts (? panel), CSL-JSON and whole-folder/casebook export, Code of Federal Regulations reader (Codex, Dec 18).
- Case preview cards on case links across the site; coverage notes (what was checked, when, no flag is not good law) on citing lists and citator flags; OCR/source note on the opinion reader; larger touch targets on phones; most-cited passages fold away on phones so the case tabs sit higher (Dec 18).
- Pin cites and Bluebook copy (Dec 18); copy quote with citation; RIS, BibTeX, CSV export and Zotero tags.
- Opinion reader with opinion parts and authors, star pages, footnotes, linked citations, table of authorities.
- Citator treatment flags with the citing sentence; circuit good-law status; citing lists with sentences (Dec 18); courts of appeals citing each Supreme Court case, with depth and treatment (Dec 18).
- Opinion-text search with terms and connectors (/s, /p, /n, !, *), exact phrases, highlighted matches.
- Saved searches, folders, read history, research trail, custom casebooks, side-by-side reading, circuit compare.
- RSS feeds (authors, topics, new, decided, overruled); data downloads with CITATION.cff.
- Founding-era word search and the Companion dictionary; course outlines, class syllabi, flashcards, quizzes.
- Doctrine pages with camps and timelines; related articles; citation trends; forecasts and the Forecast record.
- Dropped: a reader error-report form (owner, Dec 11); cross-device sync and email digests (the site has no server or accounts).
