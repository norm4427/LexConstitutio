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
Adds 13 entries (118 to 131). Same 177 passages; this round read every one not settled in the first batch, then the opinion
around each passage that looked like a ruling (the holding, the disposition and who wrote it). Build check passed for all.
- In part: Zebley v. Bowen (child disability rule; affirmed in Sullivan v. Zebley), Veteran Warriors v. Secretary of
  Veterans Affairs (one caregiver definition set aside, six upheld), Ford v. Massarone (28 C.F.R. 2.65(e) conflicts with
  D.C. Code 24-409).
- Upheld: Ruiz-Diaz, Perrier-Bilbo (oath wording), Coalition for Renewable Natural Gas, King v. Burwell (4th Cir.; affirmed
  on other grounds), Associated Builders & Contractors of Texas (2014 election rule), Forest Guardians (falcon 10(j) rule),
  AFL-CIO v. Marshall (cotton dust; Supreme Court affirmed in part), Muscogee (Creek) Nation v. HUD, Chrysler v. United
  States, Marsh v. J. Alexander's (en banc, 1967 dual jobs rule).
- Citations: the circuit index gives U.S. App. D.C. citations for AFL-CIO v. Marshall; the entry uses 617 F.2d 636.
- Unsure: later history for the 2024 and later rulings could not be checked against a citator (CourtListener's API reset
  the connection from the cloud). Forest Guardians and Coalition for Renewable Natural Gas name the part only, because the
  opinions don't pin the paragraph.

### Read and left out this round
- Later reversed: Consolidation Coal v. Costle (4th Cir. 1979; its variance holding rested on National Crushed Stone, which
  the Supreme Court reversed in 1980), Investment Company Institute v. Board of Governors (reversed 1981), National Citizens
  Committee for Broadcasting v. FCC (reversed 1978), Riverkeeper II (reversed in Entergy v. Riverkeeper, 2009),
  New York v. Sullivan (rule later rescinded).
- Rules rescinded or replaced since: Louisiana Forestry (2011 H-2B wage rule), Center for Biological Diversity v. Salazar
  (2008 incidental take rule, expired), Renee v. Duncan 2012 (already in the later note of the 2010 entry).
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
