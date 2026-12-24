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
