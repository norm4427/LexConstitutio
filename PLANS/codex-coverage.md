# December coverage work

## Historical constitutions

The separate reader at `#/historic` has 61 editions from the seven volumes of [Thorpe (1909)](https://archive.org/details/federalstatecons01thor). The end-of-year groups contain 14 states for 1791 and 37 for 1868. The early filter includes editions from 1776 through 1800.

For the comparison on clause pages, load `docs/data/historic/index.js`. Each entry in `window.HISTORIC_INDEX` has `id, state, name, edition, from, until, snapshots, source, volume`. Use the lowercase postal abbreviation in `state` and membership in the numeric `snapshots` array. Years are approximate, with an exclusive upper bound or null. Load `docs/data/historic/<id>.js` for `window.HISTORIC_TEXT[id]`, an ordered array of `{article, section, text}`. Unnumbered paragraphs may contain headings or editorial notes. Link to `#/historic/<id>?p=<zero-based paragraph number>`.

Run `python scripts/build_historic.py --download` for pinned OCR. These are printed editions. Amendments are not consolidated into exact snapshots. Verify ambiguous headings, Reconstruction transitions and OCR against the scans before quoting.

## Congressional Research Service

`#/library/crs` includes 176 distinct report IDs from [EveryCRSReport](https://www.everycrsreport.com/), using the newest edition in the cached catalog. Each entry links to the report and Congress.gov. There are 116 extracted summaries, 25 doctrine categories, 78 constitutional provisions and 786 distinct Code sections. Automatic references can include historical law. Run `python scripts/crs_legal.py --refresh` to rebuild `docs/data/crs-legal.js` separately from flashcards.

## Executive opinions

Run `python scripts/executive_sources.py` and `python scripts/build_executive.py` with Beautiful Soup and PyMuPDF installed. The build caches public documents in `data/raw/executive`. The reader at `#/executive` searches titles and years in `site-data/executive/index.js` and loads only the selected volume and page group.

- [DOJ volumes](https://www.justice.gov/olc/opinions-volume) 1–44, including both parts of volume 4 and supplemental volume 1, provide 1,367 indexed records locally, including a volume 4A summary pointing to the full text. All 46 PDFs have searchable browser text in 32-page groups. Opening pages require title overlap with the contents entry. The page controls navigate the entire volume because some headings could not be matched. Verify dates and page boundaries against the PDF.
- The local build includes 44 [DOJ postings](https://www.justice.gov/olc/opinions) spanning 2021–2026. The latest eight additions include 185 PDF pages. Use the date printed on the [Equal Rights Amendment opinion](https://www.justice.gov/sites/default/files/opinions/attachments/2022/01/26/2022-02-26-era.pdf), January 26, 2022. Its attachment filename says February. The list remains selective. The rotating landing page omits older documents and automated pagination is disallowed. Record reviewed direct PDF paths, dates and titles in `data/executive/posted.json`. Run `python scripts/build_executive.py --supplement` to rebuild posted opinions, the reviewed volume indexes and AG volumes with reviewed sources against the existing catalog. The same additions are included in a full build.
- The [43 Attorney General volumes](https://archive.org/details/op-atty-gen) have 278 selected entries through 1974. Twenty-six include opinion text. [Pardon of David Babe](https://archive.org/download/op-atty-gen/004.pdf#page=334) occupies printed page 325 of volume 4. The next heading on that page begins a separate opinion. Volume 2 adds the refund opinion (printed pages 189–190), pardons and forfeitures (329–331) and recess appointments for Navy agents (333–336). PDF page numbers in volume 2 are eleven higher than print. All ten indexed selections in volume 1 have text. This is a selection, not the entire volume. Volume 1 transcriptions in `data/executive` cover the power to cause an arrest (printed pages 229–230), land redemption (378–380), removal of prisoners (404–405), public land intruders (475), conditional pardons (482–483), executive authority to fill vacancies (631–634), the judiciary and the executive (681–684) and Michigan judicial tenure (696–697). PDF pages are one lower. The text retains historical terminology and numbering, including the amendment numbering in the arrest opinion. Paragraph spacing and punctuation were normalized against the scans. The other 252 have printed introductions and opening-page links. OCR cleanup handles spacing and line breaks. Dec 23 (Claude Duet, while Codex is out of usage): volume 3 adds five opinions read against the scans: the President's power to expel intruders from Chickasaw lands (printed 255–257, PDF 268), the existence of war with the Seminoles (307, PDF 320), Territorial judges not liable to impeachment (409–411, PDF 422), reprieves and pardons (418–419, PDF 431) and the pardoning power over contempt fines (622–623, PDF 635). PDF pages in volume 3 are thirteen higher than print. More transcription, page identification and proofreading are open.
- Citation links use detected references in the displayed text. U.S. Reports citations require a unique local case. Clause IDs are checked against the Constitution dataset. Code sections may have changed. Topic ordering uses keywords and can produce false matches.

### December 22 opening-page review

The seven files for volumes 1–6 in `data/executive/olc-*.json` record printed page, PDF page, date and title. The review adds 184 records in these volumes. Repeated scan pages make a fixed page offset unreliable. The builder checks the date, heading and printed page, with explicit exceptions for unreadable footers and for dates found in introductory text or the table of contents. Volume 4A printed page 11 is a summary of the opinion on printed page 233.

The table of contents supplies the title where OCR damages the heading. Check the linked scan before quoting. Six corrected records across volumes 6, 20 and 24 retain their original bookmark IDs, so use the source URL to find the opening page. The full build and `--supplement` share these checks.

### December 28 source checks

The 33 entries in `olc-additions.json` comprise 28 additions and five destination corrections. The seven new openings are volume 7 page 36, volume 16 pages 6 and 85, volume 21 pages 68 and 135, and volume 23 pages 111 and 181. [Volume 23, PDF page 121](https://www.justice.gov/media/631376/dl?inline#page=121) prints 111 where the text layer says “Ill”. A second comparison removed indexed titles from the contents, longest first, to catch broken page numbers and punctuation. The 706 records in volumes 7–35 account for the opinion headings. Dates matched the opening or contents except for the known “Febrary” typo in volume 14. This checks the index, not every line of the opinions.

All ten OLC PDF links on the [current DOJ page](https://www.justice.gov/olc/opinions) are already in the 44 posted records. The [volume list](https://www.justice.gov/olc/opinions-volume) ends at 44. The year filter and first sitemap page returned access denials. No automated pagination was used. An authorized historical listing or direct source PDFs are needed to verify completeness after 2020.

The seven new Attorney General transcriptions cover removal of causes, contempt fines and the Babe pardon (volume 4, printed pages 300, 317 and 325), restoration of rights (9, page 478), the President’s pardon (12, page 81), applications for pardon (14, pages 20–21), and amnesty (20, page 668). The scans determine the boundaries, including where another opinion begins on the same page.

`data/executive/ag-openings.json` records PDF pages for the 252 remaining introductions. Each title was compared with the corresponding PDF text layer. Thirteen date corrections include the July 14, 1960 recess appointments opinion, which mentions the later date August 8. The Philippine constitution and monetary measure entries now open at the opinions rather than their index digests. The signature on the preceding opinion was removed from the Offices of Trust heading. Proofread the full opinions before replacing introductions with transcriptions.

## Decisions below

`data/decision-below.tsv` has 269 decisions. Of these, 164 additions were matched from the dispositions in `data/syllabi` to state and district indexes, checking the lower citation, parties and filing date. Consolidated appeals use the lead case. `data/decision-below-local.tsv` pins the shard, cluster and filing date so the builder rejects changed matches. Of 245 local links, 229 are state decisions and 16 are district decisions. Another 23 link to CourtListener, including [United States v. Miller](https://www.courtlistener.com/c/f-supp/26/), No. 3926, January 3, 1939. Food Machinery shares its reporter page. The last links to the [September 18, 2014 Nevada opinion](https://law.justia.com/cases/nevada/supreme-court/2014/53264.html), No. 53264, reviewed in Hyatt in 2016. Neither 2017 opinion under that docket is the reviewed decision. [Sorrell](https://www.courtlistener.com/c/sw-3d/170/) matches 170 S.W.3d 35, ED 84268, July 5, 2005, cluster 2352187.

Run `python scripts/decision_below.py` with CourtListener’s September 30, 2026 citations dump in `data/raw/cl-bulk`. Use `--routes` to refresh destinations without the dump. This checkout reused prior reviewed IDs for unchanged cases. The four reader fields are court, citation, cluster ID and preferred destination. The last two can be null. The reviewed set excludes existing circuit and state links. Missing or truncated dispositions, ambiguous companion cases and lower decisions outside the available indexes still need review.

### Earlier sources

Before Dec 23 there were 94 direct matches. The latest 32 state appeals were checked against GovInfo U.S. Reports volumes 540, 541, 543, 545, 547, 565, 566, 568–570, 572, 574, 576 and 578. Eight direct appeals were checked against the district court named in the caption and the cited disposition in GovInfo U.S. Reports volumes 350, 540, 541, 546, 548, 572 and 576. The earlier 29 additions were checked against the captions and dispositions in GovInfo U.S. Reports volumes 543–554 (USREPORTS-volume-page). Consolidated cases use the lead docket. [Gideon](https://www.courtlistener.com/c/so-2d/135/) and [Crawford](https://www.courtlistener.com/c/wash-2d/147/) use the named record in each reporter index and require the same ID in the dump. The local state indexes identify T.L.O. and Caballes by name on shared pages. Mapp has no matching citation in the dump. Blakely, Recuenco, Sorrell, Davenport, Danforth and Kentucky Department of Revenue v. Davis have multiple or conflicting records. Hillman and Hyatt have no match in the dump and Lynch has three candidate records. Dec 23 (Claude Duet, finishing this queue while Codex is out of usage): eight of those ten are matched by hand to the site's own state court records (`HAND` in `scripts/decision_below.py`, each checked by court, caption, citation or date, and docket number), so there are now 102 direct matches and 80 open on this site (`--routes`).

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
