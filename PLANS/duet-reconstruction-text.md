# Duet stream: reconstruction-text (storyboard item 29)

Item 11 left out the library texts of Cooley's *Constitutional Limitations* (1868), Pomeroy's *Introduction to
Constitutional Law* (1868) and Reconstruction in Congress parts 7-13, because the scans' OCR was too garbled to publish.
Antigravity found no proofread edition on Project Gutenberg or Wikisource. This stream builds proofread texts from the
scans' OCR, compared with a second transcription wherever one exists. Branch `duet/reconstruction-text`.

## What is on the branch

| Library part | Text file (`data/library_proofread/`) | Words | Scan read | Second transcription compared |
|---|---|---:|---|---|
| Cooley, ch. X: personal liberty, slavery and the Thirteenth Amendment (pp. 295-299) | `cooley-1868-slavery` | 1,196 | `atreatiseoncons03coolgoog` (1st ed., 1868) | 1871 2d ed. (`cu31924065701231`), 1874 3d ed. (`cu31924019912777`, `treatiseonconsti00cool`) |
| Cooley, ch. XI: "the law of the land" and due process (pp. 351-356) | `cooley-1868-law-of-the-land` | 1,231 | same | same |
| Cooley, ch. XI: unequal and partial legislation (pp. 389-396) | `cooley-1868-unequal-legislation` | 1,777 | same | same |
| Pomeroy §§ 116-118: legality of the Thirteenth Amendment (pp. 76-78) | `pomeroy-1868-s116-118` | 804 | `introductiontoco00pome` (1868) | 1880 ed. (`cu31924019960834`), 1883 ed. (`introstud00pome`) |
| Pomeroy §§ 212-215: the proposed § 2 of the Fourteenth Amendment and congressional suffrage (pp. 134-136) | `pomeroy-1868-s212-215` | 780 | same | same, plus 3d ed. (`anintroductiont01pomegoog`) |
| Pomeroy §§ 231-237: whom the Bill of Rights binds; the proposed Fourteenth Amendment (pp. 145-151) | `pomeroy-1868-s231-237` | 2,296 | same | same |
| Reconstruction in Congress 7: 13th Am., Senate passage, Apr. 8, 1864 (Globe 1490) | `globe-1864-04-08-senate-13th` | 118 | `congressionalglo7387unit` | microfilm issue `sim_..._1864-04-09_93` |
| 8: 13th Am., House passage, Jan. 31, 1865 (Globe 531) | `globe-1865-01-31-house-13th` | 551 | `congressionalglo7390unit` | microfilm issue `sim_..._1865-02-02_34` |
| 9: Senate debate on Trumbull's citizenship amendment to the civil rights bill, Jan. 30, 1866 (Globe 498-504) | `globe-1866-01-30-senate-citizenship` | 13,365 | `congressionalg7391unit` | none found (see below) |
| 10: Civil Rights Act, House veto override, Apr. 9, 1866 (Globe 1861) | `globe-1866-04-09-house-override` | 804 | `congressionalglo7392unit` | microfilm volume `sim_..._1866_index_0` (badly garbled; used for names only) |
| 11: 14th Am., Senate passage, June 8, 1866 (Globe 3042) | `globe-1866-06-08-senate-14th` | 130 | `congressionalglo00unit` | none usable |
| 12: 14th Am., final House passage, June 13, 1866 (Globe 3149) | `globe-1866-06-13-house-14th` | 302 | `congressionalglo00unit` | none usable |
| 13: 15th Am., Senate Judiciary Committee report, Jan. 15, 1869 (Globe, 40th Cong., 3d Sess. 379) | `globe-1869-01-15-senate-15th` | 129 | `sim_..._1868-12-07` (microfilm, modern OCR) | none found |

About 23,500 words in all. The site files (`site-data/lib/cooley-limitations-1868*.js`, `pomeroy-constitutional-1868*.js`,
`reconstruction-congress-7.js` to `-13.js`, and the updated `reconstruction-congress.js`) were written by
`scripts/library_books.py`'s own `build_collection`/`write_book` code from these files; the Site data workflow copies
them to R2 after the merge. `docs/data/lib-index.js` has the three entries (only those three changed).

Edition handling: both treatises are the 1868 first editions, and every page number is the 1868 page. Later editions
(Cooley 1871/1874, Pomeroy 1875-1883) served only as second transcriptions of sentences the author did not revise; where
a later edition's wording differs, the 1868 OCR reading stands. The 1874 Cooley that Antigravity named
(`treatiseonconsti00cool`) is the 3d edition, so it was never used as the text, only as a check.

Selections: Antigravity's ranges were partly fragments (its Pomeroy "§ 2" part was two sentences cut mid-word, and its
Cooley "equality" part one sentence). The new parts are whole sections: Cooley's full "Unequal and Partial Legislation"
subsection (where the "Equality of rights" passage sits), Pomeroy §§ 116-118, 212-215 and 231-237 (Barron v. Baltimore
through the proposed Fourteenth Amendment). Part 9 is the whole of the Jan. 30, 1866 Senate debate on the amendment,
from Trumbull's motion to Lane's "or tribal authority" (one day's debate, pages 498-504; Antigravity's range was the same
text). Parts 7-13 keep Antigravity's numbering and titles, after parts 1-6, so saved reading places don't move.

## Method

1. Text layers: archive.org's OCR (`_djvu.txt`) for each scan, read through `https://archive.org/stream/<id>/<id>_djvu.txt`
   (`scripts/proofread/iatext.py`). Searched archive.org for every other copy: there is only one 1868 scan of each
   treatise with a text layer (the 300-ppi `treatiseonconsti0000cool`, a 1972 reprint of the 1868 Cooley, is a lending
   item with no public text). For the Globe, the microfilm series (`sim_united-states-congress-congressional-globe_*`)
   is a second, independent scan with a newer OCR engine, but it holds the 1864-65 daily issues and only some 1866 pages.
2. Extraction: `bookx.py` (body text only: running heads and footnotes in small type dropped, footnote numbers marked)
   and `globex.py` (two-column Globe pages).
3. Comparison: `wdiff.py` lines up the 1868 text word by word with each later-edition scan, and the Globe text with the
   microfilm scan; `flag.py` lists every word missing from a vocabulary of 44,500 words built from the library's clean
   Gutenberg and Wikisource texts. Every flagged word and every disagreement was read in context and decided by hand.
4. Corrections are recorded as `[old, new]` pairs in `data/library_proofread/corrections/<text>.json` (six treatise
   parts and part 9); the six short Globe records were typed out from the OCR and checked word by word against both
   scans. Footnotes are left out, as in the rest of the library; footnote numbers are removed from the text.
5. Vote lists: every YEAS, NAYS, NOT VOTING and ABSENT list was counted against the total printed after it (13 lists,
   all match), and the names checked against the members of the 38th-40th Congresses. One reading came only from the
   second scan: "James F. Wilson" (Iowa) in part 10, where the main scan reads "James P. Wilson".

## Accuracy

There are no page images to measure against: archive.org's page-image and file servers (`ia*.us.archive.org`,
`dn*.archive.org`) are refused from the cloud, so the item's "proofread against page images" step could not be done.
What was measured instead:

- **Pomeroy (3,880 words):** after correction, the text was compared again with two independent later-edition scans
  (1880, 1883), which keep these sections unchanged. Every remaining difference is an OCR error in the later scan
  (e.g. "statntes", "hous' s") or a dropped footnote; none points to an error in the new text. Measured residual error
  in the compared text: 0 of 3,880 words.
- **Cooley (4,204 words):** Cooley revised these chapters for the 1871 edition, so the later scans agree only where he
  kept his wording. Seven one-word differences remain where the 1868 reading could be either the 1868 text or an OCR
  slip, and are kept as the 1868 OCR reads: ch. X "customs" (later "custom"), "abolition" ("abrogation"), "different race"
  ("races"), "from thence" ("these"), "to bring a slave to England" ("into"); ch. XI "its act is called in question"
  ("action"), "system of law" ("laws"). They read naturally and are most likely Cooley's own revisions.
- **Globe records 7-8 (669 words):** compared with the microfilm scan; every remaining difference is a microfilm OCR
  error ("aflirmative", "Amold", "Haile").
- **Globe part 9 (13,365 words):** one scan only. 183 corrections were made (1.4 errors per 100 words in the raw OCR,
  nearly all non-words); all flagged words were resolved. An OCR misreading that forms another real word cannot be
  caught without a second scan or the page image; about fifteen of these were found and fixed by reading ("betakes" for
  "he takes", "Bat" for "But", "facets" for "facts", "lam" for "I am", "Haifa" for "Half a", "nil in cents" for "all
  intents", "arc" for "are", "1" for "I"...). Estimated residual error: well under
  1 word in 500, not measured.
- **Globe parts 10-13:** vote lists checked by count and roster; the prose checked by reading. In part 13, "previous
  condition of servitude" is read for the OCR's "condition or servitude", and the comma before "And Congress shall have
  power" is printed as a period; both are unconfirmed against the page image. In part 8, "waved their hats" is read for
  the main scan's "hale" (the microfilm scan breaks off there).

Raw OCR error rates, for comparison: the 1868 scans needed about 1 correction per 230 words (Cooley) and 1 per 100
(Pomeroy); the bound Globe scans about 1 per 70 words, and much more in the vote lists (part 10: 27 corrections in 804 words).

## What is left

- Page images: archive.org's page images open from the PC (`https://archive.org/download/<scan>/page/n<leaf>_w1100.jpg`).
  Checked there on Dec 22: all seven Cooley readings above and "waved their hats" (part 8) are as printed. Part 13 prints
  "previous condition or servitude", a misprint in the Globe, now shown as "or [of] servitude"; the period before "And
  Congress" is as printed. Part 9 was compared with its page images on Dec 22 from the cloud (archive.org's file servers now open): the
  seven pages (leaves n609-n615, pp. 498-504) were read again with Tesseract 5.3 column by column, a second OCR
  independent of archive.org's, and lined up word by word with the text (`scripts/proofread/wdiff.py`). Of 13,363
  words, 134 places differed in letters; 132 were Tesseract misreadings, checked on the image where they mattered
  ("lie upon it", "deprive him", "worked"). Two were errors in the text, now fixed: "any lesser estate" (was
  "less") and Trumbull's broken-off "but——", which had run into Cowan's reply. Every correction made by reading
  in the first pass agrees with the new OCR. The text now agrees with two independent OCRs of the page images.
- The rest of each treatise is not in the library; only the passages tied to the Reconstruction Amendments are.
- Clause history: the seven Cooley and Pomeroy rows in `scripts/reconstruction_history.json` (and the built
  `docs/data/clause-history.js`) now carry `n`, so the 13th-15th Amendment panels show "Cooley (1868) in library" /
  "Pomeroy (1868) in library" links (`docs/app-clause-history.js` already handles them). The Globe rows still link to
  archive.org only.
- `docs/app.js`: one-line change, the two treatises added to `LATER_IDS` so the library home lists them with the later
  texts instead of "More founding-era texts".

## PC steps

- Merge, then `sh scripts/stamp.sh` (lib-index.js, clause-history.js and app.js changed).
- Nothing to upload by hand: the Site data workflow copies the new `site-data/lib/` files to R2 after the merge.
- A later full `python scripts/library_books.py reconstruction-congress` rebuild reads parts 7-13 from
  `data/library_proofread/` (new source type `proof`), so it reproduces these parts; parts 1-6 come from the PC's caches
  as before.
- Optional: `python scripts/build_clause_history.py` gives the same `n` links from `reconstruction_history.json`.
