# Federal specialty courts: where the opinions are (Duet stream duet/specialty-court-sources)

Dec 22, 2026. Storyboard: NEW FEATURE IDEAS item 1 (federal specialty courts). Duet's part only: list each court's
opinion sources, reuse status, citation form and appeal path, and recommend one court for Claude Code to pilot. Nothing
is built here. Agency boards (BVA, MSPB, ASBCA, CBCA, BIA, TTAB, PTAB) stay with agency decisions, not here.

## How this was checked (from the cloud, Dec 22)

- **CourtListener** court records (`/api/rest/v4/courts/`, anonymous): court ids, dates, citation strings and whether a
  scraper runs. Search, clusters and coverage counts need a CourtListener token, which the cloud session doesn't have,
  and the bulk-data host isn't allowed here. So opinion counts per court are blank below: Claude Code fills them on the
  PC (token or the quarterly bulk files). CourtListener's bulk files are "free of known copyright restrictions"
  (Public Domain Mark).
- **GovInfo** `USCOURTS` collection: sitemaps and MODS records, read directly. Each opinion is a PDF at
  `/content/pkg/{package}/pdf/{granule}.pdf` with a MODS record (title, date, case number, nature of suit). Public
  domain; robots.txt only closes `/core/` and `/profiles/`. GovInfo's code table lists the Tax Court (`tc`) but its
  sitemaps hold no Tax Court packages.
- **Courts' own sites** (ustaxcourt.gov, uscfc.uscourts.gov, cit.uscourts.gov, uscourts.cavc.gov, armfor.uscourts.gov,
  fisc.uscourts.gov, jpml.uscourts.gov, the service courts' .mil sites): all refused by the cloud's network. Where a
  note below describes one, it comes from the web reader's copy of the page, not from a build-ready fetch.
- Federal court opinions are U.S. government works and not copyrightable. A court site's "All rights reserved"
  footer (the Tax Court's) covers the site, not the opinions; building from CourtListener or GovInfo avoids the question.

## The list

"Cloud" = can a Duet session build it today. "CL" = CourtListener court id.

| Court | CL id (dates on CL) | GovInfo bulk | Court's own site | Cloud | Citation form | Appeal goes to |
|---|---|---|---|---|---|---|
| U.S. Tax Court | `tax` (scraper on); `bta` Board of Tax Appeals 1924-1942 | No packages | DAWSON opinion search (2020 system; all dates), PDF, no bulk or API published | No (CL needs token) | T.C. (division opinions); T.C. Memo. (memorandum); T.C. Summ. Op. (small cases); B.T.A. | Regional circuit of the taxpayer's residence (26 U.S.C. 7482); small tax cases can't be appealed (7463(b)) |
| Court of Federal Claims | `uscfc` (1982-, scraper on); `cc` Court of Claims 1855-1992 | `cofc`, 2014-2026: 17,452 packages (most are vaccine cases, `vv`; 2024 had 353 `cv` and 1,371 `vv`) | Opinions and orders pages, vaccine special masters' decisions | **Yes** (GovInfo, 2014 on) | Fed. Cl.; Cl. Ct. (1982-1992); Ct. Cl. | Federal Circuit (28 U.S.C. 1295(a)(3)); predecessor Court of Claims to the Supreme Court |
| Court of International Trade | `cit` (scraper on); `cusc` Customs Court 1926-1980; `ccpa` CCPA 1909-1982 | `cit`, 2007-2026: 2,258 packages | Slip opinions by year | **Yes** (GovInfo, 2007 on) | Ct. Int'l Trade (C.I.T.) or slip op. number (e.g. Slip Op. 24-12); Cust. Ct.; C.C.P.A. | Federal Circuit (28 U.S.C. 1295(a)(5)) |
| Court of Appeals for Veterans Claims | `cavc` (scraper on) | No | Orders and opinions by year (2007 on visible), PDF; separate search site | No | Vet. App. | Federal Circuit, questions of law only (38 U.S.C. 7292) |
| Court of Appeals for the Armed Forces | `armfor` (1951-, scraper on); `cma` Court of Military Appeals | No | Opinions by term since Oct 1996, HTML lists, RSS | No | M.J. (C.A.A.F.); before 1976 C.M.A. and C.M.R. | Supreme Court by certiorari (28 U.S.C. 1259) |
| Service courts of criminal appeals | `acca`, `afcca`, `nmcca`, `uscgcoca` (scrapers on) | No | Each service's .mil site | No | M.J. or docket number, (A. Ct. Crim. App.) etc. | CAAF (10 U.S.C. 867) |
| Foreign Intelligence Surveillance Court | `fisc` (1978-, no scraper) | No | Public filings since June 2013: about 350 items, PDF, filter for declassified opinions and orders | No | Docket number, (FISA Ct. date); a few in F. Supp. | FISCR (50 U.S.C. 1803(b)) |
| FISA Court of Review | `fiscr` (1978-, no scraper) | No | Same public filings page | No | F.3d / F.4th for its few published opinions, e.g. In re Sealed Case, 310 F.3d 717 (FISA Ct. Rev. 2002) | Supreme Court by certiorari (50 U.S.C. 1803(b)) |
| Bankruptcy courts | 95 courts listed, 20 marked in use, no opinion scrapers | 77 courts (e.g. `nysb`, `deb`, `txsb`), sitemaps from 1991, mostly 2004 on | Each court's site | **Yes** (GovInfo) | B.R. | District court or BAP, then court of appeals (28 U.S.C. 158) |
| Bankruptcy appellate panels | `bap1`, `bap6`, `bap8`, `bap9`, `bap10` (scrapers on) plus 3 closed panels | No | Each circuit's site | No | B.R. | Court of appeals (28 U.S.C. 158(d)) |
| Judicial Panel on Multidistrict Litigation | `jpml` (no scraper) | `jpml`, 2010-2026: 1,710 packages (989 in 2015) | Orders by MDL | **Yes** (GovInfo) | MDL No. and F. Supp. (some) | No appeal; review only by extraordinary writ in the court of appeals (28 U.S.C. 1407(e)) |
| Alien Terrorist Removal Court | `atrc` (1996-, no scraper) | No | atrc.uscourts.gov | No | none known | DC Circuit (8 U.S.C. 1535) |
| Closed courts (Commerce Court 1910-1913, Emergency Court of Appeals 1942-1962, Temporary Emergency Court of Appeals 1971-1992, Special Railroad Court 1973-1996) | `com`, `eca`, `tecoa`, `reglrailreorgct` | No | none | No | Comm. Ct.; Emer. Ct. App.; Temp. Emer. Ct. App.; Regl. Rail Reorg. Ct. | Supreme Court |

Notes:
- The Tax Court collection on CourtListener was finished in March 2020: about 24,000 precedential and 12,000
  non-precedential opinions across the Board of Tax Appeals and the Tax Court (Free Law Project's announcement).
- GovInfo package counts are cases, not opinions: one package can hold several opinions (granules). Federal Claims'
  MODS records carry a nature-of-suit code, for example "512 / Taking - Realty", "300 / Civilian Pay - Back Pay",
  "138 / Contract - (Pre Award) Injunctions", so a build can pick out one kind of case without reading the PDFs.
- Appeal links: the site already holds Federal Circuit (`cafc`) opinions in the circuit data, so Federal Claims, CIT and
  CAVC appeals can link to records that exist. Tax Court appeals spread over all regional circuits.
- Not checked here: CourtListener opinion counts and the oldest year with text for each court (PC, with the token).

## Recommendation: Court of Federal Claims, takings cases first

1. **Constitutional weight.** It is the court for Fifth Amendment takings claims against the United States (Tucker
   Act), so its takings cases are Takings Clause law applied to the federal government. Its other dockets (back pay, contracts, bid protests,
   tribal claims, unjust conviction) are also federal-government cases, which fits the site's scope.
2. **Source.** GovInfo has every case since 2014 as PDF plus MODS, public domain, and the cloud can reach it, so the
   pilot doesn't need the PC to fetch. CourtListener (`uscfc`, `cc`) fills 1982-2013 and the Court of Claims back to
   1855 on the PC.
3. **Easy to scope.** The nature-of-suit code picks out takings cases (the "Taking" codes, such as 512 Taking - Realty seen in the sample; Claude Code lists the full set from the MODS records) and drops the 1,000-plus
   vaccine decisions a year, which are mostly damages awards by special masters.
4. **Links.** Appeals go to the Federal Circuit, which is already on the site.

Second choice: **Court of Appeals for the Armed Forces** (service members' Fourth, Fifth and Sixth Amendment rights,
certiorari to the Supreme Court), but it is CourtListener or the court's own site only, so it needs the PC.
Third: **FISC and FISCR** (Fourth Amendment, about 350 public filings), small but redacted PDFs with no bulk source.
Tax Court has the most opinions but the least constitutional law.

## What the pilot would do (Claude Code; owner picked the Court of Federal Claims on Dec 22)

For Federal Claims: read the GovInfo `cofc` sitemaps, keep `cv` packages, read each MODS record, keep the "Taking"
nature-of-suit codes first; fetch the PDFs once into `data/raw/`; extract text; link each case to its Federal Circuit
appeal where one exists; add 1982-2013 and the Court of Claims from CourtListener bulk on the PC; small sharded output
to R2; coverage label saying which years and which case types are in. Kept apart from agency decisions.

## Second court (Dec 24): Court of Appeals for the Armed Forces

Live at `#/military-appeals` with its predecessor, the Court of Military Appeals (1951 on). `scripts/military_appeals.py`
explains the build. CourtListener files two strangers under `cma`: eight decisions of a Virginia court of 1869-70, and
about 135 of the courts of military review (M.J. pages from 500 on); both are left out. Not done: the four service
courts of criminal appeals, and orders of under 600 letters.

## Third court (Dec 24): the Foreign Intelligence Surveillance Court and its Court of Review

Live at `#/fisa-court`, 63 decisions since 2002. `scripts/fisa_court.py` explains the build. The court's site allows slow
automated reading; the sites of the intelligence agencies, with most Section 702 opinions, refuse it. Left out: motions,
scheduling orders, second copies. By hand now and then: `--fetch` lists what the court has posted since.

## Fourth court (Dec 24): the Court of International Trade, 2007 on

Live at `#/trade-court`, about 2,700 opinions from GovInfo, refreshed every week by `.github/workflows/trade-court.yml`.
`scripts/trade_court.py` explains the build. Left for whoever picks it up: **the years before 2007**, meaning this court from 1980 and
the Customs Court from 1926.

- Source: CourtListener's bulk data, read by the "State courts build" workflow. Run 51642041820 extracts `cit,cusc,ccpa`; its
  artifacts `cl-cit` and `cl-cusc` last until about Jan 7, 2027. After that run the workflow again with extract on and build off.
- The code is written but has never been run on real data: `trade_court.py --make DIR`, then the plain build picks the result up.
- Then: read samples of each decade against CourtListener's copy; look for misfiled courts and wrong dates, misread judges' names,
  thousands of one-paragraph protest decisions (900 letters is the present limit); read `cuts.tsv` and `scan.tsv` in full before any upload.
- Then: `--send` keeps the result on R2, and the workflow needs a `--get` step before "Build". Change "since 2007" in the page's intro
  and note (`SETS.trade` in `docs/app-agency-text.js`, with a CourtListener credit and `other`, as `SETS.claims` has) and in `docs/app-coverage.js`.
- Supreme Court review goes in `REVIEWED` by hand, checked against both texts. Candidates: United States Shoe (1998), Mead (2001),
  Haggar (1999), Eurodif (2009), Zenith (1978).
- The Court of Customs and Patent Appeals (`ccpa`) heard the appeals until 1982 and could become its own set.

## PC steps for this PR

None. This PR adds this note and the storyboard item's status line; there is no data or code to upload.
