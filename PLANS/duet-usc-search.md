# U.S. Code text search (storyboard: build features, item 2)

Storyboard line: "finish full-text search: core done; left: U.S. Code text search (PC build), article texts only where licensed". This branch does the U.S. Code part. Article full text is out of scope here (the texts are on the PC).

## What it does

The search page gets a new kind of result, **In the U.S. Code**. A query such as `"equal protection"` or `habeas corpus` now also finds the sections of the Code whose heading or text uses the words, with a snippet from the section and a link straight to the subsection that holds them (`#/code/28/2241/a`). It shows in two places:

- **All results**: up to four verified sections, after "In opinion text", with a link to the full tab.
- **The tab** (`#/search?q=...&type=code`): ranked sections, checked a dozen at a time ("Check more sections"), with a Title filter (`42`, `18a`, `28a`). Quoted phrases and NEAR/n work as in opinion text. Terms and connectors (AND, /s ...) stay opinion-only; the tab says so.

## How it works

- `scripts/build_usc_search.py` builds a second index in exactly the opinion index's format (`build_fulltext_index.py`, whose tokenizer it imports): BM25 impacts in 31 levels, impact-ordered lists cut at 2,500 sections, first places per word for same-paragraph proximity, and 3,681 legal phrases as their own terms. Files: `p-<n>.js` (512 word shards, `window.LU_P`), `d-<n>.js` (237 blocks of section rows, `window.LU_D`), and `docs/data/usctext-meta.js` (`USCTEXT_META`, with each title's range of section numbers for the Title filter).
- A section is indexed by its heading (counted twice) and its statutory text, paragraph by paragraph as the Code page shows it. Notes, history and source credits are left out, so a word found only in an amendment note does not bring a section up.
- Prominence: the number of decisions citing the section (`cc.js`, from `build_usc_cites.py`) raises its rank a little, up to 1.4×. Repealed or empty sections get none.
- `docs/app-search-text.js`: `rank()` now takes the index to rank against (the opinions by default, so the opinion search is unchanged). `LexText.code.search/snippets/ensure` are new. Snippets load the section from the same files the Code pages use (the statutes R2 bucket: `usc/text/<title>/<n>.js`, with `titles.js` for the release point), so a shown match is always in the text the reader will see. Each row carries its text file number, so no outline is needed; the outline is the fallback.
- `docs/app-search.js`: the `code` type, its tab, filters and results; `TEXT` groups the two text searches (no counts in the tab, never the best guess).

## Source

The default source is the site's own Code text (`data/raw/uscode/shards`, from `build_uscode.py`: the Law Revision Counsel's release point 119-149, November 23, 2026). On the PC that folder already exists. Away from the PC, `--fetch-site` copies it from the site's R2 mirror (469 MB). This build used that copy, so the index matches the live Code pages section for section.

govinfo's U.S. Code is a fallback (`--download`, then `--source govinfo`). It has no bulk-data collection and no USLM XML for the Code, only one HTML file per title (`/content/pkg/USCODE-<year>-title<N>/html/...`, allowed by robots.txt, no key). Its newest edition is the 2024 Main Edition with Supplement I (laws through January 23, 2026) for titles 1 to 9, and the 2024 edition (laws through January 6, 2025) for the rest: older than the release point. uscode.house.gov is refused from the cloud.

## Checks

- `node tests/usc-search.cjs`: builds a three-section index from a fixture and checks ranking, the subsection link, a quoted phrase, the Title filter, the outline fallback and a repealed section.
- `node scripts/test_opinion_search.mjs` and the other `tests/*.cjs` still pass. A small `--local` opinion index searched the same before and after the `rank()` change.
- Real queries on the full index in Node (60,482 sections, 10 to 110 ms each): `deprivation of rights under color of law` gives 18 U.S.C. § 242, 28 U.S.C. § 1343(a)(3), 42 U.S.C. § 1983; `"equal protection"` gives 42 U.S.C. § 1985(2) first; `summary judgment` gives Fed. R. Civ. P. 56(a); `habeas corpus` in title 28 gives §§ 2244, 2241, 2251, 2253, 2254.
- **Not checked**: the page in a real browser. No browser can be installed in this cloud session (the Playwright and apt downloads are blocked), so the tab, the All results group, light and dark, and 1200 and 360 px widths still need a look on the PC.

## Left

- Upload the index to R2 and look at the page in a browser (PC steps below).
- Rebuild the index after each `build_uscode.py` release point; a stale index still works (a section no longer on the Code pages is left out, and a moved section is found through its outline).
- `--local` writes `docs/data/usctext/`, which is not in `.gitignore` (another open PR edits that file). Add `docs/data/usctext/` there at integration, next to `docs/data/optext/`.

## PC steps

1. Get the index: either take the built files from the `duet/usc-search-data` branch into `data/raw/usctext/` (`git fetch origin duet/usc-search-data` then `git archive origin/duet/usc-search-data data/raw/usctext | tar -x`), or rebuild: `python scripts/build_usc_search.py` (about 2 minutes, 1.5 GB of memory; it reads `data/raw/uscode/shards` and `docs/data/usc/cc.js`). A rebuild also rewrites `docs/data/usctext-meta.js`; commit that.
2. Upload: `python scripts/build_usc_search.py --upload` (gzips into `data/raw/gzop/usctext`, then rclone to `r2:opinions/search/usctext/`, served at `https://pub-1a29c085044d424eaa4447295d90ce8e.r2.dev/search/usctext/`, the meta's `base`).
3. Check in a browser: search `habeas corpus`, then the "In the U.S. Code" tab, at 1200 and 360 px, light and dark.
4. Merge after the upload, so the tab never points at missing files. Then delete the `duet/usc-search-data` branch.
