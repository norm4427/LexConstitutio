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

Updated Dec 21: items that went live were moved to the done list at the end; each item below says only what is left.

1. **Findable by search engines (M).** Live for cases, doctrines, statutes and articles (Dec 18); case pages render from a
   small per-case file (Dec 19) and case and article URLs are served by the lex-seo Cloudflare Worker (Dec 19). Left: the
   owner submits the sitemap in Google Search Console; Codex PR #89 (crawlable links to every record) waits for review.
1b. **Move bulk files to R2 behind Cloudflare (M).** R2 custom domains are live (opinions., statutes. and
   audio.lexconstitutio.com, Dec 19). docs/ is about 0.9 GB (Dec 21), just under GitHub Pages' 1 GB limit. Left: an upload
   route for bulk data (rclone on the PC, or R2 secrets in GitHub Actions), then move the biggest data files there
   (articles.js, the in-browser search model). Public-domain or site-built data only; never re-host in-copyright articles.
2. **Finish full-text search (M).** Opinion text, U.S. Code text (Dec 21) and articles and authors in the header search
   (Dec 21) are live. Left: search over article texts, only where reuse is licensed.
3. **Citator gaps (M).** Hand-checked sample for missed negative treatment done and the circuit citator rescanned (Dec 19-21).
   Left: circuit "questioned / limited" flags, waiting on the local-model checks.
4. **Opinion reader coverage (M).** 14,001 of 29,116 cases have text (Dec 21). The Caselaw Access Project download stays
   skipped (robots.txt), so about 14,600 older opinions have no text for now.
5. **Circuit courts phase 4 and older years (L).** Review signals, en banc and unpublished labels, quoted tests, the
   likelihood score and watchlist are live (Dec 21). Left: the split likelihood score does not beat chance (backtest AUC
   0.51) and needs rethinking; older years (Major Project on the Storyboard).
6. **Doctrine evolution and argument maps (L).** "How the test changed" is live for 12 doctrines and argument maps for four
   (Heller, Lopez, Jones, Grutter). Left: argument maps for more doctrines.
7. **Structured article summaries (M, local model).** Thesis, arguments, method, key authorities, criticisms, each line
    linked to its source passage. Comes after the current abstracts and tags jobs.
8. **Interpretive-method tags (L, local model).** Mark opinion passages as text, history, structure, precedent,
    consequences; then method over time and by justice on the justice profiles.
9. **Statute history (L, PC only).** Pilot titles live Dec 21 (earlier versions, compare view, each law's bill, reports
   and Record). Left: the full Code run on the PC.
10. **Oral argument analysis.** Live Dec 21 (transcript text, search, analysis OT2004-2026). Left: the vote models still
    use the old extraction.
11. **Research assistant phase 3 (L).** Approved Dec 11-14 (incl. the in-browser model test); check its status in
    PLANS/research-assistant.md before starting. Synthesis across sources, searching only a chosen project or casebook.

12. **Connected statutes: acts of Congress (M).** Built Dec 21 in the cloud (Duet, branch duet/statutory-research, notes in
    PLANS/duet-statutory-research.md): 13,153 federal laws with names from the Code's short-title notes plus a sourced
    nickname list; act and part pages (`#/act/pl-92-318/title-ix`) with the Code sections each law enacted, added or
    amended, the Statutes at Large cite and enacted-text link, amendment timeline, CFR parts and live Federal Register
    documents labelled by legal effect, citing cases and articles; a "Part of" panel on every Code section; Pub. L.
    numbers linked across the Code pages; acts in site and Code search (Title IX, Obamacare, RFRA, Section 1983,
    Pub. L. 92-318). Round 2 (Dec 21): names from References in Text notes, Related acts, defined terms, an act line
    on each Code section, state act names from 48 state codes (#/acts/states), 29 U.S.C. 701-718 outline fix. Left,
    highest value first: PC builds and uploads, then the weekly job (S); the Popular Name Table on the PC (S); act
    names in citing lists (S); defined terms highlighted in the text (S); state session laws (round 3, Dec 21: 35 codes,
    #/state-laws; left: official text links for more states, codes printed without history lines) (M);
    classification tables for full act-to-Code crosswalks (M, PC); the rulemaking chain with vacated rules (M);
    enacted text beside today's Code text (L); bill numbers and sponsors (M, PC); private laws (S, low value).

## C. New free sources (from the Dec 18 Westlaw inventory check)

The owner's two Westlaw title lists (4,278 legal titles) were sorted by whether a free, reusable copy exists: about 19% have a
free public-domain equivalent, about 28% are in-copyright journals we can only index and link, about 11% are partly free,
about 35% are West's own editorial material (never usable) and about 7% are foreign or out of scope. Per-title verdicts:
`ops/westlaw-free-sources.csv`. In priority order:

1. **State appellate case law (L).** Live Dec 21: nine state supreme courts (IL, MA, NH, VT, NJ, VA, GA, SC, DE; 37,483
   constitutional decisions) from CourtListener bulk data, with citing lists, and the Illinois Constitution with its citing
   decisions. Left: more states, then intermediate appellate courts. static.case.law is off limits (robots.txt); never
   West headnotes or synopses.
2. **Federal bills and legislative history (M to L, PC only).** Pilot titles live Dec 21. Left: the full Code run.
3. **More constitutional-law journals (M per wave).** Gap list of 215 journals done; waves 1 and 2 plus the journals' own
   sites added about 3,000 articles (43,155 in all, Dec 21). Left: 345 articles in the local relevance check, citation
   counts for the 671 newest, then waves 3 to 8. Index and link only.
4. **[Codex] State court rules, more states (M).** Live: all four sets for IA, ME, MN, OH, RI and WV; Texas evidence,
   civil and appellate rules (Dec 20). Skip any state whose terms forbid reuse.
5. **[Codex] State attorney general opinions, more states (M).** Live: 20 California and two Ohio opinions (Dec 20).
   Largest states next, after confirming reuse terms.

Not worth doing: state trial filings and dockets (no free source), federal trial filings beyond RECAP (CourtListener
quota), West editorial material, foreign law. Administrative codes and agency decisions moved to the Storyboard's
Administrative Law Expansion backlog (owner, Dec 18).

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
- Live Dec 19-21: research projects with tags and "+ Project" in the library and PDF readers; follow doctrines, statutes and
  splits with alerts and feeds; scholarship map and article-to-article links; justice profiles (positions by doctrine,
  most-quoted passages, later treatment); legal analytics (opinion length and citation patterns); clause drafting history,
  clause crosswalk and clause hubs; doctrines on case pages; historical analogue finder; opinion revisions (slip vs
  print); Federal Register, current eCFR and CFR version comparison since 2017; circuit likelihood score and watchlist.
- Dropped: a reader error-report form (owner, Dec 11); cross-device sync and email digests (the site has no server or accounts).
