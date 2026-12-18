# Code of Federal Regulations

Dec 18, 2026. The checkout has a title list in `docs/app-code.js` and a renderer for related regulations. No bulk eCFR XML was present. The reader uses `#/code/cfr`, with one outline per title and separate part files in the U.S. Code data tree. Keep direct eCFR links for parts without a local edition.

## Implemented

- `docs/app-code.js` links from the U.S. Code and its related regulations pane. `docs/app-cfr.js` loads on demand, lists 50 titles including reserved title 35 and shows part headings, text, tables and previous/next links. Direct eCFR links remain available.
- `scripts/build_cfr.py` reads GovInfo eCFR bulk XML in document order, stages one title at a time, and rejects unsupported or duplicate part numbers before replacing published files. The text edition simplifies typography and table layout. Figures and formulas need the source.
- `python -m unittest discover -s tests -p test_cfr.py` passed with synthetic XML for headings, reserved parts, mixed content, tables, figures and malformed updates.

- Six reader checks passed in V8 with synthetic data, covering navigation, reserved titles, escaping and missing parts. The same checks are in `tests/cfr.cjs`.

- `tests/cfr.cjs` passed with sample part data. The local headless browser check counted all 50 title links at phone width.

## Live, Dec 18 (R2)

The text is served from R2 since Dec 18: `python scripts/publish_cfr_r2.py` reads the extracted data branch (`data/raw/cfr/src`), fetches part headings from the eCFR structure API (cached in `data/raw/cfr/structure`), writes `data/raw/cfr/out` and uploads it gzip-encoded to r2:statutes/cfr/ (19,452 files, about 175 MB). 8,312 parts, 225,732 sections; every non-reserved outline part has text. The GitHub-raw loader below is superseded.

## Before R2 (superseded)

`docs/app-cfr.js` reads parts from `codex/cfr-data` at commit `4421a9c1c9f5ac4d1d9b60fd775eea9e5c33ede3`. To refresh: rebuild, push a new data commit, update the pin, check a few parts at both widths.

## Dec 18 online import checkpoint

[GovInfo bulk eCFR](https://www.govinfo.gov/bulkdata/ECFR) supplied all 49 non-reserved titles.
Title 35 is reserved. XML is in `data/raw/cfr/`. The importer now identifies titles by NODE, merges
volume continuations, preserves nonempty unnumbered notes and recovers hyphenated Title 41 numbers.
The earlier duplicate rejection applies within a volume. Verify examples from Titles 26, 40 and 41.

`python scripts/package_cfr.py` produced 49 indexes in `docs/data/cfr/` and 9,673 gzip JSON files
(160,153,365 bytes) in the orphan worktree `data/raw/cfr-publish`. All packaged hashes matched the
indexes. This snapshot uses a separate GitHub branch to keep bulk text out of the Pages folder.
The old R2 deployment instructions below are superseded.

1. A chained add, commit and push was in progress at pause. Check `git -C data/raw/cfr-publish status -sb`
   and `git ls-remote origin refs/heads/codex/cfr-data` before resuming. No remote data ref was visible at the last check.
2. Replace `CFR_REV` in `docs/app-cfr.js` with the verified full data commit. Test raw GitHub delivery,
   browser SHA-256 validation, gzip decoding, large-part segment navigation and U.S. Code links.
3. Validate sample texts against XML. Check omitted graphics, formulas and tables before publication.
   The dates in AMDDATE vary by volume. The reader shows the download date.

## Earlier offline checkpoint

The folder-only review did not fetch external XML or publish data. The title list and links work independently of the bulk build. Part text needs a populated data tree.

1. For an offline import, place `ECFR-title1.xml` in `data/raw/cfr/` and run `python scripts/build_cfr.py 1`. With source access, `python scripts/build_cfr.py --download 1` fetches a missing file. Omit title arguments to process all non-reserved titles. Cached files are reused until replaced.
2. Compare representative parts, unusual part numbers, appendices, dates and tables with the source before publishing. Resolve any rejected title and verify the local desktop and phone views. The importer targets the eCFR division format, not annual CFR volume XML.
3. The existing `python scripts/r2_statutes_sync.py data` sync includes `docs/data/usc/cfr/` alongside the other statute files. Check the complete staged tree before running it. Confirm the part reader and related links after upload.
