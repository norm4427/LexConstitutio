# State attorney general opinions

## California selection, Dec 21

Forty-one selected opinions from 1979 to 2026 cover speech, religion, open meetings, administrative authority, ballot measures, searches and seizures, and equal protection. The Dec 20 expansion added 12 opinions, including [school searches](https://oag.ca.gov/system/files/opinions/pdfs/99-1103.pdf), [media access to schools](https://oag.ca.gov/system/files/opinions/pdfs/95-509.pdf) and [school funding](https://oag.ca.gov/system/files/opinions/pdfs/23-902.pdf). See [California's Opinion Unit](https://oag.ca.gov/opinions) and [its explanation of advisory opinions](https://www.oag.ca.gov/opinions/faqs). These are historical documents. Check subsequent law before relying on them.

The first Dec 21 expansion added 11 opinions from 1980 to 2018, including [sobriety checkpoints](https://oag.ca.gov/system/files/opinions/pdfs/84-902_1.pdf), [political signs in mobilehome windows](https://oag.ca.gov/system/files/opinions/pdfs/90-938.pdf), [private religious schools](https://oag.ca.gov/system/files/opinions/pdfs/97-809.pdf), [charter city elections](https://oag.ca.gov/system/files/opinions/pdfs/16-603_0.pdf) and [a redevelopment referendum](https://oag.ca.gov/system/files/opinions/pdfs/17-702_0.pdf). The review checked the DOJ terms again and matched each document's first-page question, number and issue date. The importer removes two page footers that interrupted footnotes. The previous 20 texts are unchanged.

The second Dec 21 expansion adds ten opinions dated 1979–2005. They cover [court interpreter removal](https://oag.ca.gov/system/files/opinions/pdfs/80-1206.pdf), [minors’ hearing rights](https://oag.ca.gov/system/files/opinions/pdfs/80-812.pdf), [county supervision of elected sheriffs](https://oag.ca.gov/system/files/opinions/pdfs/93-903.pdf), charter powers and tax limits. All 31 prior texts were retained. The review excluded a document containing an appended regulation and an election opinion with only a passing reference to constitutional law.

The [California Department of Justice conditions of use](https://oag.ca.gov/conditions) identify department-created material as public domain and distinguish third-party works. The import uses only the department's opinion text. No photos, logos, attachments or third-party annotations are included.

Run `python scripts/fetch_ag_ca.py` with PyMuPDF installed, then `python scripts/build_state_materials.py` with the complete reviewed collection. The fetcher caches official PDFs in `data/raw/ag-ca/`, checks the site's robots rules for downloads and spaces requests at least ten seconds apart. A changed PDF requires review before updating its SHA-256 digest. The batch goes to `data/raw/state-materials/ca-ag.json`. The published reader starts at `#/code/materials/ca/ag`.

The importer checked 41 document numbers, issue dates, topic phrases and text layers. The common builder matched 239 U.S. Reports citation labels to unique Supreme Court records. Another 127 citation labels point to California code and constitution routes. Counts include different forms of the same citation. Some references have no match, including state-court decisions and historical section numbers. Links use the site's available editions. Individual target sections still need a live check.

The Dec 20 review reconfirmed the DOJ terms, checked each new PDF against its question and date, and sampled citation matches. The importer removes page headers following footnotes and skips the apparent Insurance Code citation 790.031 in opinion 84-202, where the final digit is a footnote marker.

Titles are editorial topic labels. PDF extraction can leave footnote numbers against text and substitute punctuation for section marks in older files. Each entry links to the official PDF for verification.

## Historical Ohio opinions

Two opinions concern Toledo municipal court funding and conflicting appellate rulings on school water charges. The [1928](https://www.ohioattorneygeneral.gov/Files/Legal/Opinions/Opinions-Archive/Supplemental-Matter/1928-Supplemental-Matter.aspx) and [1929](https://www.ohioattorneygeneral.gov/Files/Legal/Opinions/Opinions-Archive/Supplemental-Matter/1929-Supplemental-Matter.aspx) volumes identify the state printer. These published works predate the [U.S. Copyright Office's public domain cutoff](https://www.copyright.gov/what-is-copyright/). This review covers the original published opinions only.

Run `python scripts/fetch_ag_oh.py` with PyMuPDF before the common build. The script pins the two Ohio Attorney General PDFs, excludes neighboring opinions and applies OCR corrections checked against all five scanned pages. Four citations link to Ohio constitution sections in the available edition. The historical General Code and state court decisions lack matching reader entries. The reader starts at `#/code/materials/oh/ag`.

## Historical Montana opinions

The [Montana State Law Library volume index](https://courts.mt.gov/library/mr/agopinions) dates [volume 12](https://courts.mt.gov/library/mr/agopinions/vol12) to 1926–1928. Its [library guide](https://courts.mt.gov/external/library/guides/QuickGuide.pdf) confirms hardbound publication. These original published opinions predate the [Copyright Office public domain cutoff](https://www.copyright.gov/what-is-copyright/). Only the historical texts are included.

Run `python scripts/fetch_ag_mt.py` with PyMuPDF before the common build. The importer pins [pages 27–28](https://courts.mt.gov/external/ag-opinions/12/27.pdf) on federal ratification and [pages 30–31](https://courts.mt.gov/external/ag-opinions/12/30.pdf) on publication of proposed state amendments. All four pages were checked against the scans. The text runs from the syllabus through L. A. Foot’s signature. Volume and opening page identify each opinion. The ratification opinion retains the printed “Liser” for Leser v. Garnett. Its three U.S. Reports citations link to local cases. See `#/code/materials/mt/ag`.

## Still open

Expand the selected California collection and continue with other populous states. Initial review did not establish affirmative republication terms for Texas, Florida or New York. No texts from those states were imported. Record permission and check automated access before adding another state.

## Official source directory

`data/ag-links.json` links to official resources for 48 states including Ohio, plus D.C. This is a directory, with no permission to reproduce inferred from a link. Some collections cover only recent opinions or specific periods. The Massachusetts State Library's [guide](https://mastatelibrary.blogspot.com/2024/07/reference-tip-locating-historic.html) identifies the digitized annual reports as the repository for historical opinions.

The Arkansas, Florida, Kansas, Maine, Nevada and New Jersey entries were verified from indexed official pages. Automated requests were disallowed or denied, so the live pages could not be tested further. The Massachusetts repository requires JavaScript. No restrictions were bypassed.

No general online collection was verified for Indiana, New Hampshire, Rhode Island or Utah. The Utah archive lists physical holdings, and the Rhode Island open-government database covers limited subject matter. Indiana and Utah have guide or inventory links only. Keep these four states under review.
