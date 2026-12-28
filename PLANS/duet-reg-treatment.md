# Rulings on regulations: second batch (Duet, Dec 23, 2026)

Adds 20 entries to `data/reg_treatment.json` (98 to 118) and rebuilds `docs/data/reg-treatment.js` with
`scripts/reg_treatment.py build`. Every quotation passed the build's word-for-word check against the opinion, and every
regulation is in the current CFR.

## How the candidates were found
- The workflow artifact `admin-cites/treatment.json` could not be downloaded from the cloud session (GitHub's artifact
  storage host is not reachable there), so the same search was run on a sample instead: the 2,313 circuit opinions in
  `docs/data/cfr/bycase` that mention one CFR part 8 or more times and were not already listed, read from the opinions
  bucket's public r2.dev address, through `reg_treatment.passages()`. 177 had a passage; these were read by hand.
- The build was run with the two public r2.dev addresses in place of opinions./statutes.lexconstitutio.com, which the
  cloud session can't reach. Nothing in the scripts was changed.

## Added
- Set aside in whole or part: Insurance Marketing Coalition v. FCC (one-to-one consent), United Keetoowah Band v. FCC
  (small cells), Arkema v. EPA (HCFC allowances), Daimler Trucks v. EPA (2012 nonconformance penalty rule).
- Upheld: Garfias-Rodriguez (en banc), Metropolitan Hospital, Petit, Veterans Justice Group, Garvey, Catskill Mountains
  (Water Transfers Rule), Cooling Water Intake Structure Coalition, SEIA v. FERC (remanded without vacatur for NEPA),
  Altera, Morgovsky, Americare, Zurich v. Duncan, National Mining Association (coal dust rule), Council for Urological
  Interests, New Jersey v. Bessent, Pickens v. Hamilton-Ryker.

## Read and left out
- Later reversed or vacated: Brackeen v. Haaland (5th Cir. en banc), Yuckert v. Heckler, Iowa Utilities Board (8th Cir.
  1997), Electric Power Supply Ass'n v. FERC, Empire Health Foundation v. Azar, American Lung Ass'n v. EPA, Agee v.
  Muskie, NRDC v. NRC (Table S-3), Kisor v. Shulkin, Halbig v. Burwell, Synopsys (37 C.F.R. 42.108, after SAS Institute).
- Not in the current CFR: National Automobile Dealers Ass'n v. FTC (CARS Rule, 16 C.F.R. part 463, removed after the
  ruling). The build refuses a part that no longer exists; worth a way to list removed parts later.
- Preliminary injunctions or stays: Tennessee v. Becerra (2024), East Bay Sanctuary Covenant, Aposhian, Hassoun v. Searls.
- Not a ruling on validity: interpretations of a regulation (UPMC-Braddock, Palomar, Mullins, Morris v. NRC, Canyon
  Fuel), quotations of other courts (Lacsina, NRDC v. EPA 2015), concurrences (1996 Freightliner), settlement
  agreement rather than law (Flores v. Rosen), remand without a ruling (Doe No. 1 v. United States), agency clarifications
  in a declaratory ruling (League of California Cities v. FCC), rules since rescinded and replaced (California v. Azar,
  Baltimore v. Azar, U.S. Telecom v. FCC).
- Duplicates of listed cases under another opinion id: Restaurant Law Center (Aug 2024), UnitedHealthcare v. Becerra.

## Left for next time
- About 100 of the 177 passages are unread or were skipped quickly; the full `treatment.json` from the workflow should
  have many more (opinions below 8 mentions, Supreme Court opinions).

## Review before merging (Claude, Dec 23, 2026)
- All 20 read in their opinions. Every struck-down or upheld reading was right.
- Corrected: Daimler Trucks concerns the 2012 final rule, not the interim one (vacated in Mack Trucks v. EPA), and only one
  rule in part 86, so it is "in part"; reporter citations for Daimler, Council for Urological Interests and SEIA v. FERC;
  notes for Morgovsky (paragraph (a)(4) is still current), Petit, SEIA and Council for Urological Interests; the later
  Supreme Court ruling for Metropolitan Hospital.
- "v" on a whole part means the entire part was struck down. One rule within a part is "p".

## Second batch (Duet, Dec 24, 2026)
Adds 13 entries (118 to 131). Same 177 passages; this round read every one not settled in the first batch. The first
commit read only the opinion around each passage (holding, disposition, author); after review, all 13 opinions were read
in full, separate opinions included, and 11 entries were corrected (second commit). Build check passed for all.
- In part: Zebley v. Bowen (child disability rule), Veteran Warriors v. Secretary of Veterans Affairs (one caregiver
  definition set aside; the rest upheld except one part dismissed for standing), Ford v. Massarone (28 C.F.R. 2.65(e), as
  applied to offenders whose D.C. parole date comes first; conflicts with the Seventh Circuit's Thomas v. Brennan).
- Upheld: Ruiz-Diaz, Perrier-Bilbo (oath wording; Barron concurrence), Coalition for Renewable Natural Gas, King v. Burwell
  (Davis concurrence), Associated Builders & Contractors of Texas (facial challenge to the 2014 election rule), Forest
  Guardians (falcon rule, 50 C.F.R. 17.84(p)), AFL-CIO v. Marshall (cotton dust; cottonseed oil mills remanded without
  vacatur), Muscogee (Creek) Nation v. HUD, Chrysler v. United States (Newman dissent), Marsh v. J. Alexander's (en banc;
  Graber, Ikuta and Callahan dissents).

### Corrections after the full reading
- Veteran Warriors: the note said six other parts were upheld; the court upheld five and part of a sixth and dismissed
  one part for lack of standing.
- Ford: new quotation from the holding; the note now gives the holding's limit and the circuit split.
- Coalition for Renewable Natural Gas, King, Associated Builders, Forest Guardians: sections added (the opinions do pin
  them; the first commit said they didn't).
- Muscogee: the court found the limit within HUD's authority but also held the challenge committed to HUD's discretion,
  so the dismissal stood. Kept as upheld; a judgment call for review.
- AFL-CIO v. Marshall: the cottonseed remand is in the note. The circuit index and the opinion give 617 F.2d 636; the
  first commit's line about U.S. App. D.C. citations was wrong.
- Separate opinions now noted for Perrier-Bilbo, King, Chrysler and Marsh.

### Later history and citations, with sources
Reporter citations: each matches the site's circuit index (`docs/data/circuit-index`) and the opinion text on the
opinions bucket. Supreme Court review: the circuit index's review field, then the Supreme Court opinion text on the
opinions bucket (`scotus/op/`). Later circuit treatment: the site's circuit citator flags (`docs/data/ccit-flags.js`,
built Dec 21). Rule changes: Federal Register API and eCFR (text as of Dec 1, 2026).
- Zebley: affirmed, Sullivan v. Zebley, 493 U.S. 521 (1990) ("is affirmed", Supreme Court text).
- King: affirmed, 576 U.S. 473 (2015) (Supreme Court text).
- AFL-CIO v. Marshall: affirmed except on the wage guarantee, which was vacated, American Textile v. Donovan, 452 U.S.
  490 (1981) (Supreme Court text); also the only one of the 13 the circuit citator flags (reversed in part).
- Veteran Warriors: the set-aside definition is still in 38 C.F.R. 71.15 (eCFR); VA's December 2024 proposal, 89 FR 97404,
  is not final (Federal Register).
- Associated Builders: 2019 rule, 84 FR 69524; 2023 rule returning to the 2014 procedures, 88 FR 58076 (Federal Register).
- Muscogee: HUD raised the limit to five years on Dec. 3, 2012, 77 FR 71513 (eCFR source note; Federal Register).
- Marsh: 2021 rule, 86 FR 60114; set aside in Restaurant Law Center, 120 F.4th 163 (5th Cir. 2024) (circuit index);
  1967 text restored Dec. 17, 2024, 89 FR 101884 (Federal Register; eCFR shows the 1967 wording).
- Forest Guardians: the falcon rule is now 50 C.F.R. 17.84(p) (eCFR).
- Ford, Ruiz-Diaz, Perrier-Bilbo, Coalition for Renewable Natural Gas, Chrysler: no Supreme Court review in the circuit
  index and no flag in the circuit citator. Neither covers later district court treatment or cert denials, and the
  citator only reads opinions on the site, so these are not fully settled. CourtListener's website answered 403 and its
  API needs a key, so it was not used.

### Read and left out this round
- Later reversed (each checked in the circuit index's Supreme Court review field and the case index): Consolidation Coal v.
  Costle (reversed with EPA v. National Crushed Stone, 449 U.S. 64 (1980)), Investment Company Institute v. Board of
  Governors (reversed, 450 U.S. 46 (1981)), National Citizens Committee for Broadcasting v. FCC (reversed, 436 U.S. 775
  (1978)), Riverkeeper II (reversed in Entergy v. Riverkeeper, 556 U.S. 208 (2009)).
- Rules rescinded or replaced since: New York v. Sullivan (Title X rule; the first commit listed it as later reversed,
  but the circuit index shows it affirmed in Rust v. Sullivan, 500 U.S. 173 (1991); HHS revoked the 1988 rule in 2000, 65 FR
  41270, Federal Register), Louisiana Forestry (2011 H-2B wage rule, replaced by the 2015 rule, 80 FR 24146, Federal Register), Center
  for Biological Diversity v. Salazar (2008 incidental take rule, 73 FR 33212, followed by the 2013 rule, 78 FR 35364,
  Federal Register), Renee v. Duncan 2012 (already in the later note of the 2010 entry).
- The first batch's "later reversed" list, checked the same way: the circuit index shows Supreme Court review for Brackeen,
  Yuckert, Iowa Utilities Board, Electric Power Supply, Empire Health, Agee, NRDC v. NRC (Table S-3) and Kisor (vacated);
  the circuit citator flags American Lung (reversed) and Synopsys (in part). Halbig is not settled by either index.
- Already listed under another opinion id: Peck v. Thomas, Owner-Operator Independent Drivers Ass'n, United States v.
  Backlund, Petrella (a second copy of Muscogee).
- Not a ruling on a regulation's validity: Delgado-Arteaga, Ortiz-Alfaro, Almanza and Cazorla (not decided or waived),
  Balestra (no holding sentence found in the text on file), Guerra v. Shinseki (statute), Safari Club v. Haaland (no
  sentence that names the rule), Wynnewood (standing), Babaria and Aposhian (preliminary relief), 1996 Freightliner
  (concurrence), and interpretations or applications of a regulation (Metrophones, Novartis, Schaefer-LaRose, Randstad,
  Canyon Fuel, Tilden, NRDC v. NRC 2016, Bechtel, St. Luke's, Jones, Kolev, Stapleton, Bonnet, Gas Natural, Berman,
  Patel, SEC v. Platforms Wireless and others).
- Agency guidance, left for the guidance stream: POET Biorefining v. EPA (D.C. Cir. 2020) held an EPA guidance to be an
  interpretive rule and lawful.
- What is left: the 177 passages are now all read. More rulings need the workflow's full treatment.json (opinions with
  fewer than 8 mentions of a part, and Supreme Court opinions).

## Third batch (Duet, Dec 28, 2026)
Adds 9 entries (131 to 140) from 7 rulings. The second batch said all 177 passages were read, but 51 of them had no recorded
decision by name in this file (the "and others" in its list). This round recorded a decision for each.

### How they were read
- First read: one helper read all 51 (passages, opening, holding, disposition, start and end of every separate opinion) and
  proposed 14 rulings. I checked each of the 14 myself (holding and disposition, and for U.S. Sugar the rehearing
  order) and dropped 7 (below).
- Full read: I read Outdoor Amusement, RL BB Acquisition, Lucero and nearly all of Rural Cellular in full. Three helpers read
  National Federation of the Blind, Kake, Garcia Morales, Chamber of Commerce and Union Pacific in full, every line and
  every separate opinion, with line references; I checked their holdings, dispositions, votes and quotations against the
  text at those lines. Every quotation passed the build's word-for-word check.

### Added
- In part: Garcia Morales v. Blanche (9th Cir. 2026; the Circumvention of Lawful Pathways rule, 8 C.F.R. 208.33 and
  1208.33, two entries; 2 to 1, petition for review granted), Organized Village of Kake v. USDA (en banc, 6 to 5; the 2003
  Tongass Exemption, no section named because 294.14 now holds other text).
- Upheld: National Federation of the Blind v. United Airlines (kiosk rule, 14 C.F.R. 382.57), Outdoor Amusement Business
  Ass'n v. DHS (2015 H-2B rules, 20 C.F.R. 655), RL BB Acquisition (Regulation B's applicant definition, 12 C.F.R. 1002.2
  and 202.2, two entries), Chamber of Commerce v. EPA (D.C. Cir. 2026; PFOA and PFOS listed in 40 C.F.R. 302.4), Union
  Pacific v. FRA (11th Cir. 2026, 2 to 1; crew size rule, 49 C.F.R. 218.121 to 218.137).

### Later history and citations, with sources
- Reporter citations and Supreme Court review: the site's circuit index (origin/main, Dec 28). Garcia Morales, Chamber of
  Commerce and Union Pacific have no reporter citation yet, so `cite` is empty; none shows Supreme Court review, and the
  circuit citator flags none of the 7.
- Kake: 2020 exemption, 85 FR 68688; its 2023 repeal, 88 FR 5252; the August 2026 proposal to rescind the Roadless Rule,
  91 FR 53827 (Federal Register API). eCFR (Dec. 1, 2026) shows 294.14 as "Petition contents".
- Garcia Morales: the district court's May 7, 2026 vacatur and the appeal are as the opinion reports them; not checked
  elsewhere.
- RL BB: Hawkins v. Community Bank of Raymore, 761 F.3d 937 (8th Cir. 2014), and its 4 to 4 affirmance, 577 U.S. 495
  (2016), from the circuit index and the case index.
- Current text: eCFR (Dec. 1, 2026) still has 382.57, 655.10, 1002.2(e), 202.2(e), the PFOA and PFOS rows of 302.4,
  218.123 and 208.33.

### Proposed by the first read and dropped
- Sweet Home v. Babbitt, 1 F.3d 1 (D.C. Cir. 1994): reversed, Babbitt v. Sweet Home (the circuit index's Supreme Court
  review field and the citator flag).
- United States v. Szabo and United States v. Agront (VA conduct rule) and United States v. Lucero (the old waters of the
  United States definition): vagueness rulings as applied to one defendant; in Szabo the facial challenge went to the
  Federal Circuit; Lucero's definition has since been replaced.
- United States v. Southern Union: the ruling on EPA's 2002 authorization of Rhode Island's program is an alternative
  holding, and the authorization is close to a state program.
- Rural Cellular Ass'n v. FCC: the interim cap is an FCC order whose C.F.R. place the opinion doesn't name; replaced in 2011.
- United States Sugar Corp. v. EPA: the July 2016 opinion vacated some Boiler MACT standards, but on rehearing (844 F.3d
  268, Dec. 2016) the court remanded all of them without vacatur. The rule was held unlawful in part but left in place,
  which none of v, p or u states well. Left for the reviewer.
- Enyart v. NCBE: preliminary injunction appeal, though it holds 28 C.F.R. 36.309 entitled to Chevron deference.

### Left out after the first read only (not read in full)
These were read by the helper as above, and I spot-read none of them in full; each reason is the helper's, in short.
- Interpretation or application of a regulation: Ohio Department of Medicaid v. Price, Oliva-Ramos, Turtle Island, United
  States v. Mousavi, United States v. Obendorf, SEC v. Goble, Reyes v. Holder, United States v. Ramos, J & K Market,
  Garcia-DeLeon, Buck Creek Coal, Hopman, D.K. v. Abington, Musunuru, Rapoport, KG Dongbu, AT&T v. FCC (2020), Balerio
  Rubalcaba, Azumah, Sellers v. Wilkie.
- Validity not decided, forfeited or decided elsewhere: PBBM-Rose Hill, Auer v. Robbins (8th Cir.), George v. McDonough,
  Tadlock, Chavez-Garcia.
- Agency orders, permits or plans rather than C.F.R. rules: Defenders of Wildlife v. Interior (2020), Alliance for the Wild
  Rockies, Friends of the Santa Clara, Pollinator Stewardship Council, Montana Wilderness Ass'n.
- No regulation question: Garrison v. Colvin, Bader v. United States, Scott v. Chipotle, Luna v. Holder.
- Guidance, for the guidance stream: Marasco & Nesselbush v. Collins (SSA manuals), Guernsey Memorial Hospital (Medicare
  manual; reversed, 514 U.S. 87).

### Next
- The 177 passages now each have a recorded decision. More rulings need the workflow's full treatment.json (fewer than 8
  mentions of a part, Supreme Court opinions). Hawkins v. Community Bank of Raymore (8th Cir. 2014), which held Regulation
  B's applicant definition invalid, is a good first candidate.

### Review (Claude Code, Dec 28)
- The three 2026 rulings now carry their docket numbers (25-1760, 24-1193, 24-11444), as the other recent entries do. Leagle
  gives 186 F.4th 822 for the crew size ruling; no second source was found, so it isn't used yet.
- Crew size: Law360 reports that the rail industry asked the full Eleventh Circuit to rehear the case. No ruling on that was
  found. PFOA and PFOS: a law firm (Fox Rothschild, Nov 23, 2026) reports that no Supreme Court petition was filed.
- U.S. Sugar stays out: unlawful in part but left in place, and the page has no label for that.
