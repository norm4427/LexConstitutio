# Kiro: federal court local rules, source check (kiro/fed-rules-survey)

Check only. No readers, no rule text, no site data. Storyboard, new feature ideas, item 5;
follows PLANS/federal-local-rules.md and PLANS/duet-federal-rules-next.md. Each court was read with
a generic agent (`Mozilla/5.0 (compatible)`), robots.txt first, at least 3 seconds apart, cached
under data/raw/survey.

Courts surveyed, in order: ca1, ca2, ca3, ca5, ca7, ca8, ca9, cadc, cafc; then the district courts
nysd, nyed, ilnd, njd, dcd, paed, cand, flsd, mad, ded. Left out by PLANS/federal-local-rules.md
(sites that turn scripts away or are blocked): ca4 (disallows Claude agents), ca6, ca10, ca11, cacd,
nvd, txnd, txsd, and the courts PLANS marks as unreachable or browser-only.

The Tenth Circuit reader (`data/federal-rules/ca10.json`, `scripts/build_federal_rules.py`) expects:
one PDF with a text layer; a table of contents listing every part with page numbers; each FRAP rule's
text first, then a "10th Cir. R. n" group with numbered parts n.1, n.2, each with its own heading; the
circuit's rules in a sans-serif face and the federal rules in serif; change bars in the margin; the
circuit's own text kept and the federal rules dropped.

## Courts of appeals

### ca1 — First Circuit
- Rules page: https://www.ca1.uscourts.gov/rules-procedures
- Current file: "First Circuit Rulebook",
  https://www.ca1.uscourts.gov/sites/ca1/files/rulebook.pdf — PDF with a text layer, ~194 printed
  pages, "Effective with amendments through December 1, 2026". One file. It bundles everything: a
  table of contents, Federal Rules of Appellate Procedure, First Circuit Local Rules, Internal
  Operating Procedures (page 121), an Administrative Order on CM/ECF, Rules of Attorney Disciplinary
  Enforcement (page 130), and Rules for Judicial-Conduct and Judicial-Disability Proceedings. The
  rules page links each section as a `#page=` anchor into the one PDF; no separate local-rules-only
  file was found.
- Mixed in: the full text of the FRAP (interleaved with the local rules); the attorney-discipline and
  judicial-conduct rules; "Commentary on Rule n" drafting notes (seen in the judicial-conduct part);
  no forms table and no commercial publisher name seen in the parts read.
- robots.txt (www.ca1.uscourts.gov/robots.txt, read): standard Drupal file, `User-agent: *`,
  `Crawl-delay: 10`. Disallows /admin/, /search/, /includes/, etc.; nothing under /sites/ or
  /rules-procedures. No AI or Claude agent named.
- Terms: footer links to Privacy Policy (read). It has Disclaimers ("should not be cited as legal
  authority"), a Privacy Notice and a Security Notice. The words commercial, permission, consent,
  reproduce, republish, redistribute, copyright, license and automated do not appear.
- Marking: local rules are headed "Local Rule 3.0. Docketing Statement Required; ..." and interleaved
  with "Rule 3. Appeal as of Right — How Taken" (FRAP). Titles in roman small caps; a table of contents
  gives each rule a page.
- Difference from the ca10 layout: not separated into "10th Cir. R. n" groups — instead each local
  rule carries the FRAP rule's number with a decimal ("Local Rule 3.0"), sitting right below the FRAP
  text. The FRAP text would have to be split out rule by rule. One PDF, which fits.
- Coming change: the PDF is already "through December 1, 2026"; no later dated change announced on the
  page read.
- Date read: 2026-12-24.

### ca2 — Second Circuit
- Rules page: https://www.ca2.uscourts.gov/clerk/case_filing/rules/rules_home.html (last modified
  10/29/2026 per the page)
- Current file: "Local Rules, Internal Operating Procedures, and Appendices for the Second Circuit",
  https://www.ca2.uscourts.gov/clerk/case_filing/rules/pdf/LRs_IOCs_appendices_rev_2026.pdf (redirects
  to ww3.ca2.uscourts.gov) — PDF with a text layer, ~50 printed pages, "Effective October 29, 2026".
  One file, holding only the circuit's Local Rules, Internal Operating Procedures and two appendices
  (Part A, the CJA plan; Part B, the cameras-in-the-courtroom guidelines). FRAP is in a separate PDF
  ("Federal Rules of Appellate Procedure with Forms, effective December 1, 2024"), so the local-rules
  file does not reproduce the federal rules. The rules are also browsable as one HTML page per rule.
- Mixed in: IOPs and the two appendices (both the circuit's own). No FRAP text, no committee/drafting
  notes, no forms table, no commercial publisher name seen.
- robots.txt: www.ca2.uscourts.gov/robots.txt returns 404 (no file), so nothing is disallowed. No AI or
  Claude agent named anywhere (no robots.txt to name one).
- Terms: footer "Privacy" link (read). Standard uscourts.gov privacy policy; says the court itself "does
  not collect information for commercial marketing" and a Security Notice. The words permission, consent,
  reproduce, republish, redistribute, copyright, license and automated do not appear (commercial appears
  only in "commercial marketing", about the court's own use of visitor data).
- Marking: headings "Local Rule 1.1 Scope and Organization", "Local Rule 4.1 Continuation of Counsel in
  Criminal Appeals"; parts lettered and numbered (a), (b), (1), (A). The PDF itself has no table of
  contents with page numbers (the HTML page is the navigation); it opens straight into Local Rule 1.1.
- Difference from the ca10 layout: cleanest so far — one file, text layer, circuit rules only (no FRAP
  to strip), consistent "Local Rule n.n" headings. But no in-PDF contents list with page numbers, which
  the ca10 `--check` relies on to confirm every part was found; parts would have to be found from the
  rule numbering itself or the HTML tree.
- Coming change: none announced; dated October 29, 2026.
- Date read: 2026-12-24.

### ca3 — Third Circuit
- Rules page: https://www.ca3.uscourts.gov/rules-procedures-0
- Current files (local rules split across more than one PDF):
  - Local Appellate Rules, https://www.ca3.uscourts.gov/sites/ca3/files/2011_LAR_Final.pdf — PDF with a
    text layer, ~91 printed pages, title page dated "August 1, 2011", with a table of contents giving
    each rule a page. One file.
  - "Recent Amendments to the Local Rules", https://www.ca3.uscourts.gov/sites/ca3/files/LAR%2026%20and%20Misc.%20LAR%20113%28c%29%20Effective%20July%201%202023.pdf
    — a separate PDF for LAR 26 and Misc. LAR 113(c), effective July 1, 2023.
  - Internal Operating Procedures, https://www.ca3.uscourts.gov/sites/ca3/files/IOPs.pdf — a separate
    PDF (not fetched this run).
  So the current local rules are the 2011 base PDF as amended by the 2023 PDF, plus the separate IOP
  PDF: not one file. FRAP links out to uscourts.gov and is not reproduced.
- Mixed in: each rule is followed by "Source:", "Cross-references:" and "Committee Comments:" blocks
  (the court's own drafting notes); several rules are marked "[Abrogated]". No FRAP text, no forms
  table, no commercial publisher name seen in the local-rules PDF. (The Third Circuit's *jury
  instructions* have a professor reporter and a commercial publisher per PLANS, but that is a different
  document; the local rules are the court's own.)
- robots.txt (www.ca3.uscourts.gov/robots.txt, read): same standard Drupal file, `User-agent: *`,
  `Crawl-delay: 10`; nothing under /sites/ disallowed. No AI or Claude agent named.
- Terms: footer "Privacy Policy" link; the rules page footer itself carries a disclaimer about outside
  links only. The words permission, consent, reproduce, republish, redistribute, copyright, license and
  automated do not appear on the page read.
- Marking: headings "L.A.R. 1.0 SCOPE AND TITLE OF RULES" (upper case) with numbered parts "1.1 Scope
  and Organization of Rules"; subparts (a), (b), (c). A table of contents lists every part with a page.
- Difference from the ca10 layout: the circuit rules are grouped under a FRAP-matched number ("L.A.R.
  3.0 ... 3.1, 3.2") much like ca10's "10th Cir. R. n", so the grouping is close. But the text is split
  across two or three PDFs (2011 base + 2023 amendments + separate IOPs), so it is not one file, and the
  base PDF is dated 2011 with the live changes carried separately — a reader would have to merge them.
  Each rule also carries Source/Cross-reference/Committee-comment blocks that a reader would have to
  mark or keep separate.
- Coming change: the base PDF is 2011; the newest dated amendment on the page is July 1, 2023. No future
  dated change announced.
- Date read: 2026-12-24.

### ca5 — Fifth Circuit
- Rules page: https://www.ca5.uscourts.gov/rules-procedures (site "Last updated: July 2, 2026"; a news
  item "Updated Rules Documents" is dated Dec 1, 2026)
- Current files:
  - "Federal Rules of Appellate Procedure, 5th Circuit Rules, and IOPs",
    https://www.ca5.uscourts.gov/docs/C9B3642D-BBBF-4D20-859C-C5B0875D75E8/federalrulesofappellateprocedure
    — PDF with a text layer, ~171 printed pages, title page "FEDERAL RULES OF APPELLATE PROCEDURE WITH
    FIFTH CIRCUIT RULES AND INTERNAL OPERATING PROCEDURES", FRAP "effective July 1, 1968, as amended to
    December 1, 2026", Fifth Circuit Rules and IOPs "as amended through December 2026". One file, but it
    bundles the full FRAP text.
  - "Rules and Internal Operating Procedures of the Fifth Circuit",
    https://www.ca5.uscourts.gov/docs/b0d14584-2d9a-43bd-8ceb-dc3644ba323f/5thcir-iop — a separate IOP
    document (not fetched this run).
  No local-rules-only PDF was found; the circuit rules come interleaved with FRAP in the combined file.
- Mixed in: the full FRAP text; the IOPs; a Table of Rules with three columns (FRAP, 5TH CIR. R.,
  I.O.P.); clerk directives ("In accordance with Fifth Circuit Rule 28.2.2, the Clerk of Court
  directs..."). No committee drafting notes and no commercial publisher name seen in the combined rules
  PDF. (The Fifth Circuit's *jury instructions* carry a publisher's order number per PLANS, but that is
  a different document.)
- robots.txt: www.ca5.uscourts.gov/robots.txt returns 404 (no file); nothing disallowed. No AI or Claude
  agent named (no robots.txt to name one).
- Terms: footer "Privacy Policy" (read; "Last updated: July 2, 2026") headed "Site Policies". It covers
  privacy, cookies, security and links only. "We do not sell, rent, or trade information collected on
  this site." The words permission, consent, reproduce, republish, redistribute, copyright, license and
  automated do not appear; commercial appears only in "commercial" contexts about visitor data, not
  about reuse of the rules.
- Marking: contents table labels each rule by column; the body heads the circuit's own rules "5TH CIR.
  R. n" (e.g. 8.1, 9.1) and FRAP rules "FED. R. APP. P. ..."; parts lettered/numbered; a running head
  "FED. R. APP. P. WITH 5TH CIR. R. & IOPs" and printed page numbers.
- Difference from the ca10 layout: like ca10 it is one PDF that interleaves FRAP and the circuit's own
  "5TH CIR. R. n" rules, so the FRAP text would be stripped the same way. But ca5 uses a three-column
  contents table (FRAP / 5TH CIR. R. / I.O.P.) rather than ca10's one-rule-per-line contents with page
  numbers, so the part-finding step would differ. The IOPs are inside the combined file here (ca10's
  are in the same file too).
- Coming change: none dated beyond December 2026; the latest update is the Dec 1, 2026 "Updated Rules
  Documents" news item.
- Date read: 2026-12-24.

### ca7 — Seventh Circuit — do not fetch the rules file (robots-disallowed path)
- Rules page: https://www.ca7.uscourts.gov/pages/LandingPage.php?page=rules-procedures (an allowed
  /pages/ path; read)
- Current file named on the page: "Federal Rules of Appellate Procedure - Circuit Rules - Forms -
  Appendices - Operating Procedures - Appellate CJA Plan - Standards for Professional Conduct", one PDF
  at https://www.ca7.uscourts.gov/assets/pdf/rules.pdf, with an HTML version at
  /pages/LandingPage.php?page=rules-frap. The downloadable file is under /assets/.
- robots.txt (www.ca7.uscourts.gov/robots.txt, read): `User-agent: *` with
  `Disallow:/assets/`, `Disallow:/rule-procedures/`, `Disallow:/forms/` and others; `Crawl-delay: 10`.
  No AI or Claude agent named. The rules PDF path /assets/pdf/rules.pdf and the CJA Plan
  /assets/pdf/CJA_Plan.pdf both fall under the disallowed /assets/, so I did not fetch them and sent no
  request to any /assets/ path. (The /pages/ landing and privacy pages are allowed and were read.)
- Not opened: rules.pdf, CJA_Plan.pdf and the HTML rules page — robots disallows /assets/, and I did not
  open the rule text itself; format, page count and effective date of the file are therefore not opened.
  The combined file, by its title, bundles the full FRAP text, forms, appendices, operating procedures,
  the CJA plan and the Standards for Professional Conduct. The landing page says the court's Advisory
  Committee drafts rule changes and the court adopts them (government works); recent circuit-rule notices
  on the page are dated through Dec 31, 2024.
- Terms: footer "Privacy Policy" (/pages/ path, read): standard federal-judiciary privacy and security
  notice; "we do not collect information for commercial marketing". The words permission, consent,
  reproduce, republish, redistribute, copyright, license and automated do not appear.
- Difference from the ca10 layout: not opened (robots-disallowed file). By its title the file is one PDF
  but bundles FRAP plus forms, appendices, operating procedures, the CJA plan and conduct standards, so
  more would have to be stripped than ca10's rules-plus-FRAP file.
- Coming change: none dated beyond the Dec 31, 2024 circuit-rule notices on the page.
- Note: this is a robots ban on the file's path (/assets/), not on the whole host; I read only the
  allowed /pages/ pages and sent no request to a disallowed path.
- Date read: 2026-12-24.

### ca8 — Eighth Circuit
- Rules page: https://www.ca8.uscourts.gov/rules-procedures
- Current file: "Local Rules of the Eighth Circuit, June 2024",
  https://www.ca8.uscourts.gov/sites/ca8/files/Eighth%20Circuit%20Local%20Rules%206.17.24.pdf — PDF with
  a text layer, ~39 printed pages, title page "LOCAL RULES ... June 17, 2024"; the preface lists
  revisions up to "Revised June 17, 2024". One file, the circuit's own rules only.
- Mixed in: nothing from FRAP's text (FRAP numbers appear only as organizing headers in the contents,
  marked "(No local rule)" where there is none); no committee drafting notes and no commercial publisher
  name. The Internal Operating Procedures are a separate PDF on another host
  (ecf.ca8.uscourts.gov/newrules/coa/iops.pdf), as are the CJA plan and the Plan to Expedite Criminal
  Appeals. FRAP links out to uscourts.gov.
- robots.txt (www.ca8.uscourts.gov/robots.txt, read): standard Drupal file, `User-agent: *`,
  `Crawl-delay: 10`; nothing under /sites/ disallowed. No AI or Claude agent named. (The IOP PDF sits on
  ecf.ca8.uscourts.gov, whose robots.txt would need its own check before fetching.)
- Terms: footer "Privacy Policy" links out to uscourts.gov/privacy-security-policy (the federal
  judiciary's shared policy); the rules page itself carries no reuse terms. The words permission,
  consent, reproduce, republish, redistribute, copyright, license and automated do not appear on the
  page read.
- Marking: headings "RULE 3C: DISMISSAL FOR FAILURE TO PROSECUTE" (upper case), the circuit's rules
  keyed "8th Cir. R. 3C", "8th Cir. R. 10A", etc.; a table of contents groups them under each FRAP
  number with a page.
- Difference from the ca10 layout: closest of the eight to the ca10 model — one PDF, text layer,
  circuit rules only (no FRAP text to strip), grouped under FRAP numbers with a page-numbered table of
  contents. The circuit rules are lettered (3A, 3B, 3C) rather than decimal (3.1, 3.2), so the
  part-numbering differs; the IOPs are a separate file on another host rather than in the same PDF.
- Coming change: none announced; dated June 17, 2024.
- Date read: 2026-12-24.

### ca9 — Ninth Circuit
- Rules page: https://www.ca9.uscourts.gov/rules/ (page "Last updated December 17, 2026")
- Current file: the "Rules Handbook",
  https://cdn.ca9.uscourts.gov/datastore/uploads/frap-June%201%202026.pdf (on the cdn host) — PDF with a
  text layer, ~200 printed pages, "1 June 2026" on the title page, "effective June 1, 2026" per the
  page. One file. By the page's own description it contains the Federal Rules of Appellate Procedure,
  the Ninth Circuit Rules, and "Circuit Advisory Committee Notes, which follow certain rules." The
  General Orders (the court's internal operating procedures) are a separate PDF
  (General%20Orders%20Effective%2010.27.2026.pdf).
- Mixed in: the full FRAP text; Circuit Advisory Committee Notes after certain rules (the court's own
  committee notes). A Preamble, Foreword, Court Structure and Procedures and a judges list at the front.
  No forms table or commercial publisher name seen in the parts read. (PLANS records the Ninth Circuit
  *jury-instruction* site as answering scripts with empty pages; that is the separate ce9.uscourts.gov
  manuals site, not this rules handbook, which the generic agent fetched in full.)
- robots.txt: www.ca9.uscourts.gov/robots.txt is `User-agent: *` / `Allow: /` (fully open). The handbook
  is on cdn.ca9.uscourts.gov, whose robots.txt (read) is `User-agent: *` / `Allow: /` and disallows only
  /datastore/newsletters/ and /newsletters/; the handbook at /datastore/uploads/ is allowed. No AI or
  Claude agent named on either host.
- Terms: footer "Privacy Policy" (www.ca9.uscourts.gov/privacy-policy, read): standard federal-judiciary
  privacy and security notice; "we do not collect information for commercial marketing"; a Third-Party
  Privacy Policies section links out to YouTube. The words permission, consent, reproduce, republish,
  redistribute, copyright, license and automated do not appear.
- Marking: FRAP rules headed "FRAP 3. Appeal as of Right—How Taken"; the circuit's rules "Circuit Rule
  1-1. Title", "Circuit Rule 3-2. ..." (hyphenated numbering); committee notes headed "Circuit Advisory
  Committee Note to Rule 3-2"; a table of contents lists every FRAP rule, circuit rule and note with a
  page.
- Difference from the ca10 layout: like ca10 it is one PDF interleaving FRAP and the circuit's own rules
  (headed "Circuit Rule n-n" rather than "10th Cir. R. n"), so FRAP would be stripped similarly. The
  extra element is the "Circuit Advisory Committee Note" blocks after some rules, which a reader would
  have to mark or keep separate (ca10 has no such notes in its rules file). The IOPs (General Orders) are
  a separate file, as with ca8.
- Coming change: a proposed change to Circuit Rule 29 is out for public comment by December 31, 2026 (a
  proposal, not yet effective).
- Date read: 2026-12-24.

### cadc — D.C. Circuit
- Rules page: https://www.cadc.uscourts.gov/rules-procedures → subpage
  https://www.cadc.uscourts.gov/circuit-rules-procedures
- Current file: "Circuit Rules",
  https://www.cadc.uscourts.gov/sites/cadc/files/rules-RulesFRAP20261201.pdf — PDF with a text layer,
  ~190 printed pages, title "CIRCUIT RULES ... (Together with the corresponding Federal Rules of
  Appellate Procedure)"; Circuit Rules effective January 1, 1994, as amended through December 4, 2025;
  Federal Rules through December 1, 2026. One file. A separate "Handbook of Practice and Internal
  Procedures" PDF (rules-Handbook20260917.pdf) holds the internal procedures.
- Mixed in: the full FRAP text (each FRAP rule with its corresponding D.C. Circuit rule under it); an
  "Appendix of Forms for the Federal Rules of Appellate Procedure"; and an Appendix to the Circuit Rules
  with the fee schedules, the Rules of Disciplinary Enforcement and the Appellate Mediation Program. No
  committee drafting notes and no commercial publisher name seen.
- robots.txt (www.cadc.uscourts.gov/robots.txt, read): standard Drupal file, `User-agent: *`,
  `Crawl-delay: 10`; nothing under /sites/ disallowed. No AI or Claude agent named.
- Terms: footer "Privacy Policy" (read; the page even carries a "This is a sample privacy policy" note):
  standard federal-judiciary privacy and security notice. The words permission, consent, reproduce,
  republish, redistribute, copyright, license and automated do not appear.
- Marking: title/running head "Table of Contents"; rules numbered to match FRAP with subparts (a), (b),
  (c); the circuit's own rules are cited "D.C. Cir. Rule n" in the text (e.g. "D.C. Cir. Rule 5(b)"); a
  table of contents lists each rule and subpart.
- Difference from the ca10 layout: one PDF that interleaves FRAP and the D.C. Circuit's own rules, so
  FRAP would be stripped like ca10's. But the D.C. Circuit's rules carry the FRAP number itself (e.g.
  "D.C. Cir. Rule 28") with lettered subparts rather than ca10's decimal parts (28.1, 28.2); there is
  also a forms appendix and a rules appendix (fee schedules, discipline, mediation) at the end that a
  reader would skip or treat separately.
- Coming change: Circuit Rules "as amended through December 4, 2025"; a "Proposed Amendments to Circuit
  Rules" page exists but no future dated change was read.
- Date read: 2026-12-24.

### cafc — Federal Circuit
- Rules page: https://www.cafc.uscourts.gov/home/rules-procedures-forms/federal-local-rules-of-appellate-procedure/
- Current file: "Rules of Practice",
  https://www.cafc.uscourts.gov/wp-content/uploads/RulesProceduresAndForms/FederalCircuitRules/FederalCircuitRulesofPractice.pdf
  — PDF with a text layer, ~240 printed pages, title page "RULES OF PRACTICE ... December 1, 2026"
  (page 2: "Incorporating final amendments to Federal Circuit Rule 32; Practice Note Rule 32"). One
  file. It bundles the Federal Rules of Appellate Procedure, the Federal Circuit Rules, Practice Notes,
  and the Federal Circuit Attorney Discipline Rules. The Internal Operating Procedures are a separate
  page.
- Mixed in: the full FRAP text; the court's own "Practice Notes to Rule n" after many rules; the Federal
  Circuit Attorney Discipline Rules at the end. No forms table or commercial publisher name seen in the
  parts read (the court lists an Advisory Council of named practitioners who advise on the rules, but the
  rules and practice notes are the court's own; the discipline rules are the court's).
- robots.txt (www.cafc.uscourts.gov/robots.txt, read): `User-agent: *` with an empty `Disallow:` (a Yoast
  block) — nothing disallowed. No AI or Claude agent named. The PDF is under /wp-content/uploads/, not
  disallowed.
- Terms: footer "Website Policies" (read). It has Disclaimers ("should not be cited as legal
  authority"), a Privacy Notice, a Security Notice and a Technical note. The words permission, consent,
  reproduce, republish, redistribute, copyright, license and automated do not appear; commercial appears
  only in "commercial entities" (outside links) and "commercial marketing" (visitor data).
- Marking: TOC interleaves "Federal Rule of Appellate Procedure n", "Federal Circuit Rule n" and
  "Practice Notes to Rule n", each with a page; headings "RULE 10. ACCESS TO INFORMATION" in the
  discipline part; subparts lettered and numbered (a), (1).
- Difference from the ca10 layout: one PDF interleaving FRAP and "Federal Circuit Rule n" rules, so FRAP
  would be stripped as in ca10. The circuit's rules carry the FRAP number itself ("Federal Circuit Rule
  10") rather than ca10's decimal parts; the extra "Practice Notes to Rule n" blocks and the
  attorney-discipline rules would have to be marked or kept separate. (Note: the courts.json jury table
  says the Federal Circuit posts no pattern jury instructions, as it hears patent and claims appeals.)
- Coming change: dated December 1, 2026, incorporating the final Rule 32 amendment; no later dated
  change read.
- Date read: 2026-12-24.

## District courts

### nysd — Southern District of New York
- Rules page: https://www.nysd.uscourts.gov/rules
- Current file: "Local Rules of United States District Courts for the Southern and Eastern Districts of
  New York" (the joint EDNY/SDNY rules),
  https://www.nysd.uscourts.gov/sites/default/files/local_rules/2027-01-04%20-%20EDNY%20and%20SDNY%20Joint%20Local%20Rules%20As%20Amended.pdf
  — PDF with a text layer, ~147 printed pages, "Effective January 4, 2027" (the January 2, 2026 version
  is still linked and is the one in force until January 4, 2027). One file. It holds the Local Civil
  Rules and Local Criminal Rules only. A separate "Rules for the Division of Business Among District
  Judges" PDF (effective Feb 12, 2026) holds case-assignment rules.
- Mixed in: Local Criminal Rules (in the same file); "COMMITTEE NOTE" and "PRE-2024 COMMITTEE NOTE"
  blocks after rules (the courts' own drafting notes). No FRCP text reproduced; no forms table and no
  commercial publisher name seen.
- robots.txt (www.nysd.uscourts.gov/robots.txt, read): Drupal-9 style, `User-agent: *`, no crawl-delay,
  disallows /core/, /profiles/, /admin/, /search/, /media/oembed; the rules at /sites/default/files/ are
  allowed. No AI or Claude agent named. (The site has a filer-facing "Artificial Intelligence Guidance"
  page about using AI in a case; it is not a robots or reuse term.)
- Terms: footer "Privacy Policy" (read) covers only PACER/electronic-case-file access and the Judicial
  Conference e-government policy. The words permission, consent, reproduce, republish, redistribute,
  copyright, license and automated do not appear.
- Marking: headings "Local Civil Rule 1.1. Application of Rules"; rules keyed to the FRCP/FRCrP number
  with a decimal part; withdrawn rules marked "[Withdrawn]"; a table of contents lists every rule with a
  page.
- Difference from the ca10 layout: this is a district trial-court file (civil and criminal rules keyed
  to FRCP/FRCrP numbers), not an appellate rules file, so it has no FRAP structure to match. But like
  ca10 it is one PDF with a text layer, a page-numbered table of contents and decimal rule numbers
  ("Local Civil Rule 7.1"); the FRCP text is not reproduced, so less stripping than the appellate files.
  It does interleave civil and criminal rules and carries committee notes a reader would mark separately.
- Coming change: a new edition takes effect January 4, 2027 (a redline notice is posted); it is dated
  and known.
- Date read: 2026-12-24.

### nyed — Eastern District of New York
- Rules page: https://www.nyed.uscourts.gov/federal-court-rules
- Current file: the same joint "Local Rules of United States District Courts for the Southern and
  Eastern Districts of New York" as nysd (see above), effective January 4, 2027. The nyed rules page
  itself links its judges' individual practices and the FRCP (out to uscourts.gov) rather than the joint
  PDF directly; the joint PDF is hosted on the nysd site. So the two districts share one rules file;
  format, page count, mixing and date are as for nysd.
- Mixed in: as nysd (Local Civil + Local Criminal Rules, committee notes).
- robots.txt (www.nyed.uscourts.gov/robots.txt, read): same Drupal-9 pattern as nysd, `User-agent: *`,
  disallows /core/, /profiles/, /admin/, /search/, /media/oembed; nothing on the rules. No AI or Claude
  agent named.
- Terms — caution: the nyed site footer reads "Copyright © 1997-2026 U.S. District Court - Eastern New
  York. All rights reserved." on every page (the rules page and the policy page). Its "Security &
  Privacy Policy" (read) has Security, Privacy, a Links Policy and an OTCnet note, and says "The public
  is authorized to read all pages that are not protected by password or other access controls." The
  words permission, reproduce, republish, redistribute, license and automated do not otherwise appear;
  "consent" appears only re system-monitoring. The "All rights reserved" footer is a reuse flag on the
  nyed website, though the rules themselves are government works / edicts of government and the joint
  rules file is served from the nysd host, which carries no such notice.
- Marking: as nysd (the same file).
- Difference from the ca10 layout: as nysd (district civil/criminal rules file, one PDF, text layer,
  page-numbered contents, decimal rule numbers).
- Coming change: January 4, 2027 edition, as nysd.
- Date read: 2026-12-24.

### ilnd — Northern District of Illinois
- Rules page: https://www.ilnd.uscourts.gov/LandingPage.php?page=local_rules
- Current file: "Local Rules (PDF Version)",
  https://www.ilnd.uscourts.gov/_assets/_documents/_rules/LRRULES.pdf — PDF with a text layer, ~160
  printed pages, "effective September 1, 1999 with amendments through May 4, 2026". One file for the
  Local (civil) Rules, with a table of contents, an index and a statutes table. The Local Criminal,
  Admiralty and Patent Rules and the Internal Operating Procedures (intops03.pdf) are separate; the
  rules are also rendered as HTML on the site.
- Mixed in: the court's own "(Comment)" notes after some rules; an index and a table of cited statutes;
  one section heading "IV. Federal Rule of Civil Procedure 56 and Local Rule 56.1" suggests FRCP 56 text
  may be quoted beside Local Rule 56.1 (not fully verified). No forms table reproduced in the main body
  and no commercial publisher name seen.
- robots.txt: www.ilnd.uscourts.gov/robots.txt returns 404 (no file); nothing disallowed. No AI or
  Claude agent named (no robots.txt). The site has a filer-facing "Using Generative Artificial
  Intelligence (GenAI) in Your Court Case" page; it is not a robots or reuse term.
- Terms: the page footer reads "©2025" and "Notice: This is a restricted website for official U.S. Court
  business only. Unauthorized entry is prohibited and subject to prosecution under Title 18 of the U.S.
  Code. All activities and access attempts are logged." No separate privacy/terms page was linked from
  the footer read. The words permission, consent, reproduce, republish, redistribute, license and
  automated do not appear; "copyright" appears only as the "©2025" site-footer mark.
- Marking: headings "LR 3.1. Designation Sheet", "LR 7.1. Briefs: Page Limit"; rules keyed to the FRCP
  number with a decimal part; a table of contents with page numbers and a back-of-book index.
- Difference from the ca10 layout: a district civil-rules file, not an appellate file, so no FRAP to
  match. Like ca10 it is one PDF with a text layer and a page-numbered contents; rule numbers are
  decimal ("LR 7.1"). The criminal, admiralty and patent rules and the IOPs are separate files, and the
  main file adds an index and a statutes table a reader would skip.
- Coming change: none dated beyond "amendments through May 4, 2026".
- Date read: 2026-12-24.

### njd — District of New Jersey
- Rules page: https://www.njd.uscourts.gov/court-info/local-rules-and-orders →
  https://www.njd.uscourts.gov/local-rules-and-appendices
- Current file: "Local Rules" → https://www.njd.uscourts.gov/sites/njd/files/CompleteLocalRules.pdf,
  labelled "Updated 10/21/2026" — PDF with a text layer, ~124 printed pages, title "LOCAL CIVIL AND
  CRIMINAL RULES ... With Revisions as of October 21, 2026". One file for the civil and criminal rules;
  it also carries the Local Admiralty Rules and Local Patent Rules inside Civ. Rule 9.2/9.3. About 22
  appendices (forms, plans, guidelines) are separate PDFs.
- Mixed in: Local Criminal Rules, Local Admiralty and Patent Rules (all in the same file); an
  Introduction and Foreword. No FRCP text reproduced; the appendices (forms, fee schedule, guidelines)
  are separate files, not in the main PDF. No commercial publisher name seen.
- robots.txt (www.njd.uscourts.gov/robots.txt, read): standard Drupal file, `User-agent: *`,
  `Crawl-delay: 10`; nothing under /sites/ disallowed. No AI or Claude agent named.
- Terms: footer "Privacy Policy" plus a links disclaimer on the rules page. The words permission,
  consent, reproduce, republish, redistribute, copyright, license and automated do not appear on the
  pages read.
- Marking: headings "Civ. RULE 1.1 RULES OF PROCEDURE; SCOPE OF THESE RULES", criminal rules keyed
  "L.Cr.R."; a table of contents with page numbers; rules keyed to the FRCP/FRCrP number with a decimal
  part.
- Difference from the ca10 layout: a district civil/criminal rules file, not appellate, so no FRAP to
  match. Like ca10 it is one PDF with a text layer and a page-numbered contents; rule numbers are
  decimal ("Civ. RULE 7.1"). The civil and criminal (and embedded admiralty/patent) rules are
  interleaved, and the forms/appendices are kept out of the main file.
- Coming change: none dated beyond the October 21, 2026 revision.
- Date read: 2026-12-24.

### dcd — District of Columbia (district court)
- Rules page: https://www.dcd.uscourts.gov/court-info/local-rules-and-orders/local-rules
- Current file: "Local Rules of the U.S. District Court for the District of Columbia (September 2026)",
  https://www.dcd.uscourts.gov/sites/dcd/files/local_rules/Local%20Rules%20SEP_2026.pdf — PDF with a
  text layer, ~212 printed pages, "EFFECTIVE AS OF SEPTEMBER 2015, Updated: September 2026". One file.
  It holds the Local Civil Rules (LCvR), Local Criminal Rules (LCrR) and Local Bankruptcy Rules
  (DCt.LBR). Separate order PDFs on the page add later amendments (e.g. new LCrR 6.2, 9/14/2026).
- Mixed in: Local Criminal and Local Bankruptcy Rules (in the same file); "COMMENT TO ..." drafting
  notes; a front matter block of court personnel and phone numbers. No FRCP text reproduced; no forms
  table and no commercial publisher name seen.
- robots.txt (www.dcd.uscourts.gov/robots.txt, read): standard Drupal file, `User-agent: *`,
  `Crawl-delay: 10`; nothing under /sites/ disallowed. No AI or Claude agent named.
- Terms: footer "Privacy Policy" → Website Privacy Policy (read): only the data it collects on a visit.
  The words permission, consent, reproduce, republish, redistribute, copyright, license and automated do
  not appear.
- Marking: headings "LCvR 1.1 SCOPE, CONSTRUCTION AND AMENDMENTS." (upper case), subparts lettered
  (a), (b); a detailed table of contents with page numbers; criminal rules "LCrR", bankruptcy
  "DCt.LBR".
- Difference from the ca10 layout: a district rules file, not appellate. Like ca10 it is one PDF with a
  text layer and a page-numbered contents; rule numbers are decimal ("LCvR 7.1"). It interleaves civil,
  criminal and bankruptcy rules with comment notes a reader would mark or separate, and opens with
  several pages of personnel/phone listings to skip.
- Coming change: the base file is "September 2026"; a new LCrR 6.2 (9/14/2026) and other amendment
  orders are posted as separate PDFs rather than folded in yet.
- Date read: 2026-12-24.

### paed — Eastern District of Pennsylvania
- Rules page: https://www.paed.uscourts.gov/local-rules (rules split by category:
  Local Civil Rules, Local Criminal Rules, Local Admiralty Rules, Local Bankruptcy Rules, etc.)
- Current file: "Local Rules of Civil Procedure",
  https://www.paed.uscourts.gov/sites/paed/files/documents/locrules/civil/cvrules.pdf (listed under
  "Local Civil Rules", dated 05/08/2023) — PDF with a text layer, ~74 printed pages, "Effective July 1,
  1995, Including Amendments Effective Through May 8, 2023". One file for the civil rules. The Local
  Criminal, Admiralty and Bankruptcy Rules each have their own PDF on separate subpages; a later
  amendment to Local Civil Rule 40.1 (10/08/2024) is a separate PDF.
- Mixed in: the court's own rules only, including Rule 83.6 Rules of Attorney Conduct; a table of
  contents and a back-of-book index with a U.S. Code table. No FRCP text reproduced; no committee notes
  seen; no commercial publisher name.
- robots.txt (www.paed.uscourts.gov/robots.txt, read): standard Drupal file, `User-agent: *`,
  `Crawl-delay: 10`; nothing under /sites/ disallowed. No AI or Claude agent named.
- Terms: footer "Privacy Policy"; the rules page itself carries no reuse terms. The words permission,
  consent, reproduce, republish, redistribute, copyright, license and automated do not appear on the
  pages read.
- Marking: headings "Rule 1.1 Effective Date", "Rule 7.1 Motion Practice"; a running head set in
  letter-spaced capitals ("L O C A L   R U L E S   O F   C I V I L   P R O C E D U R E"); a table of
  contents with page numbers and an index.
- Difference from the ca10 layout: a district civil-rules file, not appellate, and the rules are split
  across several per-category PDFs (civil, criminal, admiralty, bankruptcy) rather than one combined
  file, so a reader would take one per category. Like ca10 the civil file is one PDF with a text layer,
  decimal rule numbers ("Rule 7.1") and a page-numbered contents; its letter-spaced running heads would
  need the same kind of spacing fix the ca10 reader's tidy step applies elsewhere.
- Coming change: the civil file is "through May 8, 2023"; a Local Civil Rule 40.1 amendment (10/08/2024)
  is posted separately.
- Date read: 2026-12-24.

**Unfinished (Dec 24):** Kiro reached its monthly usage limit here. Not yet checked: cand, flsd, mad, ded. No ranking written.
