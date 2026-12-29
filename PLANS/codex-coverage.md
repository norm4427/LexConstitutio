# December coverage work

## Historical constitutions

The separate reader at `#/historic` has 61 editions from the seven volumes of [Thorpe (1909)](https://archive.org/details/federalstatecons01thor). The end-of-year groups contain 14 states for 1791 and 37 for 1868. The early filter includes editions from 1776 through 1800.

For the comparison on clause pages, load `docs/data/historic/index.js`. Each entry in `window.HISTORIC_INDEX` has `id, state, name, edition, from, until, snapshots, source, volume`. Use the lowercase postal abbreviation in `state` and membership in the numeric `snapshots` array. Years are approximate, with an exclusive upper bound or null. Load `docs/data/historic/<id>.js` for `window.HISTORIC_TEXT[id]`, an ordered array of `{article, section, text}`. Unnumbered paragraphs may contain headings or editorial notes. Link to `#/historic/<id>?p=<zero-based paragraph number>`.

Run `python scripts/build_historic.py --download` for pinned OCR. These are printed editions. Amendments are not consolidated into exact snapshots. Verify ambiguous headings, Reconstruction transitions and OCR against the scans before quoting.

## Congressional Research Service

`#/library/crs` includes 176 distinct report IDs from [EveryCRSReport](https://www.everycrsreport.com/), using the newest edition in the cached catalog. Each entry links to the report and Congress.gov. There are 116 extracted summaries, 25 doctrine categories, 78 constitutional provisions and 786 distinct Code sections. Automatic references can include historical law. Run `python scripts/crs_legal.py --refresh` to rebuild `docs/data/crs-legal.js` separately from flashcards.

## Executive opinions

Run `python scripts/executive_sources.py` and `python scripts/build_executive.py` with Beautiful Soup and PyMuPDF installed. The build caches public documents in `data/raw/executive`. The reader at `#/executive` searches titles and years in `site-data/executive/index.js` and loads only the selected volume and page group.

- [DOJ volumes](https://www.justice.gov/olc/opinions-volume) 1–44, including both parts of volume 4 and supplemental volume 1, provide 1,360 indexed records locally, including a volume 4A summary pointing to the full text. All 46 PDFs have searchable browser text in 32-page groups. Opening pages require title overlap with the contents entry. The page controls navigate the entire volume because some headings could not be matched. Verify dates and page boundaries against the PDF.
- The local build includes 44 [DOJ postings](https://www.justice.gov/olc/opinions) spanning 2021–2026. The latest eight additions include 185 PDF pages. Use the date printed on the [Equal Rights Amendment opinion](https://www.justice.gov/sites/default/files/opinions/attachments/2022/01/26/2022-02-26-era.pdf), January 26, 2022. Its attachment filename says February. The list remains selective. The rotating landing page omits older documents and automated pagination is disallowed. Record reviewed direct PDF paths, dates and titles in `data/executive/posted.json`. Run `python scripts/build_executive.py --supplement` to rebuild posted opinions, the reviewed volume indexes and AG volumes 1–2 against the existing catalog. The same additions are included in a full build.
- The [43 Attorney General volumes](https://archive.org/details/op-atty-gen) have 278 selected entries through 1974. Nineteen include opinion text. Volume 2 adds the refund opinion (printed pages 189–190), pardons and forfeitures (329–331) and recess appointments for Navy agents (333–336). PDF page numbers in volume 2 are eleven higher than print. All ten indexed selections in volume 1 have text. This is a selection, not the entire volume. Volume 1 transcriptions in `data/executive` cover the power to cause an arrest (printed pages 229–230), land redemption (378–380), removal of prisoners (404–405), public land intruders (475), conditional pardons (482–483), executive authority to fill vacancies (631–634), the judiciary and the executive (681–684) and Michigan judicial tenure (696–697). PDF pages are one lower. The text retains historical terminology and numbering, including the amendment numbering in the arrest opinion. Paragraph spacing and punctuation were normalized against the scans. The others include printed introductions and volume links. OCR cleanup handles spacing and line breaks. Dec 23 (Claude Duet, while Codex is out of usage): volume 3 adds five opinions read against the scans: the President's power to expel intruders from Chickasaw lands (printed 255–257, PDF 268), the existence of war with the Seminoles (307, PDF 320), Territorial judges not liable to impeachment (409–411, PDF 422), reprieves and pardons (418–419, PDF 431) and the pardoning power over contempt fines (622–623, PDF 635). PDF pages in volume 3 are thirteen higher than print. More transcription, page identification and proofreading are open.
- Citation links use detected references in the displayed text. U.S. Reports citations require a unique local case. Clause IDs are checked against the Constitution dataset. Code sections may have changed. Topic ordering uses keywords and can produce false matches.

### December 22 opening-page review

The seven files for volumes 1–6 in `data/executive/olc-*.json` record printed page, PDF page, date and title. The review adds 184 records in these volumes. Repeated scan pages make a fixed page offset unreliable. The builder checks the date, heading and printed page, with explicit exceptions for unreadable footers and for dates found in introductory text or the table of contents. Volume 4A printed page 11 is a summary of the opinion on printed page 233.

The 26 records in `olc-additions.json` include 21 further openings and five corrected destinations. The table of contents supplies the title where OCR damages the heading. Check the linked scan before quoting. Six corrected records across volumes 6, 20 and 24 retain their original bookmark IDs, so use the source URL to find the opening page. The full build and `--supplement` share these checks. The remaining volumes still need a complete audit.

## Decisions below

`data/decision-below.tsv` records 104 reviewed state or district decisions. Run `python scripts/decision_below.py` with CourtListener's September 30, 2026 citations dump in `data/raw/cl-bulk`. The builder rejects overlap with `sc-lower.js` and writes `docs/data/sc-below.js`. Each Supreme Court ID maps to an array of court, citation, CourtListener cluster ID and local route. The last two fields may be null. The reader prefers local opinions and labels unresolved citations as searches.

Before Dec 23 there were 94 direct matches. The latest 32 state appeals were checked against GovInfo U.S. Reports volumes 540, 541, 543, 545, 547, 565, 566, 568–570, 572, 574, 576 and 578. Eight direct appeals were checked against the district court named in the caption and the cited disposition in GovInfo U.S. Reports volumes 350, 540, 541, 546, 548, 572 and 576. The earlier 29 additions were checked against the captions and dispositions in GovInfo U.S. Reports volumes 543–554 (USREPORTS-volume-page). Consolidated cases use the lead docket. [Gideon](https://www.courtlistener.com/c/so-2d/135/) and [Crawford](https://www.courtlistener.com/c/wash-2d/147/) use the named record in each reporter index and require the same ID in the dump. The local state indexes identify T.L.O. and Caballes by name on shared pages. Mapp has no matching citation in the dump. Blakely, Recuenco, Sorrell, Davenport, Danforth and Kentucky Department of Revenue v. Davis have multiple or conflicting records. Hillman and Hyatt have no match in the dump and Lynch has three candidate records. Dec 23 (Claude Duet, finishing this queue while Codex is out of usage): eight of those ten are matched by hand to the site's own state court records (`HAND` in `scripts/decision_below.py`, each checked by court, caption, citation or date, and docket number), so there are now 102 direct matches and 80 open on this site (`--routes`). Norfolk Southern v. Sorrell (170 S.W.3d 35) and Franchise Tax Board v. Hyatt (130 Nev. 662) aren't in the state court index and keep searches; matching them needs CourtListener's search API (token) or the dump on the PC. The broader docket remains open.

## Verification

Run unittest discovery under `tests` for `test_historic.py`, `test_crs_legal.py` and `test_coverage_readers.py`. Chrome checks at widths 1280 and 390 covered both historical and CRS lists and readers, the executive catalog, OLC page changes, an Attorney General opinion and the Miranda link.

## Thorpe quotation review, December 28

The initial clause files had 757 rows across both years, including repeated quotations from 506 distinct paragraphs in 49 editions. I located all 506 in the seven Internet Archive PDF scans and ran a second OCR read on the page images. I checked discrepancies against the images, including the misread “frequently” and “holden”. I did not visually proofread every word of every paragraph. The corrections cover 201 of those paragraphs. Two additional records preserve existing Rhode Island charter corrections that a clean rebuild otherwise loses. Each record uses a zero-based paragraph index and one-based PDF page number. The builder checks the pinned source and original paragraph before applying a correction.

After rebuilding both datasets, the following matches changed.

| Year | Clause | Added | Dropped |
|---|---|---|---|
| 1791 | Self-incrimination | New Hampshire | — |
| 1791 | Seventh Amendment | Georgia | — |
| 1868 | Confrontation | Maryland, Nebraska | — |
| 1868 | Counsel | Iowa | — |
| 1868 | Double jeopardy | New York | — |
| 1868 | Fifth and Fourteenth Amendment due process (each) | Iowa | Kansas |
| 1868 | Free press | Maine | — |
| 1868 | Free speech | Maryland | — |
| 1868 | Self-incrimination | Maine, Mississippi, Oregon | — |
| 1791 | Fifth and Fourteenth Amendment due process (each) | North Carolina | — |
| 1868 | Free press | New Hampshire | — |
| 1868 | Grand jury | Mississippi | — |

The last three rows come from the review (Claude, December 29). `tidy()` in `scripts/build_historic.py` now repairs the misreadings that recur throughout the scans ("Xo" for "No", "Avhich" for "which", "peoj^le" for "people"), only where exactly one real word fits: about 2,300 words in all 61 editions. Five more quoted paragraphs were corrected against the page images. Rarer misreadings remain in passages the clause pages do not quote.

Kansas § 18 now says “remedy”. The existing rules exclude remedy clauses from both due-process matches. No matching rules changed.
