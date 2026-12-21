# Doctrines on case pages (Duet stream, branch duet/case-doctrines)

Idea 1 of the data-integration brainstorm (Dec 20 2026; Jack asked to work through it): "Doctrines this case shaped".
The research doctrine pages (#/doctrines/<id>) list 6,047 Supreme Court cases between them, with the side (camp) many
leading cases took, but no case page said which doctrines list it.

## What it does

- `scripts/build_case_doctrines.py` turns the case lists in `docs/data/doctrines.js` around into
  `docs/data/case-doctrines/<x>.js` (16 one-line files, 293 KB together, about 18 KB each; a case goes to the file named by
  the first hex digit of the same FNV-1a hash that picks its `docs/data/case/<xx>.js` file). No new matching and no new
  text: every row is copied from doctrines.js. Sides come from the taxonomy's leading opinions (with the opinion meant when
  it isn't the Court's, e.g. "Scalia, J., dissenting") and Claude's camp labels (marked AI, as on the doctrine pages).
- Case pages get a "Doctrines" panel in the sidebar, above "Studied in": the doctrine pages where the case is a leading case
  or has a named side, then "Also listed on N doctrine pages" (collapsed) for rows that rest only on a topic tag (AI), a
  Supreme Court Database issue, a name in the summary (narrower doctrines) or a broad Advanced doctrine section.
  Hidden when no doctrine page lists the case.

## Sample check

- Bruen was listed as a "Guide or leading opinion" case on the Voting and Substantive due process pages only because the
  Advanced doctrine section "C. Other fundamental-rights domains" (shared by three doctrine pages) names it. The build marks
  such rows (source bit 16: the case's only curated reason is a section several doctrine pages share), and the case page
  puts them under "Also listed on". 51 rows across the site; 35 of them were plainly misplaced (Heller under Voting,
  Barnette under Campaign finance), the rest reasonable but not "shaped".
- 30 random rows from the main list read right (e.g. Wickard: Commerce Clause, broad commerce power; Plessy: Equal
  protection, Harlan, J., dissenting: anticlassification; Morrison v. Olson: both separation-of-powers camps).
- 25 random "named in the summary" rows: about 22 right; misses like Harris v. Quinn under Home searches ("home" care
  workers) and Polar Tankers under One person, one vote. These stay under "Also listed on" with their reason shown.
- The root cause (shared Advanced sections) is in build_doctrines.py; fixing it there would also clean the doctrine pages'
  lists. Not done here (it needs the full rebuild on the PC).

## Checks

- `node tests/case-doctrines.cjs`: renders the panel with a stand-in element (Bruen, Morrison v. Olson, an unknown case),
  checks the JS hash against the build script's for sample ids, and that every row's doctrine is in doctrines-index.js.
- Not checked in a real browser from the cloud (no browser can reach a local preview here).

## Rebuild

`python scripts/build_case_doctrines.py` after `build_doctrines.py`. No PC step and no R2 upload.
