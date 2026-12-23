# State court rules from Alabama through Missouri

## Dec 23, 2026 · Georgia Court of Appeals (appellate)

Reviewed by Kiro for KIRO TASKS item 1. The Court of Appeals of Georgia posts its adopted rules (effective March 26, 2026) as per-rule HTML pages at [www.gaappeals.gov](https://www.gaappeals.gov/court-rules/); the [robots.txt](https://www.gaappeals.gov/robots.txt) (read Dec 23, 2026) disallows only `/wp-admin/`, so those pages are open to automated access, and the [privacy statement](https://www.gaappeals.gov/privacy-policy/) sets no reuse restriction. `scripts/fetch_rules_a_ga.py` reads the 22 pages (Rules 1-46, Rules 15 and 22 reserved; one request per 1.5 s, generic agent) into the `ga` appellate collection: 49 entries including the court's numbered sub-rules 33.1-33.3. Only the promulgated rule text and headings are copied under the [government edicts doctrine](https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf#page=37); navigation, the Spanish summary, the effective-date note and section headers are left out. A combined SHA-256 over the cached pages pins the snapshot. Run the fetcher, then `python scripts/build_state_materials.py`, then `python -m unittest tests.test_rules_ga`.

The Supreme Court of Georgia's rules were not collected: its complete-rules PDF lives only under the robots-blocked `/wp-content/uploads/` path on gasupreme.gov (robots.txt disallows that path for all agents), so the Supreme Court Rules stay out. Georgia's civil and criminal procedure and evidence law are in the O.C.G.A. (statute), not court-adopted rule sets. The directory link now goes to the Court of Appeals rules page, because the old gasupreme.us address returns 404. In review, every page was compared with the import word for word: only headings and site notes are left out.

## Dec 23, 2026 · Maryland (blocked, link only)

Reviewed by Kiro for KIRO TASKS item 1. No rule text was collected. Maryland stays link-only, with the directory entry already in `data/rules-a-links.json` (the Judiciary's rules page).

The Maryland Rules are adopted by the Supreme Court of Maryland. The Judiciary's rules page is on mdcourts.gov. A request to [its robots.txt](https://www.mdcourts.gov/robots.txt) returned HTTP 403. Under the project's rules a 403 means stop for that host, so no other mdcourts.gov page or subdomain was requested.

Other official hosts checked:

- The Division of State Documents at [dsd.maryland.gov](https://dsd.maryland.gov/) publishes COMAR (agency regulations) and the Maryland Register. Its [robots.txt](https://dsd.maryland.gov/robots.txt) allows generic agents outside SharePoint paths, but the site hosts only COMAR and the Register; court rules are not in COMAR, and the DSD pages carry a reuse disclaimer (§7-206.2, no downloading for resale). The Register prints individual Rules Orders as amendments pass, not the consolidated adopted rule text.
- The General Assembly's site (mgaleg.maryland.gov) was not opened.

I did not find an official source that permits automated access and carries the consolidated rule text. Revisit if the Judiciary posts a court-hosted rules PDF reachable to generic agents, or if mdcourts.gov changes its robots policy.

## Dec 23, 2026 · Massachusetts (blocked, link only)

Reviewed by Kiro for KIRO TASKS item 1. No rule text was collected. Massachusetts stays link-only.

The adopting body is the Supreme Judicial Court. The official pages I found through search for the Massachusetts Rules of Civil, Criminal and Appellate Procedure, the evidence rules and the Rules of the Supreme Judicial Court are on the state host `mass.gov`: the Trial Court Law Libraries' rule pages (e.g. `www.mass.gov/law-library/massachusetts-supreme-judicial-court-rules`), the SJC rules PDFs (`www.mass.gov/files/...`) and the SJC amendment orders (`www.mass.gov/doc/...`). My first request to that host, `https://www.mass.gov/robots.txt`, returned HTTP 403 Forbidden. One 403 means stop for the state and send that host no further requests; the block was not worked around, and no `mass.gov` page was fetched.

I checked for an official source off `mass.gov`. The Trial Court Law Libraries archive at `archives.lib.state.ma.us` states on its rules pages that it "is not an official source for the rules." `malegislature.gov` publishes the General Laws (statutes), not the SJC's court rules, which are adopted by court order. The other copies found are a commercial publisher (`thomsonreuters.scene7.com`) and law-library research guides, neither official.

Massachusetts remains the directory link already in `data/rules-a-links.json`. No adapter, test or state-materials file is added for MA. Revisit if the Commonwealth posts the adopted rules on an official host that permits automated access.

## Dec 23, 2026 · Arizona (blocked, link only)

Reviewed by Kiro for KIRO TASKS item 1. No rule text was collected. Arizona stays link-only.

The Arizona Judicial Branch site [azcourts.gov](https://www.azcourts.gov/) ([robots.txt](https://www.azcourts.gov/robots.txt), read Dec 23, 2026, allows the rules paths) hosts rule-change material directly: its [Rules](https://www.azcourts.gov/rules) and [Recent Amendments](https://www.azcourts.gov/rules/Recent-Amendments) pages link each rule set's individual amendment orders (Civil, Criminal, Evidence, Appellate and others), its Pending Rules list and the Code of Judicial Administration. It does not host the consolidated current adopted text of any rule set. Both the "Court Rules" and "Current Arizona Rules" links point off site to Westlaw (`government.westlaw.com/linkedslice/default.asp?SP=AZR-1000` and `azrules.westgroup.com`), a commercial publisher. Every azcourts.gov page carries "© 2026 Arizona Supreme Court. All Rights Reserved."

The Arizona Legislature site [azleg.gov](https://www.azleg.gov/arstitle/) ([robots.txt](https://www.azleg.gov/robots.txt), 120-second crawl delay, rules paths allowed) publishes the Arizona Revised Statutes and Constitution, not the rules of court; its Judicial link returns to azcourts.gov.

I did not find a full set of the current rules on an official site that permits reuse: the court's own links lead to Westlaw, which the project's rules put off limits. Arizona remains the directory link already in `data/rules-a-links.json`. No adapter, test or state-materials file is added for AZ in this run. Revisit if the Supreme Court later posts a court-hosted consolidated rules PDF.

## Dec 23, 2026 · Florida (blocked, link only)

Reviewed by Kiro for KIRO TASKS item 1. No rule text was collected. Florida stays link-only.

The Supreme Court of Florida adopts the state's court rules. Both of the court's sites ban generic automated agents in robots.txt (read Dec 23, 2026): [supremecourt.flcourts.gov/robots.txt](https://supremecourt.flcourts.gov/robots.txt) and [www.flcourts.gov/robots.txt](https://www.flcourts.gov/robots.txt) each set `User-agent: *` to `Disallow: /` (the `Allow: /` that follows belongs only to named bots such as Googlebot and Bingbot). Under the project's rules a robots ban means stop for the state; the block was not worked around, and no rule page on either host was requested.

The Legislature's statutes site and the Florida Bar's site were not opened. I did not find an official host that permits automated collection of the rule text. Florida remains the directory link already in `data/rules-a-links.json` (the court's Court Rules & Other Documents page). No adapter, test or state-materials file is added for FL in this run. Revisit if an official source's robots policy changes.

## Dec 22, 2026 · Illinois evidence

The [Illinois Supreme Court index](https://www.illinoiscourts.gov/courts-supreme-court-illinois-rules-of-evidence/) links 61 adopted evidence rules. Rule 407 is reserved. Each record links to the court resource that redirects to the signed PDF on the court’s Azure storage. The court’s robots file permits the index and resource paths. The separate storage root returned HTTP 401 for robots.txt. The court-linked PDFs were publicly accessible without credentials. No restriction on reuse of judicial rules appeared on the index. Only promulgated rule text is included under the [government edicts doctrine](https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf#page=37). Commentary, adoption histories, page labels and signatures are excluded.

Run `python scripts/fetch_rules_a_il.py` before the common build with complete inputs. The adapter caches the court index and PDFs in data/raw/rules-a/il. A combined SHA-256 digest pins the sequence, links, titles and PDF hashes. Check the source and terms again before refreshing. All 61 headings matched after normalizing capitalization and quotation marks. The date marks the review snapshot. See the court PDFs for formatting and effective dates.

## Dec 18, 2026 · Minnesota import

Minnesota’s 235 rules are built into the state reader. The four official Revisor PDFs passed checksum and count checks. The reader now includes 2,001 rule entries across seven states. Minnesota adds 87 civil, 37 criminal, 47 civil appellate and 64 evidence entries. Each links to the source PDF page. The four Python tests passed. Reviewed in the browser at desktop and phone width on Dec 18 (Claude).


## Reviewed December 18, 2026

Iowa and Maine account for 862 entries in this group. [Maine](https://www.courts.maine.gov/rules/index.html) supplies rules-only editions without advisory notes. The [Iowa Legislature](https://www.legis.iowa.gov/law/courtRules) designates its PDFs as the official publication of the Iowa Supreme Court rules. The hosting agency is credited alongside the court. See the [November 2026 index](https://www.legis.iowa.gov/law/courtRules/courtRulesListings).

| Collection | Maine edition | Maine entries | Iowa entries, November 30, 2026 edition |
| --- | --- | ---: | ---: |
| Civil | June 1, 2026 | 163 | 305 |
| Unified criminal in Maine, criminal in Iowa | October 1, 2026 | 97 | 61 |
| Evidence | August 1, 2018 | 76 | 63 |
| Appellate | November 1, 2024 | 31 | 66 |

Only judicial rule text is copied under the government edicts doctrine. See the [Copyright Office Compendium § 313.6(C)(2)](https://www.copyright.gov/comp3/chap300/ch300-copyrightable-authorship.pdf#page=37). The Maine index has a site copyright footer. No restriction on reuse of rule text was identified there. The [Iowa disclaimer](https://www.legis.iowa.gov/law/disclaimer) includes media restrictions. No photos, official seals, forms, charts, editorial annotations or website design are copied. Maine had no robots file (404). Iowa excludes the chambers directory, outside the publication paths.

Run these scripts with PyMuPDF available from the repo root, followed by the common builder.

~~~powershell
python scripts/fetch_rules_a_me.py
python scripts/fetch_rules_a_ia.py
python scripts/build_state_materials.py
~~~

The adapters cache PDF files in data/raw/rules-a and pin SHA-256 checksums. Review changed sources, access conditions, edition dates and extraction before changing pins. Both adapters passed against all eight PDFs. Maine validates page numbering and expected counts and keeps individual repealed or reserved markers. Iowa checks the sequence against the PDF contents, filters out smaller editorial text and drops reserved and form-only entries. Both omit group headings and reserved ranges. Automated checks included anomalous endings and stray headings. This was a sample review. PDF line breaks and formatting can differ from the official copy. Check each linked original before relying on the text.

## Other jurisdictions

The directory in data/rules-a-links.json records verified official publication or court resource pages. A directory link does not authorize republication. An omissions list follows.

- [California](https://courts.ca.gov/about/terms-use), [Delaware](https://courts.delaware.gov/terms.aspx) and [Hawaii](https://portal.ehawaii.gov/page/terms-of-use/) are link-only because of restrictive or uncertain reuse terms.
- Alaska rejected the request. Idaho, Louisiana, Michigan, Mississippi and Missouri returned 403. Automated collection stopped there. Connecticut had a TLS handshake failure. Arkansas and Indiana had certificate errors, so links are from public search results only. No certificate checks were disabled.
- Alabama has a directory entry pending further permission and extraction review. Some court pages direct readers to external publishers.
- Georgia's Court of Appeals rules are built (Dec 23, 2026 section above).
- Maryland stays link-only (Dec 23, 2026 section above).
- Massachusetts stays link-only (Dec 23, 2026 section above).
- Arizona stays link-only (Dec 23, 2026 section above).
- Florida stays link-only (Dec 23, 2026 section above).
- Colorado, Kansas and Kentucky still need a verified public rules index or alternative official source. The reviewed results included amendment notices, explanatory resources and third-party references.
