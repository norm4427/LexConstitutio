# Federal agency decisions: GAO decisions first (Duet stream duet/agency-decisions)

Dec 20, 2026. Storyboard: ADMINISTRATIVE LAW EXPANSION, "Higher effort" item 2 (federal administrative adjudications:
NLRB, SEC, FTC, BIA/EOIR, HHS DAB, FCC, MSPB, EPA EAB, FLRA, OSHRC, SSA rulings, PTAB, GAO bid protests). Jack's go-ahead:
Dec 20, 01:56 UTC.

## What the cloud session could reach

Only GovInfo. Every agency's own site (nlrb.gov, sec.gov, ftc.gov, justice.gov, hhs.gov, fcc.gov, mspb.gov, epa.gov,
flra.gov, oshrc.gov, ssa.gov, uspto.gov, gao.gov) is outside the session's allowed hosts. GovInfo has no bulk collection of
agency adjudications, but two of its collections hold GAO decisions:

- **GAOREPORTS**: 3,961 Comptroller General decisions (packages with B-numbers), released 1995 to 2008 (a handful dated
  1989 to 1994). Each has a MODS record (title, date, digest) and the decision's text as plain HTML; 31 early ones are PDF
  only. GovInfo has about 250 a year after 1996: a selection of GAO's output, not all of it.
- **GOVPUB**: scans of 19 printed volumes of *Decisions of the Comptroller General* (SuDocs GA 1.5), volumes 1 to 35
  (1921 to 1956), with gaps.

GAO's works are U.S. government works (public domain). Some decisions were issued under a GAO protective order; GovInfo
has the redacted public version, and the page marks those.

## Built

- `scripts/build_agency_decisions.py`: GovInfo sitemaps -> MODS records -> decision text, cached in `data/raw/agency/`
  (a decision never changes, so it is fetched once). For each decision:
  - B-numbers (docket), party ("Matter of"), date, digest;
  - kind: bid protest, request for reconsideration, appropriations law, pay/travel/other claims, other;
  - outcome, only from GAO's own words ("We deny the protest", "The protest is sustained", "sustained in part and denied
    in part", "We recommend that the agency reimburse ... its protest costs"); blank when the text doesn't say it plainly;
  - contracting agencies, from the counsel lines ("..., Department of the Army, for the agency.");
  - other GAO decisions it cites that are in the set (by B-number), FAR sections it cites ("FAR sec. 15.404-1"), and its
    Comp. Gen. citations (linked to a printed volume's scan when GovInfo has that volume);
  - whether GovInfo has the redacted version and whether it serves text or only the PDF.
  - Output `data/raw/agency/out/` -> R2 `statutes/agency/`: `index.js`, `gao/<year>.js`, `gao/bnum.js`
    (B-number -> year and package, so any page can link a GAO citation later). 20 files, 3.0 MB uncompressed.
  - A link-only directory of the 13 agencies in the storyboard's list: what each decides, its official decisions page,
    and the host a future build needs.
- `docs/app-agency.js` (`#/code/agency`, new "Agency decisions" tab under Statutes, header menu and footer links):
  - GAO decisions by year, kind, outcome, agency and words (party or digest); "go to a B-number" jumps to the decision
    and highlights it. Each row: B-numbers, party (opens GovInfo's text), outcome chip, date, kind, agencies, digest
    (long ones fold), redacted mark, PDF link, and chips for the GAO decisions it cites (jump within the list), FAR
    sections (open 48 CFR in the site's reader, with a note that the reader shows today's text) and Comp. Gen. volumes.
  - "What this collection covers": a selection, not complete; precedential status not marked by GovInfo (Comp. Gen.
    citations point to GAO's published precedent); later review (Court of Federal Claims, agency declining GAO's
    recommendation) not tracked. These are the storyboard's "distinguish selected published decisions from complete
    coverage" and "subsequent review" fields, stated as limits because the source doesn't carry them.
  - `#/code/agency/all`: the agency directory, each marked "Link only" except GAO.
- `docs/app-code.js`: route and tab (the State codes tab no longer lights up on `#/code/agency` or `#/code/materials`).
  `docs/styles-code.css`: `.ag-*` styles. `docs/index.html`: menu and footer links.

## Checked

- `python -m unittest discover -s tests -p "test_agency_decisions.py"`: 6 tests with made-up GovInfo records (MODS
  fields, outcomes in each wording, kinds, counsel-line agencies, FAR and Comp. Gen. citations, PDF-only packages,
  output files).
- `node tests/agency.cjs`: rows, outcome chips, links, escaping, directory.
- Counts from the real data: 3,310 bid protests (2,533 denied, 464 sustained, 157 dismissed, 91 mixed, 49 costs
  decisions, 16 with no plain outcome), 106 reconsiderations, 231 appropriations-law decisions, 240 claims, 74 other.
  2,728 decisions cite another decision in the set; 570 cite FAR sections; 1,024 are redacted versions.
- Outcomes spot-checked by hand against 16 random decisions' own text: all 16 matched (one "dismissed" decision also
  mentions an earlier sustained protest; the script read the right sentence).
- A jsdom run of the page with the real data (not committed): default year 2008 (158 decisions), filters (86 Army
  protests sustained; 13 appropriations decisions mentioning the Antideficiency Act), B-number jump with highlight,
  a missing B-number message, the directory (13 agencies), 1996 with 652 decisions, paging and 19 volumes.

## Not checked

- Headless Chrome at 1200 px and 360 px, light and dark: no browser in the cloud session.
- Agency names come from counsel lines; 266 protests name no agency the patterns know (the row then shows none).
- The 1989 to 1994 packages (6) are older decisions GovInfo filed under those years; they show under their own dates.

## To run on the PC (Claude Code)

1. Upload the files on `duet/agency-decisions-data` (`data/raw/agency/out/`) to `r2:statutes/agency/`, gzip-encoded like
   the Federal Register files, or run `python scripts/build_agency_decisions.py` (fetches about 8,000 GovInfo files,
   about 10 minutes, then uploads). Then delete the data branch.
2. Merge, `sh scripts/stamp.sh`, `python scripts/fix_text.py`, and check `#/code/agency` at desktop and phone width.

## Hosts needed for the other agencies

Add to the cloud session's allowed hosts (or run on the PC), in the storyboard's order:
`www.nlrb.gov` and `apps.nlrb.gov` (NLRB), `www.sec.gov` (SEC; asks automated clients to name a contact in the
User-Agent, which needs Jack's choice of contact), `www.ftc.gov` (FTC), `www.justice.gov` (BIA/EOIR; has refused
automated access before, per the skill), `www.hhs.gov` (HHS DAB), `www.fcc.gov` and `docs.fcc.gov` (FCC EDOCS),
`www.mspb.gov` (MSPB), `yosemite.epa.gov` (EPA EAB), `www.flra.gov` (FLRA), `www.oshrc.gov` (OSHRC), `www.ssa.gov`
(SSA rulings), `www.uspto.gov` plus `developer.uspto.gov` or `data.uspto.gov` (PTAB API), and `www.gao.gov` (GAO's
decisions since 2008).

## Left

- Every agency but GAO (hosts above), each with the storyboard's fields: docket, date, decision type, precedential
  status and subsequent review.
- GAO since 2008, from gao.gov.
- Show on the CFR reader's FAR part pages (48 CFR) the GAO decisions that cite each section (the data has it).
- Court review: match GAO decisions to Court of Federal Claims and Federal Circuit opinions on CourtListener.
