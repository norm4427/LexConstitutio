# State court rules from Montana through Wyoming

## Dec 23, 2026 · New York (blocked; no usable source from this environment)

New York court rules stay link-only. `data/rules-z-links.json` keeps the directory entry
`https://www.nycourts.gov/rules/trialcourts`. Nothing was downloaded or extracted. Checked by Kiro (item 1).

New York court rules of statewide application (the Uniform Rules for the Trial Courts, the Rules of the
Chief Judge and Chief Administrator of the Courts, the Rules of the Appellate Divisions and the Court of
Appeals, and the courts' Guide to New York Evidence) are promulgated and published by the Unified Court
System. There is no conventional "Rules of Civil/Criminal Procedure" collection: civil practice is the
CPLR and criminal practice the CPL, both statutes already in the New York code reader (`#/code/ny`), not
court rules.

Hosts checked, each with a generic user agent and requests spaced several seconds apart:

- Unified Court System, `https://www.nycourts.gov/` (the official promulgator and publisher of all New York
  court rules). Site-wide bot protection returns **HTTP 403** on every request, including the homepage,
  `https://www.nycourts.gov/robots.txt` (so the robots policy itself cannot be read),
  `https://www.nycourts.gov/rules/`, `https://www.nycourts.gov/rules/trialcourts/202.shtml`,
  `https://www.nycourts.gov/rules/chiefadmin/index.shtml` and
  `https://www.nycourts.gov/rules/evidence/index.shtml`. Confirmed 403 on repeated, spaced checks. Stopped;
  not worked around. (The `https://www.nycourts.gov/reporter/` Law Reporting Bureau subsystem does answer
  `robots.txt` with 200, but that section is the case-law reporter, not court rules, and its rules paths are
  outside it; the 403 on the rules paths stands.)
- New York Department of State, NYCRR (Title 22 holds the court rules). `https://dos.ny.gov/robots.txt`
  answers 200 and is permissive, but `https://dos.ny.gov/new-york-codes-rules-and-regulations-nycrr` and
  `https://dos.ny.gov/nycrr` return 404: the official online NYCRR is delivered through a Thomson Reuters /
  Westlaw platform (`govt.westlaw.com`) with proprietary terms, so it is not a free-to-reuse official source.
- New York State Senate Open Legislation API, `https://legislation.nysenate.gov/` (robots.txt is
  `User-agent: * / Allow: /`; reusable New York legislative data). Its catalog includes a `RULES` law type and
  `COURT_ACTS`, reachable through `scripts/fetch_newyork_code.py --all`. The `laws` and `laws/<id>` endpoints
  require `NYSENATE_API_KEY`, which is absent from this checkout, so they return **HTTP 401**. This is the one
  plausible reusable route, but it needs the owner's key and a check of exactly which court rules the `RULES`
  law type contains (it is unlikely to hold the Uniform Trial Court Rules, which are regulatory, not statutory).

Outcome: no reusable, robots-permitted official source for the New York court rules could be reached from this
environment. The owner can revisit this with the `NYSENATE_API_KEY` to see whether Open Legislation's `RULES`
law type carries any adopted court rules; the Unified Court System site remains off limits while it returns 403.

## Dec 21, 2026 · Wyoming civil and criminal procedure

The [civil rules index](https://www.wyocourts.gov/court-rules/wyoming-rules-of-civil-procedure/) and [court PDF](https://www.wyocourts.gov/app/uploads/2025/01/WY-Rules-of-Civ.-Procedure-Eff.-9-21-26.pdf?v=1786719300) yield 97 rules, excluding repealed Rule 3.1. The reader uses the September 21, 2026 versions of Rules 4 and 41. For Rule 3.2 the index lists March 20, but the [signed order](https://www.wyocourts.gov/app/uploads/2026/01/Order-Amending-Rule-3.2-of-the-Wyoming-Rules-of-Civil-Procedure-effective-March-30-2026.pdf) and compilation give March 30, 2026.

The [criminal rules index](https://www.wyocourts.gov/court-rules/wyoming-rules-of-criminal-procedure/) and [court PDF](https://www.wyocourts.gov/app/uploads/2026/06/Wyo-Rules-of-Criminal-Procedure-eff-9.22.26.pdf?v=1796399130) yield 75 rules, including Rules 3 and 3.1 as amended September 14, 2026. The separate September 22 bail schedule and forms are outside this collection. Deleted, abrogated, reserved and renumbered entries 7, 19, 22, 27, 37, 40 and 46.5 are excluded.

The government edicts rationale below applies to the adopted text. The court pages showed no separate reuse restriction and the PDF paths passed robots checks. Only the 10-point rule text and headings are imported, omitting smaller history, annotations and running labels. Snapshot dates reflect review. Check original formatting and recheck both amendment pages before refreshing the pinned files. Run `python scripts/fetch_rules_z_wy_procedure.py`, the common build, then `python -m unittest discover -s tests -p test_rules_wy.py`.

## Dec 21, 2026 · Wyoming appellate procedure

The [court amendment index](https://www.wyocourts.gov/court-rules/wyoming-rules-of-appellate-procedure/) and [official compilation](https://www.wyocourts.gov/app/uploads/2025/01/WRAP-eff-Dec-1.pdf?v=1778425080) support 110 rules. Use the January 19, 2026 versions of 3.02 and 3.09. Rules 10.07 and 11.07 were repealed, and 22–26 are reserved. The court excludes the appendices from the adopted rules on page 103.

Reuse follows the [government edicts doctrine](https://www.supremecourt.gov/opinions/19pdf/18-1150_7m58.pdf). The public court page showed no separate copying restriction for adopted text. The PDF path passed the robots check. Only promulgated text is included. The adapter omits the smaller editorial annotations and histories, running heads, and appendices. The inch marks in 1.01 were checked visually against page 5. Dates indicate the snapshot review.

Run `python scripts/fetch_rules_z_wy_appellate.py` before the common build, then `python -m unittest discover -s tests -p test_rules_wy.py`. Recheck amendment orders and the PDF before updating its pin.

## Dec 21, 2026 · Wyoming evidence

The [Wyoming Judicial Branch](https://www.wyocourts.gov/court-rules/wyoming-rules-of-evidence/) lists an August 1, 2019 amendment to rules 701–705, 803 and 902. The [court PDF](https://www.wyocourts.gov/app/uploads/2025/01/WYOMING-RULES-OF-EVIDENCE-1.pdf) prints both versions. The reader keeps the later text of those seven and includes 64 rules in all. Dates record snapshot review, not individual effective dates.

Reuse review follows the government edicts basis below. The court's rule page displayed no separate restriction on copying promulgated text. The public PDF path is outside the protected paths in robots.txt. The adapter selects bold 10-point headings and 9-point rule text, excluding the 8-point contents and editorial notes, running heads and amendment history. It checks the PDF hash, both lists of revised numbers and the full rule sequence. Text and page boundaries were spot-checked. Check the original for formatting.

Run `python scripts/fetch_rules_z_wy.py` with PyMuPDF and Beautiful Soup, then the common builder below and `python -m unittest discover -s tests -p test_rules_wy.py`. Recheck the source and amendments before changing the pinned edition.

## Dec 20, 2026 · Texas and California

[Texas Judicial Branch editions](https://www.txcourts.gov/rules-forms/rules-standards/) now include civil procedure (October 1, 2026, 636 entries) and appellate procedure (February 6, 2026, 81 entries). The existing 75 evidence entries are unchanged. The Texas criminal procedure code remains separate.

Run `python scripts/fetch_rules_tx.py` before rebuilding state materials. The adapter uses PyMuPDF, verifies both PDF hashes, and links to the original pages. It skips contents, appellate appendices, separate commentary and bracketed repeal lists. Standalone repeal or abolition headings remain marked. Justice court rules 500 through 510 use their numbered subdivisions. The appellate text resumes after embedded notes. PDF layout can differ from the original.

Run `python -m unittest discover -s tests -p test_texas_rules.py` to check source links, boundaries and post-comment subdivisions. The Dec 18 table below describes the previous snapshot.

## Dec 18, 2026 snapshot

The local import contains 904 rule entries in 13 collections. Counts include labeled reserved and abrogated entries and the appellate definitions in West Virginia. The snapshot date records retrieval. Follow each document's link for the original, formatting and later amendments.

| Judiciary | Civil | Criminal | Appellate | Evidence | Review |
| --- | ---: | ---: | ---: | ---: | --- |
| [Ohio](https://www.supremecourt.ohio.gov/laws-rules/ohio-rules-of-court/) | 124 | 69 | 37 | 64 | Rules linked by the Supreme Court. Excluded staff notes and appendices of forms. The site footer reserves rights. No restriction specific to republication of the promulgated rules appeared on the source page. |
| [Rhode Island](https://www.courts.ri.gov/Legal-Resources/Pages/court-rules.aspx) | 85 | 67 | 41 | 67 | Superior Court civil and criminal rules and evidence from February 2024. Supreme Court Article I revised February 17, 2026. Omitted 1995 discovery commentary, repeal range and forms. The rule indexes displayed no restriction on reuse of enacted text. |
| [Texas](https://www.txcourts.gov/rules-forms/rules-standards/) | — | — | — | 75 | Evidence rules effective July 2, 2026. Reviewed [site policies](https://www.txcourts.gov/site-policies/) and privacy/security policy. Excluded commentary. Civil and appellate PDFs still need segmentation. Criminal procedure is a separate code. |
| [West Virginia](https://www.courtswv.gov/legal-community/court-rules) | 96 | 69 | 46 | 64 | [Terms](https://www.courtswv.gov/terms-use) identify online rules as unofficial copies and recommend verification against print. No restriction on reuse of rule text identified. Removed evidence comments, preserved the two appellate tables as text. |

The reuse review covers the courts' operative government edicts under the [U.S. Copyright Office Compendium, chapter 300](https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf#page=37). It excludes site design, commercial annotations, commentary and separate forms. Where there is no dedicated policy link, the source index serves as the review URL. No separate publication licence is claimed. All four sites allowed retrieval of these paths under their robots policies during review.

## Rebuild and checks

Run these from the repository root with Beautiful Soup and PyMuPDF available. The adapters reuse files in `data/raw/rules-z/` and stage one collection per JSON file in `data/raw/state-materials/`. Review new sources, edition labels, the snapshot constant and expected counts before refreshing. Run the shared builder with all reviewed batches present.

```
python scripts/fetch_rules_z_wv.py
python scripts/fetch_rules_z_pdf.py
python scripts/fetch_rules_z_ri.py
python scripts/build_state_materials.py
```

Checked counts, duplicated identifiers, section boundaries, multiline titles, PDF page links, nonstandard HTML headings and residual comments. PDF line breaks are retained. This is a sample and structure review, not a line-by-line legal verification. The reader should continue to show the original source and date.

## Remaining coverage

`data/rules-z-links.json` lists 22 judiciary resources. Some are narrower than a full rule collection, including the New York trial rules, Pennsylvania rules committees, South Dakota hearings and Vermont promulgation pages. Tennessee may require browser validation. New Hampshire, New Jersey and New Mexico need verified directory links. No local text was taken from blocked sites.

North Dakota and North Carolina blocked direct automated access in this check. Oklahoma excludes automated collection via robots. New York's Unified Court System site (nycourts.gov) returns 403 site-wide to automated requests (reviewed Dec 23, 2026; see the New York note above), so it stays link-only. Montana, Nebraska, Nevada, Oregon, Pennsylvania, South Carolina, South Dakota, Tennessee, Utah, Vermont, Virginia, Washington and Wisconsin still need separate permission and extraction reviews.
