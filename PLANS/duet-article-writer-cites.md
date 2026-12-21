# Duet stream: article writer, step 2 (branch duet/article-writer-cites, on duet/article-writer)

Step 2 of the article writer Jack asked for on 2026-12-21 ("go through all three steps of the build"): the article citation
formatter for every journal, the Id. and supra short forms, a cite and quote check, and first pages for articles that have
none. Step 1 (PR #133) already draws full cites, Id., supra and the short case form; this branch finishes the journal
names, adds the check and fills first pages.

## What changed
- docs/app-writer-cite.js: `journal(id, name, siteAbbr)`: Bluebook journal names (T13). The site's ABBR table (app.js)
  first; then a checked list for the 32 harvested journals it doesn't cover (U. Pa. J. Const. L., First Amend. L. Rev.,
  B.C. L. Rev., Hastings L.J., ...); then, for the journals of cited works, the T13 word table and the spacing rule 6.1(a)
  (adjacent single capitals close up, but a capital for a place or institution stays apart from J., L. and Q.: B.U. L. Rev.,
  Cath. U. L. Rev., S.C. L. Rev.; "Law" stays whole as a first word). A name that is a repository's ("eCommons", "Scholarship
  Repository") is flagged.
- docs/app-writer-check.js (new): the Check view, beside Write.
  - Citations: articles without a first page (with a box to add it), first pages from OpenAlex (to confirm), journal names
    that look wrong, cases with neither a U.S. Reports cite nor a docket number, case pin cites outside the case's pages
    (where each case starts in its volume, data/caseindex.js; the next case may begin on the page this one ends).
  - Quotations in the text: matched against the opinion of the case its footnote cites with the brief checker's matcher
    (LexBriefCheck._test.matchQuote: punctuation and case ignored, ellipses and bracketed changes skipped); found, found on
    another page than the pin, partly found, or not found. Quotations from articles are listed as not checkable here.
  - Empty footnotes. Every row goes to its footnote or its quotation.
- docs/app-writer.js: article sources take the Bluebook journal name; a missing first page is filled from
  docs/data/first-pages.js (marked as from OpenAlex, so the check lists it); loads app-writer-check.js.
- scripts/first_page_backfill.py (new): `sources` (each journal's OpenAlex source: the ids in openalex.sh, sources_new.tsv
  and oa_refs_sources.tsv, else a name search whose display name must equal the journal's), `fetch` (every work of each
  source, page paging, a decade at a time past 10,000), `match` (same normalized title, or title + subtitle for 30+
  characters; same volume; year within one; exactly one first page; the page not the volume or the year), `apply` (for the
  PC: writes the pages into articles.js, keeping its serialization).
- data/first_pages.json: the 85 sources chosen and the 14,292 pages found, each with its OpenAlex work id.
- docs/data/first-pages.js (248 KB): the pages for articles that still have none, read only by the writer.
- docs/styles-writer.css: the Check view. tests/article-writer.cjs: journal names, pin ranges, pins outside a case,
  quotations before a marker.

## First pages: what was filled and how far to trust it
- 27,878 articles had no first page; 26,793 are in journals with an OpenAlex source; 14,292 got one (51%).
- On the 8,318 articles that already had a first page and that the same rules match, OpenAlex agrees on 8,313 (99.94%);
  the 5 that differ are early Harvard Law Review notes.
- Not filled: 13,586 articles. Journals with no OpenAlex source of their own name (BYU L. Rev., BYU J. Pub. L., Cardozo Pub.
  L. Pol'y & Ethics J., Geo. J.L. & Pub. Pol'y, Hamline J. Pub. L., Mich. J. Race & L.), the x- journals of cited works, and
  journals where OpenAlex has the titles but no pages (for example S. Cal. L. Rev. 0 of 245, Harv. C.R.-C.L. L. Rev. 0 of 154,
  UCLA L. Rev. 6 of 262). In the writer these show a blank and the Check view asks for the page.

## Left for the integrator (the PC)
- After merging: `python scripts/first_page_backfill.py apply`, then `scripts/build_article_shards.py`, `build_seo.py` if
  it uses pages, and stamp. That puts the pages into articles.js for the rest of the site and empties first-pages.js. Not run
  here because articles.js (36 MB) is rewritten by other PC jobs (the journals wave 2 merge is pending), so a cloud commit
  of it would conflict.
- No real browser here: the Check view was driven in jsdom (a pin outside the case, a quotation found on another page, an
  article quotation, a missing first page filled in from the box and the footnote redrawn). Please look at it in Chrome.
