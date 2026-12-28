# State court rules from Montana through Wyoming

## Dec 23, 2026 · Wisconsin appellate procedure

The Wisconsin Rules of Appellate Procedure are promulgated by the Supreme Court of Wisconsin and published
by the Legislative Reference Bureau inside the Wisconsin Statutes as [chapter 809](https://docs.legis.wisconsin.gov/statutes/statutes/809)
("RULES OF APPELLATE PROCEDURE"). The official text tags each court-promulgated section "Rule (...)"; the
[chapter 809 PDF](https://docs.legis.wisconsin.gov/document/statutes/809.pdf) yields 43 such rules. The five
sections the Legislature added (809.103, .104, .105, .107, .108) carry no "Rule" tag and are left out.

I did not find a separate court-hosted consolidated rules document: wicourts.gov (no robots.txt, HTTP 404)
has a Rules section, but its "Current rules" lists the Supreme Court Rules (attorney and judicial conduct)
and points to the Statutes for the procedure rules; its own PDFs are rule petitions and orders, not the full
current text. The civil (chs. 801-847), criminal (chs. 967-980) and evidence (chs. 901-911) rules are also
only in the Statutes, but there each chapter mixes court rules with legislative sections and no in-text tag
separates them, so only appellate procedure is built here. All four sets are already readable as statutes at
`#/code/wi`.

Reuse follows the government edicts doctrine ([Compendium s. 313.6(C)(2)](https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf#page=37)).
`docs.legis.wisconsin.gov` [robots.txt](https://docs.legis.wisconsin.gov/robots.txt) (read Dec 23, 2026)
disallows only /frame, /scroll/, /feed/, /doc/feed/, /breadcrumbs/, /preferences, /search and one LRB report;
the document path is allowed. No terms page forbids reuse of the statute text. Only the 9-point rule text and
subsection labels are copied; the Bureau's 7-point History, Notes, Comments and case annotations and the
subchapter headings are excluded. One request, a generic nameless user agent. The snapshot is the published
2023-24 edition certified December 4, 2026; recheck the source and the pinned PDF before refreshing.

Run `python scripts/fetch_rules_wi.py` (needs PyMuPDF), then the common builder, then
`python -m unittest tests.test_rules_wi`.

## Dec 23, 2026 · Washington civil, criminal, evidence and appellate

The [Washington State Court Rules index](https://www.courts.wa.gov/court_rules/) links the adopted rules, one PDF per rule under `/court_rules/pdf/`. Imported: Superior Court Civil Rules (CR, 96), Superior Court Criminal Rules (CrR, 65), Evidence (ER, 67) and Rules of Appellate Procedure (RAP, 150) — 378 rules. Reserved, rescinded, repealed and expired entries keep their status marker (e.g. `[RESERVED]`). The RAP appendix of 30 court forms (`APP_RAP_FORM*.pdf`) is excluded; so is CrR 3.1's separate Standards for Indigent Defense being kept as its own entry (`3.1 Stds`), as the court lists it.

robots.txt (read Dec 23, 2026) sets only a few `Disallow` paths (`/_mm/`, `/content/Briefs/`, `/publicftp/`, etc.); `/court_rules/` is allowed. The site's [Privacy & Disclaimer Notice](https://www.courts.wa.gov/?fa=home.notice) covers accuracy, liability and privacy and claims no copyright over the rule text; the footer is "© Washington State Administrative Office of the Courts." Only the promulgated rule text and heading are imported under the government edicts doctrine; the trailing `[Adopted…/Amended…]` history and any Comment or References block are dropped. Requests used a generic user agent, one every two seconds.

In review, every import was compared with its court PDF. Sixteen cross-references that wrap in the PDF, such as "subsections (b)(4) and (5)", had been split into a new paragraph; the fetcher now joins them.

Run `python scripts/fetch_rules_z_wa.py` (needs PyMuPDF) before the common build, then `python -m unittest tests.test_rules_wa`. A combined SHA-256 pins the four list pages and every rule PDF; recheck the index and PDFs before changing the pin.

## Dec 23, 2026 · Virginia (blocked, link only)

Reviewed by Kiro for KIRO TASKS item 1. No rule text was collected. Virginia stays link-only, with the directory entry already in `data/rules-z-links.json`.

The Supreme Court of Virginia hosts the complete, currently effective adopted rule text as one court PDF, [rulesofcourt.pdf](https://www.vacourts.gov/static/courts/scv/rulesofcourt.pdf), linked from its [Rules page](https://www.vacourts.gov/courts/scv/rules); that page also posts individual amendment orders and tracked-change versions one rule at a time. The court's [robots.txt](https://www.vacourts.gov/robots.txt) (read Dec 23, 2026) is a standard Drupal file that bars only `/admin/`, `/search/`, `/user/` and similar paths, not `/static/` or `/courts/`. Kiro's web reader opened these pages, but its Python request, sent with Python's default user agent, got HTTP 403, for robots.txt as well. Kiro treated that as a stop and did not retry with another agent. The rule text itself was not downloaded.

Other official host checked: the General Assembly's [law.lis.virginia.gov](https://law.lis.virginia.gov/) allows generic agents (robots.txt Crawl-delay 10, only GPTBot blocked), and the court page says the rules appear as Volume 11 of the Code of Virginia. But the Law Portal lists no Rules-of-Court collection (only Code, Administrative Code, Constitution, Charters, Authorities, Compacts and Uncodified Acts), and its footer reads "© Copyright Commonwealth of Virginia. All rights reserved," with no reuse carve-out. Under the project's rules, unclear reuse terms mean stop.

No adapter, test or state-materials file is added for Virginia in this run. Revisit if the court host starts allowing automated requests.

## Dec 23, 2026 · New York (blocked, link only)

Reviewed by Kiro for KIRO TASKS item 1, corrected in Claude Code's review. No rule text was collected. New York stays link-only, with the directory entry already in `data/rules-z-links.json`.

The Unified Court System publishes the statewide court rules at nycourts.gov, which returns HTTP 403 to automated requests, robots.txt included. Under the project's rules a 403 means stop: don't request other pages there. Civil and criminal procedure are statutes in New York (the CPLR and the Criminal Procedure Law), not court rules.

Other routes checked:

- Title 22 of the NYCRR also holds court rules, but the Department of State's official online edition is on Thomson Reuters' site (govt.westlaw.com/nycrr), already marked link-only in `ops/state-admin-codes.csv` because of the vendor's terms.
- The State Senate's Open Legislation API has a `RULES` law type, but it holds only the [Assembly Rules and Senate Rules](https://www.nysenate.gov/legislation/laws/RULES), the legislature's own house rules. It is not a source for court rules, so the API key would not help. Its `COURT_ACTS` type holds statutes such as the Family Court Act.

Revisit if nycourts.gov starts allowing automated requests.

## Dec 23, 2026 · Pennsylvania (blocked, link only)

Reviewed by Kiro for KIRO TASKS item 1. No rule text was collected. Pennsylvania stays link-only.

The Unified Judicial System site [pacourts.us](https://www.pacourts.us/) has no robots.txt (HTTP 404), but its [rules-committees pages](https://www.pacourts.us/courts/supreme-court/committees/rules-committees) do not host the consolidated adopted rule text. The committee pages (Civil, Criminal, Appellate, Evidence) describe each committee and post proposals plus the orders and rule text for individual amendments, not the full current rules. The court's ["Researching the Rules"](https://www.pacourts.us/Storage/media/pdfs/20210219/153616-researchingtherules-003480.pdf) document says the rules are compiled in the Pennsylvania Code.

The official, complete adopted text of the Pennsylvania Rules of Civil Procedure (Title 231 Pa. Code), Criminal Procedure (Title 234), Appellate Procedure (Title 210) and Evidence (Title 225) is published only in the Pennsylvania Code at [pacodeandbulletin.gov](https://www.pacodeandbulletin.gov/). Its [robots.txt](https://www.pacodeandbulletin.gov/robots.txt) (read Dec 23, 2026) sets `User-agent: *` to `Disallow: /`: a full ban on generic automated agents (it also names and blocks GPTBot, ChatGPT-User, Amazonbot and others). Under the project's rules a robots ban means stop for the state; the block was not worked around.

No rule text could be collected from an official source that permits automated access. Pennsylvania remains the directory link already in `data/rules-z-links.json` (the rules-committees page). No adapter, test or state-materials file is added for PA in this run. Revisit if the Supreme Court of Pennsylvania later posts a court-hosted consolidated rules PDF, or if an official source's robots policy changes.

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

North Dakota and North Carolina blocked direct automated access in this check. Oklahoma excludes automated collection via robots. Pennsylvania's official rule text lives only in the Pennsylvania Code (pacodeandbulletin.gov), which bans generic automated agents in robots.txt, so it stays link-only (Dec 23, 2026 note above). New York's court site (nycourts.gov) returns 403 to automated requests, so it stays link-only (Dec 23, 2026 note above). Virginia stays link-only (Dec 23, 2026 note above). Washington's civil, criminal, evidence and appellate rules are imported (Dec 23, 2026 note above). Wisconsin's appellate rules are imported (Dec 23, 2026 note above). Utah's and Montana's rules are imported (PLANS/rules-ut.md, PLANS/rules-mt.md). Nevada's are on hold and Oregon's sit behind a login (PLANS/kiro-court-rules-survey.md, PLANS/rules-or.md). South Carolina, South Dakota, Tennessee and Vermont still need separate permission and extraction reviews; Nebraska stays link-only.
