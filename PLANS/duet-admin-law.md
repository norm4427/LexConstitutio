# Administrative law: Federal Register and a current eCFR (Duet stream duet/admin-law)

Dec 18, 2026. Storyboard: ADMINISTRATIVE LAW EXPANSION, "lower effort / higher value" items 1 (Federal Register) and 2
(keep eCFR current). Jack's decision 2 (Dec 18): start now, grab what can be grabbed, files can go in the repo and Claude
Code moves them to R2.

## What was gathered

First pass (19:45 UTC): the cloud session could not reach www.federalregister.gov, www.ecfr.gov or www.govinfo.gov,
so the PR had code only. Jack then allowed those hosts (19:55 UTC) and the downloads ran from the cloud:

- Federal Register, 1994 to Dec 18, 2026: 8,633 presidential documents (1,555 executive orders, EO 12890 to 14444),
  9,534 significant final rules and 9,247 significant proposed rules, naming parts in 46 CFR titles. 113 output files,
  12 MB uncompressed (about 2.2 MB compressed), on the orphan branch `duet/admin-law-data` at
  `data/raw/fedreg/out/`. Not on R2 yet: this session has no R2 access (the r2.dev bucket is also refused), so the
  Federal Register tab shows its "not published yet" note until Claude Code uploads it. The API cache (23 MB) was not
  committed; the build refetches it in about 35 seconds.
  The Federal Register marks only 4 rules significant in 1994 (the flag starts that year), so 1994's rule list is thin.
- eCFR check: `docs/data/cfr/status.json` (committed). The eCFR is current to Dec 16, 2026; 23 parts in 6 titles
  (12, 17, 33, 40, 41, 46) show amendments after the reader's text. The baseline is an assumption: the published
  `titles.js` on R2 could not be read, so the check used `--baseline 2026-12-15`, one day before the eCFR's date
  when the text was built (codex/cfr-data, Dec 18 04:13 UTC). An early baseline can flag a part that is in fact
  current; it can't hide a change. Claude Code can rerun the check without `--baseline` to use the real date.
  The 23 parts were not downloaded (`--update` needs `data/raw/cfr/src` from the CFR data branch and publishing needs
  R2), so the reader keeps its text and shows the "amended after" note on those parts.

## Built

- `scripts/build_fedreg.py`: the Federal Register API, 1994 to today.
  - Presidential documents (executive orders, proclamations, memoranda, notices, determinations, other). The Federal
    Register's disposition notes ("Revokes: EO 13767 ...; Revoked by: EO 14148 ...") become links between executive
    orders, made two-way when only one side states them.
  - Significant rules: final (RULE) and proposed (PRORULE) documents the Federal Register marks significant under
    EO 12866, with agencies, CFR parts, effective date, comment deadline, citation and RIN.
  - Queries go by year and split by date range when a query passes 1,900 results; a short answer stops the build.
    API answers are cached in `data/raw/fedreg/api/` (past years kept, last two years fetched again).
  - Output `data/raw/fedreg/out/` -> R2 `statutes/fedreg/`: `index.js`, `pres/<year>.js`, `rules/<year>.js`,
    `cfr/<title>.js` (significant rules by CFR part).
- `scripts/ecfr_refresh.py`: keeps the CFR reader current.
  - Check (default): eCFR `titles.json` plus each title's `versions` log since the reader's text date -> the parts
    amended since -> `docs/data/cfr/status.json` (small, committed).
  - `--update`: downloads those parts' current XML from the versioner (`full/<date>/title-N.xml?part=P`), parses them
    with `build_cfr.blocks` (the same reading as the snapshot) into `data/raw/cfr/src/N/P.json.gz`. Dated snapshots:
    the XML is kept in `data/raw/cfr/updates/<date>/`, the replaced text in `data/raw/cfr/history/<old date>/`.
    A part the eCFR no longer has (404) becomes empty and shows as reserved. The title's cached structure is dropped so
    publish refetches headings.
  - `--publish`: runs `publish_cfr_r2.py` and marks the titles current in `status.json`.
  - First run: the baseline is the `ed` date in the published `titles.js` on R2, or `--baseline YYYY-MM-DD`.
- `docs/app-fedreg.js` (`#/code/fedreg`, new "Federal Register" tab under Statutes, footer link):
  - Presidential documents: by president, year, kind and title words; "go to an executive order" (`?eo=14148`)
    jumps to the year and highlights it; relation chips link to the other order; an order revoked or superseded is
    marked "No longer in force as a whole".
  - Significant rules (`#/code/fedreg/rules`): by year, final or proposed, agency and title words. A proposed rule
    is labelled "Proposed rule: not law" with its comment deadline; a final rule shows its effective date, or
    "Takes effect ..." when that is in the future. CFR parts link to the reader.
  - Before the data is uploaded, the page says so and links to federalregister.gov.
- `docs/app-cfr.js`: part pages show "The eCFR shows this part amended on ..., after the text below was taken" from
  `status.json`, and a "Rulemaking in the Federal Register" block: significant rules naming the part, a button that
  asks the Federal Register API for the latest documents for the part (only on click; falls back to a link if the
  browser can't reach it), and a link to the Federal Register search for the part. The CFR home page and credit line
  say when the text was last checked against the eCFR.
- `docs/styles-code.css`: `.fr-*` styles. `docs/app-code.js`: route and tab (the State codes tab no longer lights
  up on `#/code/fedreg`).

## Checked

- `python -m unittest discover -s tests -p "test_fedreg.py"`: 9 tests with made-up API answers (relation parsing,
  range splitting, short-answer error, build output, two-way relations, eCFR change check, part XML parsing,
  update with history and snapshots, removed parts).
- `python -m unittest discover -s tests -p "test_cfr.py"` still passes.
- `node tests/fedreg.cjs`: rows, relation links, proposed/final labels, effective and comment dates, escaping.
- A jsdom run of the Federal Register views with the real data (not committed): EO 13985 shows "Revoked by EO 14148"
  first and the "no longer in force" mark; EO 14148 lists the orders it revokes; EO 12898 shows its amendments and
  revocation; Obama's executive orders (294 for 2009 to 2017); 11 2020 documents mentioning coronavirus; 2026 rules
  (204 final, 159 proposed); 2024 proposed rules labelled "not law".
- A jsdom run of the views with sample data (not committed): president, year, words, EO jump, rules by kind and
  agency, the CFR part status note and rulemaking block, the CFR home status line.

## Not checked

- The eCFR `--update` path (part XML download and rebuild) has only been run on made-up XML.
- Headless Chrome at 1200 px and 360 px, light and dark: no browser could be installed in the cloud session.
- Whether federalregister.gov allows the browser request behind "Show the latest documents" (CORS). If it doesn't,
  the button says so and the link still works.

## To run on the PC (Claude Code)

1. `python scripts/build_fedreg.py` (fetches about 35 seconds of API pages, builds and uploads to r2:statutes/fedreg/).
   Or upload the files on `duet/admin-law-data` as they are. Then delete that branch.
2. `python scripts/ecfr_refresh.py` (check only; uses the real `ed` date from R2 if `status.json` is removed first),
   then `python scripts/ecfr_refresh.py --update --publish` with `data/raw/cfr/src` extracted. Spot-check an updated
   part against ecfr.gov.
3. `sh scripts/stamp.sh`, `python scripts/fix_text.py`, commit `docs/data/cfr/status.json`.
4. Optional: schedule both weekly (the PC's scheduled jobs), `build_fedreg.py` then `ecfr_refresh.py --update --publish`.

Size on R2: 113 files, 12 MB uncompressed, about 2.2 MB gzip-encoded.

## Left

- Historical annual CFR editions (GovInfo bulk CFR), with their staggered revision dates.
- Storyboard item 3: two-way statute/regulation and case/regulation links, Federal Register amendment citations
  in the CFR text (the "rulemaking" block is a first step).
- Storyboard item 4: version comparison, effective-date filtering and alerts (the dated snapshots kept by
  `ecfr_refresh.py` are the raw material).
- All non-significant rules and notices (hundreds of thousands): left to the live federalregister.gov link.
- The "higher effort" list: state codes and registers, agency adjudications, dockets, guidance, unified search.
