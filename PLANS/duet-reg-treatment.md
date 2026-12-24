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
