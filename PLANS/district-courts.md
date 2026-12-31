# Federal district courts (#/district-courts)

Fifteen courts: the District of Columbia (`dcd`, the pilot, Dec 24, 2026), the Southern District of New York (`nysd`), the Northern District of
California (`cand`), the District of Massachusetts (`mad`, Dec 30, 2026), the Eastern District of Virginia (`vaed`, Dec 30, 2026),
the Eastern District of Pennsylvania (`paed`, Dec 30, 2026), the District of Maryland (`mdd`, Dec 30, 2026), the District of New Jersey (`njd`, Dec 30, 2026),
the District of Delaware (`ded`, Dec 30, 2026) and the Eastern, Western and Northern Districts of New York (`nyed`, `nywd`, `nynd`, Dec 30, 2026).

## Why these courts

New York came second because the opinions already here cite it most (1,133 times; the next, the Northern District of California, 428).
The District of Columbia hears most constitutional challenges to the federal government, and about 1,450 of its decisions were already on the site, filed by
CourtListener under the D.C. Circuit. Those keep working: an old `#/circuit/cadc/...` address of a constitutional decision opens its page here.

CourtListener also files 580 decisions of the District of Massachusetts (2017-2019) under this court. `massachusetts()` tells them by their
case numbers, leaves them out here and gives them to `mad`.

Massachusetts came fourth because, with the Eastern Districts of Virginia and Pennsylvania, it is cited most of the courts left, hears many
current challenges to the federal government, and has the most complete source.

Eastern Virginia came fifth: it is cited more than Eastern Pennsylvania, hears many national security, immigration and prison cases, and the Fourth
Circuit's records it needs would serve Maryland too.

## What a reader gets

- A list by decade: search by name, judge, number or citation; filter by clause, by "Appealed or reviewed" and by "In a printed reporter".
- A page per decision: the opinion with its links, the court's later decisions citing it, authorities, "On appeal" and "Supreme Court review".
- The Supreme Court's cases and shorter rulings link back: "Trial court", or "Decision below" when the case went there directly.
- "Authority": a trial court's decision binds no other judge. Three-judge courts and magistrate judges are labelled.

## How it is built (`scripts/district_courts.py`)

1. The workflow "State courts build" (courts `dcd,cadc`, build off) streams CourtListener's bulk files and keeps both courts' records. No PACER.
2. `--flag`: the appeals courts' word tally, then a stricter rule, `keep()`, because trial courts recite standing and Bivens in passing.
   The first rule was wrong about 1 time in 10. Since then other bills of rights, "arising under the Constitution" formulas, school
   due process hearings and the January 6 background are ignored; in a fresh hand-read sample of 60, about 1 in 20 was only thinly constitutional.
3. `--appeals`: a D.C. Circuit decision belongs to a case when it prints the same case number and shares a party, or when it cites the
   decision within four years and shares an uncommon party name (and no case numbers disagree). "Affirmed", "reversed" and "vacated" are shown
   only where the opinion's own words all agree.
4. `scripts/district_supreme.py --find` matches decisions to the Supreme Court's review (113 decisions, 110 cases and rulings, each read by hand; the
   `NOT`, `READ` and `DID` tables hold what the reading settled) -> `data/district-supreme.json`. After the build, `--publish` writes
   `docs/data/sc-district.js` for the Supreme Court pages.
5. `--build`: joins second copies, takes out personal details, writes the index and the reader files.
   Then run `python scripts/decision_below.py --routes`, which points the Supreme Court pages' "Decision below" at the new court's decisions.
6. `--scan`: stops the run if a personal detail is left; `--scan --show` writes what a person should read to `data/raw/district/dcd-scan.tsv`.

`.github/workflows/district-courts.yml` runs steps 2, 3, 5 and 6 from an extract's run id and, with `upload` on, sends the opinions to R2
(`opinions/district/op/`). Commit its artifact, then run `build_coverage.py`, `build_asof.py` and the stamp.

## New York

- Extract: "State courts build" run 51587328418 (courts `nysd,ca2`), artifacts kept until about Jan 7, 2027. Every step takes `--court nysd`.
- Left out as not decisions: scheduling and form orders, service orders, and lawyers' letters and motions the judge merely signed (`form_order()`).
- A hole in the source: CourtListener's bulk file has 398 of this court's decisions for 2017, 16 for 2018 and 3,074 for 2019, against 9,000 or more
  a year since. Department of Commerce v. New York (351 F. Supp. 3d 502) and Trump v. Vance (395 F. Supp. 3d 283)
  are among the missing.
- Appeals: a case number alone links only within five years, and the outcome is shown only for the case's last decision before the appeal, because big
  dockets (Teamsters, Gambino) run for decades. These stricter rules are not yet applied to the District of Columbia.
- Details the Washington rules missed: "West 116 Street", apartments, addresses split over two paragraphs, 7-digit phones, state prisoner numbers,
  "DATE Date of Birth". "DOB" is also the city's Department of Buildings.

## Northern California

- Extract: "State courts build" run 51641313776 (courts `cand,ca9`), artifacts kept until about Jan 7, 2027. Every step takes `--court cand`.
- A hole in the source: until mid-2019 CourtListener's bulk file has only decisions printed in reporters (about 200 a year), against 3,600 or more a year since.
  The page says so (`gap`).
- The court's papers carry line numbers in the margin, which run into the text and read as house numbers ("against 5 Alameda County", "12 THE COURT").
  `RX_LINE` keeps those; a house number followed by a line number ("4540 19 Example Avenue") is cut whole.
- Orders print the court's free legal help desk's telephone and e-mail for people without a lawyer; those stay (`RX_HELP`), as do jails and government buildings (`RX_HALL`).
- Three-judge appeals affirmed in one line without a citation were matched by names and read by hand. Six appeal outcomes were set by hand (`OUTCOME`),
  among them Holmes, where one opinion affirmed one case and reversed the other.

Eastern Pennsylvania came sixth: it was cited most of the courts left. Its Third Circuit records would serve New Jersey and Delaware too.

## Massachusetts

- Extract: "State courts build" run 52641038307 (courts `mad,ca1,dcd`), artifacts kept until about Jan 13, 2027. Every step takes `--court mad`, and
  reads the `dcd` file too, for the 580 decisions filed there (Shurtleff v. Boston is one). The same decision is often filed under both courts, once
  with a shortened name and once with another form of the case number; `case_nos()` and the longer name join them.
- The source is nearly complete, so the page has no `gap` note. Missing: the trial decision in Students for Fair Admissions v. Harvard (397 F. Supp. 3d 126).
- What the shared rules had wrong here: "9 Example, Dorchester" (streets named without "Street", `LOCAL`), the floor of a three-family house, state prisoner numbers
  ("W54321") and federal ones in captions, birth dates given beside another date; and, cut by mistake, legal aid offices' addresses and telephones, police
  policy numbers and a company named for its address.
- Seven decisions behind Supreme Court cases, among them Bose, Bellotti v. Baird and United States v. Butler, passed the word filter only by hand (`REVIEWED`).
- Appeals: five outcomes set by hand and two wrong links left out. A slip opinion and its corrected copy are now one entry (`one_each()`); the other
  courts get that when their files are next built.

Pennsylvania came sixth. Maryland came seventh because it needs only the Fourth Circuit records already prepared for Eastern Virginia, hears many
challenges to federal agencies based in the state (Social Security, health, immigration) and sent the Supreme Court many leading cases. New Jersey came
eighth and Delaware ninth: both need only the Third Circuit records already prepared for Eastern Pennsylvania.
Eastern New York came tenth: of the courts left it was the one the decisions here cite most. Western and Northern New York followed: the same extract and circuit records
serve them, and with them every federal trial court in New York is here.

## Eastern Virginia

- Extract: "State courts build" run 52671802023 (courts `vaed,ca4`), artifacts kept until about Jan 13, 2027. Every step takes `--court vaed`.
- A hole in the source: until mid-2019 almost only decisions printed in reporters. The page says so (`gap`).
- Appeals: case numbers repeat in the four divisions ("3:19-cv-657" is Richmond's) and in the circuit's other districts, so a number links only when
  the division and the district the appeal names agree (`offices()`, `other_district()`). The other courts don't have this rule yet. Three outcomes
  and ten wrong links were set by hand.
- About 40 decisions, most of them school desegregation cases (Davis v. Prince Edward County went up with Brown v. Board of Education), passed the word
  filter only by hand (`REVIEWED`). Forty-four decisions are tied to the Supreme Court cases that reviewed them.
- Details the shared rules missed: Virginia prisoners' seven-digit numbers ("#7654321", "7654321 VDOC"), alien numbers after "A#", streets called Run,
  Court or Chase, misspelled streets marked "[sic]", a second account number after "and". Left on purpose: the clerk's office and prison addresses
  printed in orders, clinics, shops, and addresses inside a case's name.

## Eastern Pennsylvania

- Extract: "State courts build" run 52693703200 (courts `paed,ca3`), artifacts kept until about Jan 13, 2027. Every step takes `--court paed`.
- The source has mostly printed decisions until mid-2019 (`gap`). Of the decisions the word filter dropped, all before 2019 and the most cited after it were
  looked over; about 50 went back in by hand, among them Planned Parenthood v. Casey, Schempp and Braunfeld v. Gibbons (`REVIEWED`). Later ones left out are
  mostly short screenings of prisoners' complaints.
- Appeals: the Third Circuit often gives its ruling only in its last line ("will be affirmed"), which `will_be()` reads. Eleven outcomes were set by hand.
- Fifty-two decisions are tied to the Supreme Court cases that reviewed them.
- Details the shared rules missed: driver's licence numbers after "OLN", a car's number with spaces in it, rural routes, streets broken by a line's end ("Exam-ple
  Street"), and the short name an address is given later ("2100 Example", `short_forms()`). Cut by mistake before the rules were changed: "2020 BY THE COURT",
  misread cites ("155 Gd Cir."), the traffic, housing and records offices orders name, court telephones, prison policy numbers.

## Maryland

- Extract: "State courts build" run 52722008533 (courts `mdd,ca4`), artifacts kept until about Jan 13, 2027. Every step takes `--court mdd`.
- 4,269 of 20,557 decisions. About 100 went back in by hand (`REVIEWED`), most of them school desegregation, sit-in, voting and prison cases, found among the
  decisions Supreme Court opinions cite and the most cited ones the word filter dropped.
- Appeals: the Fourth Circuit often gives its ruling as a last line of capitals ("AFFIRMED IN PART, VACATED IN PART"), which `last_line()` reads. A line that
  also says DISMISSED or MODIFIED gives no outcome. The outcomes set by hand are in `OUTCOME`.
- Forty-two decisions are tied to the Supreme Court cases that reviewed them, all read by hand.
- Details the shared rules missed: Maryland prisoners' two numbers side by side ("#123-456, #1234567"), state identification numbers with a space in them,
  telephone numbers in wiretap orders, number plates, streets of one word before a Maryland town ("21 Examplewood").
- Cut by mistake before the rules were changed: prison directives ("DCD #185-003", "OPS.140.0002"), bulletin numbers, "Eastern Shore" and highway exits, a
  company named after its own address, and the sites named in the Baltimore public housing case.

## New Jersey

- Extract: "State courts build" run 52754140642 (courts `njd,ded,ca3`), artifacts kept until about Jan 13, 2027. Every step takes `--court njd`. A first run
  failed on a damaged download; `circuit_bulk.py` now says so in words.
- 4,269 of 27,955 decisions (the same number as Maryland, by chance). Seventy-five went back in by hand (`REVIEWED`).
- Appeals: about 70 outcomes were set by hand (`OUTCOME`), because the Third Circuit's older opinions give the ruling in the middle of the text.
- Forty-three decisions are tied to the Supreme Court cases that reviewed them, twelve added by hand (Karcher v. Daggett, O'Lone v. Shabazz, Murphy v. NCAA).
- Details the shared rules missed: the list of parties at the top gives the address of anyone without a lawyer ("JANE ROE, 12 EXAMPLE PLACE, TRENTON, NJ, appearing
  pro se") and a prisoner's number between the name and the prison ("999999/999998-B South Woods State Prison"). A number or telephone taken out once is taken
  out wherever the decision repeats it (`same`, New Jersey and Delaware only).
- Cut by mistake before the rules were changed: state court transaction numbers, "Comp. St.", the clerk's and judges' telephones, prosecutors' offices, and
  property that names a case ("8 Erie Street").

## Delaware

- Same extract as New Jersey (run 52754140642). Every step takes `--court ded`.
- 1,567 of 11,722 decisions, about sixty of them put back in by hand (`REVIEWED`), among them most rounds of the Wilmington school desegregation case (Evans v. Buchanan).
  Patent and bankruptcy decisions, most of this court's work, stay out.
- Appeals: 158 linked, 25 outcomes set by hand. Eight decisions are tied to the Supreme Court case or ruling that reviewed them (Roman v. Sincock, United States v.
  Playboy, Evans v. Buchanan). The district decision behind Carney v. Adams is not in the source.
- Not private, and kept: Delaware's criminal case numbers ("State v. Roe, ID No. 9999999999"), the clerk's telephones, grievance numbers.
- `PHONES` lists decisions where every seven-digit number is a person's telephone (old bookmaking cases, two of them New Jersey's).

## Eastern New York

- Extract: "State courts build" run 52793844953 (courts `nyed,nywd,nynd,ca2`), artifacts kept until about Jan 13, 2027. Every step takes `--court nyed`. The same
  run holds the Western and Northern Districts of New York.
- 4,698 of 31,829 decisions, about 110 of them put in by hand (`REVIEWED`).
- Appeals: 518 decisions with one, about 115 outcomes read in the Second Circuit's own last lines and set by hand. One docket number stood for many prisoners' cases heard
  together (Walker v. James, Galdamez v. Keane), so those links are left out (`NOT_APPEAL`).
- Supreme Court: 58 decisions tied to the case or ruling that reviewed them, half found by hand. Lists of summary affirmances name this court ("D. C. E. D. N. Y.") without a citation, so the names were matched and read.
- Forms this court has: Queens house numbers ("99-99 199th Street"), "St. Name's Place", "9999 Brighton 1st Place", streets called Court (mostly shops, courts and
  cases, so only after "at", "to", "of" or "in"), police arrest forms that print name, birth date, address and telephone in a row, state prisoner numbers under a
  pro se party's name ("99A9999"), alien file numbers.
- Not private, and kept: Buildings Department records ("the DOB issued"), shield, tax and licence numbers, the legal help clinic's telephones, older case numbers
  ("99-C-9999"), property that names a case.

## Western and Northern New York

- Same extract as Eastern New York (run 52793844953). Every step takes `--court nywd` or `--court nynd`. The rules for private details that the two share are in `UPSTATE`.
- 2,380 of 14,265 and 2,776 of 11,791 decisions, some put in by hand (`REVIEWED`: Keyishian, the Buffalo schools, Fox, the Oneida land).
- Appeals: 149 and 201 decisions with one, about 285 outcomes read in the Second Circuit's own words and set by hand; fifteen links to another case left out (`NOT_APPEAL`).
- Supreme Court: 11 and 16 decisions tied to the case or ruling that reviewed them, all read by hand, eight added by hand (Mauclet, Bruen, NRA v. Vullo, five affirmed in one line).
  Not in the source or not constitutional: Endicott Johnson v. Perkins, Rock Royal, Schine.
- Northern New York's decisions open with a list of the parties that prints the full address of anyone without a lawyer ("JANE ROE 99 Example Street Troy, New York 12180
  Plaintiff, pro se") and jail and prison numbers after a name. Lawyers' offices printed in that list are often cut too, which costs the reader nothing.
  After any change to these rules, compare the cuts with the build before: one edit silently dropped 29 addresses and only the comparison showed it.
- Cut by mistake before the rules were changed: "1789 Treaty", "8 Realtime Court Reporter", "Section 1983 claims against", state form numbers (RP-9999), courthouses, jails, chambers' telephones.
- Parties' papers: none found.

## Northern Illinois (`ilnd`, Dec 31, 2026)
- Appeals from the Seventh Circuit: 7,035 of 36,131 decisions; 804 with one. The source prints only the last line of many of its opinions, so `seventh()` reads the outcome there; about 85 are left without one.
- Supreme Court: every match read by hand; 25 added by hand, half of them cases the Court affirmed in one line (Jackson v. Ogilvie, King v. Board of Elections). Earlier rounds of Gautreaux, Doud and Bost left out.
  Not in the source or not constitutional: Buckley v. Fitzsimmons, Manuel v. Joliet, Harris v. Quinn, Janus, Trump v. Illinois.
- Chicago streets are often named without "Street" ("9999 S. Example"), so the general address pattern misses them; the rules want a word such as "lives at" before them, and repeat the cut through the decision.
  Prison numbers are a letter and five figures (M99999); jail numbers are the booking date and three figures (20209999999). Two school cases cite exhibits as "B99999": those stay.
- Cut by mistake before the rules were changed: West Virginia's reports ("191 W. Va."), 14 Penn Plaza v. Pyett, school grades and years beside a suburb's name, the court's conference line and its access code, exhibit numbers.
- Parties' papers: 41, most of them motions for judgment as a matter of law, left out (`data/district_filings.txt`). Leaving one out can bring its second copy back, so look again after the build.
  Look at the last lines too: a paper ends with a lawyer's address and no judge. That test, run on all thirteen courts, found one more in Southern New York (Leroy v. Livingston Manor).

## Middle and Western Pennsylvania (`pamd`, `pawd`, Dec 31, 2026)
- Appeals from the Third Circuit: Middle 4,908 of 15,552 decisions, 227 with an appeal; Western 2,756 of 15,560, 231 with an appeal.
- Supreme Court: every match read by hand; 13 and 8 added by hand (Vieth, Jackson v. Metropolitan Edison, Bowen v. Roy, Grove City, Beal v. Doe). Earlier rounds of B.L. v. Mahanoy and Darcy v. Handy left out.
  Not in the source: Lozano v. Hazleton's judgment (496 F. Supp. 2d 477), Knick v. Scott Township.
- `REVIEWED` adds 31 that the word filter dropped: Douglas v. Jeannette, the Woodland Hills schools, the Allegheny County Jail, Grisham v. Taylor, the abortion consent law, Geraghty.
- Prisoners have two letters and four figures (AB-9999), before the 1980s one letter. Western Pennsylvania prints the number in the list of people the order is mailed to, often just before "SCI Greene",
  with the home address of anyone at liberty, so an address followed by a town and zip code is cut there. The prisons', jails' and courthouses' own addresses are in `RX_KEYSTONE`.
  Cell numbers (FA1012), printer's numbers of bills (PN-2561) and docket numbers (CV-2002) look the same and stay. Rural addresses ("RD #9, Box 999") are cut.
- Middle Pennsylvania's petitions by immigrants print the alien number in the caption (A# 999 999 999).
- Parties' papers: none found.

## Parties' papers among the opinions

The source lists some letters, motions and briefs as a court's opinions, often with the judge's one-line ruling written on them ("memo endorsed"). They carry
more private details than opinions do. Fifty-eight were taken out of Southern New York on Dec 30, 2026; `data/district_filings.txt` keeps them out of later builds.
For a new court, look for entries from 2019 on with "Dear Judge", "respectfully submitted" or "certificate of service" and no court heading, or run
`scripts/filings_scan.py` on the built files, and read them before the upload. On Dec 30, 2026 all twelve courts built by then were checked: Northern California had two, the others none.

## Personal details

Taken out of the text and marked "[address left out]" and so on: home addresses, Social Security, account and telephone numbers, birth dates, private
e-mail addresses. Records CourtListener blocks from search engines (480) are left out whole. Addresses of offices, businesses and public
places stay, and so do those inside a case's name. 
The first published version (Dec 24) had missed details in many decisions: 486 were taken down the same day and put back after the rule was turned round.
An address is now cut unless the words beside it say it is an office, a business or a public place. What had been missed: addresses with no
"lives at" beside them (searches, warrants, evictions, mailing addresses), street names without "NW", numbered streets, and bare phone and account numbers.
To take opinions down fast, run `district-courts.yml` with `withdraw` set to their `year/id`s, separated by commas.
Cloudflare may go on serving a copy it already holds for up to two hours after that.
For any new court, read `--scan --show` and a random sample of whole opinions BEFORE the first upload.

The short name an address gets later in a decision ("2100 Example") was found with Eastern Pennsylvania, the sixth court, and taken out of 61 decisions of the
other five on Dec 30, 2026. `--build --only id,id` (the workflow's `only`) writes and uploads just the decisions named. `NO_SHORT` lists those where the short
form is an office's or a company's.

A shared rule change reaches a court only when its files are built and uploaded again: Washington's were on Dec 24, for three birth dates ("turned sixty on ...").
New York's still have a few case numbers cut by mistake, fixed at its next upload.

## Cost

About 6,800 uploads and 75 MB compressed for this court, inside the month's free allowance. All 94 districts would be far bigger:
check the upload count before adding one, and add one court at a time.

## Left

- Other districts, not chosen yet. `COURTS`, `CFG`, `DIST` in `docs/app-circuits.js` and the page's court list are the places to change; the appeals step reads the circuit's own records.
- `docs/data/sc-lower.js` gives Halperin v. Kissinger as the decision below Nixon v. Fitzgerald: an error carried over from the Supreme Court Database.
- Later history is found only in the D.C. Circuit, and many unpublished judgments give no reasons and no case number.
