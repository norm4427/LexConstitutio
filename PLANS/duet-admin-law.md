# Administrative law: Federal Register and a current eCFR (Duet stream duet/admin-law)

Dec 18, 2026. Storyboard: ADMINISTRATIVE LAW EXPANSION, "lower effort / higher value" items 1 (Federal Register) and 2
(keep eCFR current). Jack's decision 2 (Dec 18): start now, grab what can be grabbed, files can go in the repo and Claude
Code moves them to R2.

## What happened to "grab what can be grabbed"

The Duet cloud session could not reach www.federalregister.gov, www.ecfr.gov or www.govinfo.gov (its network settings
refuse those hosts). No data was downloaded and nothing was committed to a data branch. Everything that needs the
sources is a script for the PC, which has network access and the R2 credentials. This also keeps the repo small (it was
near GitHub's 1 GB limit): the data goes straight to R2 like the CFR text.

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
- A jsdom run of the views with sample data (not committed): president, year, words, EO jump, rules by kind and
  agency, the CFR part status note and rulemaking block, the CFR home status line.

## Not checked

- No real API answers: field names and query parameters follow the published API documentation
  (`conditions[type][]`, `conditions[significant]=1`, `conditions[publication_date][gte|lte]`, `fields[]`,
  eCFR `versions/title-N.json?issue_date[gte]=`, `full/<date>/title-N.xml?part=`). The first PC run will show any
  mismatch; the build stops rather than publishing a short list.
- Headless Chrome at 1200 px and 360 px, light and dark: no browser could be installed in the cloud session.
- Whether federalregister.gov allows the browser request behind "Show the latest documents" (CORS). If it doesn't,
  the button says so and the link still works.

## To run on the PC (Claude Code)

1. `python scripts/build_fedreg.py --no-upload`, check the counts it prints and a few rows in
   `data/raw/fedreg/out/` (EO 14148's relations, a proposed rule's comment date, 40 CFR part 52's rules), then
   `python scripts/build_fedreg.py` (uploads from the cache, no refetch of past years).
2. `python scripts/ecfr_refresh.py` (check only), look at `docs/data/cfr/status.json`, then
   `python scripts/ecfr_refresh.py --update --publish` with `data/raw/cfr/src` extracted. Spot-check an updated part
   against ecfr.gov.
3. `sh scripts/stamp.sh`, `python scripts/fix_text.py`, commit `docs/data/cfr/status.json`.
4. Optional: schedule both weekly (the PC's scheduled jobs), `build_fedreg.py` then `ecfr_refresh.py --update --publish`.

Expected size on R2: presidential documents about 15,000 to 20,000 rows and significant rules a similar number, a few
MB uncompressed in all; nothing large in the repo.

## Left

- Historical annual CFR editions (GovInfo bulk CFR), with their staggered revision dates.
- Storyboard item 3: two-way statute/regulation and case/regulation links, Federal Register amendment citations
  in the CFR text (the "rulemaking" block is a first step).
- Storyboard item 4: version comparison, effective-date filtering and alerts (the dated snapshots kept by
  `ecfr_refresh.py` are the raw material).
- All non-significant rules and notices (hundreds of thousands): left to the live federalregister.gov link.
- The "higher effort" list: state codes and registers, agency adjudications, dockets, guidance, unified search.
