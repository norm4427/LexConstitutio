# State court rules from Alabama through Missouri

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
- Alabama, Arizona, Florida, Georgia, Illinois, Maryland and Massachusetts have directory entries pending further permission and extraction review. Some court pages direct readers to external publishers.
- Colorado, Kansas and Kentucky still need a verified public rules index or alternative official source. The reviewed results included amendment notices, explanatory resources and third-party references.
