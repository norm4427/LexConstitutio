# December coverage work

## Historical constitutions

The separate reader at `#/historic` has 61 editions from the seven volumes of [Thorpe (1909)](https://archive.org/details/federalstatecons01thor). The end-of-year groups contain 14 states for 1791 and 37 for 1868. The early filter includes editions from 1776 through 1800.

For the comparison on clause pages, load `docs/data/historic/index.js`. Each entry in `window.HISTORIC_INDEX` has `id, state, name, edition, from, until, snapshots, source, volume`. Use the lowercase postal abbreviation in `state` and membership in the numeric `snapshots` array. Years are approximate, with an exclusive upper bound or null. Load `docs/data/historic/<id>.js` for `window.HISTORIC_TEXT[id]`, an ordered array of `{article, section, text}`. Unnumbered paragraphs may contain headings or editorial notes. Link to `#/historic/<id>?p=<zero-based paragraph number>`.

Run `python scripts/build_historic.py --download` for pinned OCR. These are printed editions. Amendments are not consolidated into exact snapshots. Verify ambiguous headings, Reconstruction transitions and OCR against the scans before quoting.

## Congressional Research Service

`#/library/crs` includes 176 distinct report IDs from [EveryCRSReport](https://www.everycrsreport.com/), using the newest edition in the cached catalog. Each entry links to the report and Congress.gov. There are 116 extracted summaries, 25 doctrine categories, 78 constitutional provisions and 786 distinct Code sections. Automatic references can include historical law. Run `python scripts/crs_legal.py --refresh` to rebuild `docs/data/crs-legal.js` separately from flashcards.

## Executive opinions

Run `python scripts/executive_sources.py` and `python scripts/build_executive.py` with Beautiful Soup and PyMuPDF installed. The build caches public documents in `data/raw/executive`. The reader at `#/executive` searches titles and years in `docs/data/executive/index.js` and loads only the selected volume and page group.

- [DOJ volumes](https://www.justice.gov/olc/opinions-volume) 1–44, including both parts of volume 4 and supplemental volume 1, provide 1,155 indexed openings. All 46 PDFs have searchable browser text in 32-page groups. Opening pages require title overlap with the contents entry. The page controls navigate the entire volume because some headings could not be matched. Verify dates and page boundaries against the PDF.
- Ten [recent OLC postings](https://www.justice.gov/olc/opinions) have text. The landing page leaves a gap after volume 44. Pagination is disallowed for this crawler. Additional years need a permitted source.
- The [43 Attorney General volumes](https://archive.org/details/op-atty-gen) have 278 selected entries through 1974. Three include opinion text. The others include printed introductions and volume links. OCR cleanup handles spacing and line breaks. More transcription, page identification and proofreading are open.
- Citation links use detected references in the displayed text. U.S. Reports citations require a unique local case. Clause IDs are checked against the Constitution dataset. Code sections may have changed. Topic ordering uses keywords and can produce false matches.

## Decisions below

`data/decision-below.tsv` records 35 reviewed state or district decisions. Run `python scripts/decision_below.py` with CourtListener's September 30, 2026 citations dump in `data/raw/cl-bulk`. The builder rejects overlap with `sc-lower.js` and writes `docs/data/sc-below.js`. Each Supreme Court ID maps to an array of court, citation, CourtListener cluster ID and local route. The last two fields may be null. The reader prefers local opinions and labels unresolved citations as searches.

There are 32 direct matches. [Gideon](https://www.courtlistener.com/c/so-2d/135/) and [Crawford](https://www.courtlistener.com/c/wash-2d/147/) use the named record in each reporter index and require the same ID in the dump. Mapp has no matching citation in the dump. T.L.O. and Blakely have multiple or conflicting records. All three retain searches. The broader docket remains open.

## Verification

Run unittest discovery under `tests` for `test_historic.py`, `test_crs_legal.py` and `test_coverage_readers.py`. Chrome checks at widths 1280 and 390 covered both historical and CRS lists and readers, the executive catalog, OLC page changes, an Attorney General opinion and the Miranda link.
