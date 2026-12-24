# State court rules — source check (Kiro, Dec 23, 2026)

Branch `kiro/rules-survey`. Check only: no adapters, no rule text imported, no site data.
Jurisdictions, in the assigned order: MT, NE, NV, OR, SC, SD, UT, VT, CO, KS, KY, AL, AR,
IN, CT, NH, NJ, NM, DC, and the Illinois Supreme Court Rules (civil, criminal, appellate;
Illinois evidence is already on the site).

Method: one request at a time, generic nameless user agent (`Mozilla/5.0`), requests spaced
out. For each host I opened robots.txt first, then the rules page, then the terms/copyright
page the site links and the footer of the rules page itself. A 403, captcha, login or robots
ban means stop for that host — no further requests to it or its subdomains. A TLS/certificate
error means stop; certificate checks were never disabled. "Silence" (no terms found) is never
read as permission; for a candidate I name the terms page I opened or say none was linked.

Verdicts: **candidate** (full current text on an official host, robots allows the path, and
the terms and footer I opened state no limit on copying the rule text); **terms question**
(full text and access fine, but terms or footer wording limits copying or reserves rights —
the owner decides); **partial** (only amendments/orders or some sets); **vendor-hosted**;
**blocked**. Already recorded blocks in PLANS (not re-requested here): AK, ID, LA, MI, MS, MO,
ND, NC, OK, TN; restrictive terms: CA, DE, HI.

---

## MT — Montana · verdict: candidate · read Dec 23, 2026

- **Rules page:** https://courts.mt.gov/Courts/rules/ (court's own host, courts.mt.gov).
- **Sets with full current text / format:** Civil Procedure, Appellate Procedure, Evidence —
  each one PDF per set, linked directly (e.g. `/external/rules/civ_proc.pdf`,
  `mtr_app_pro.pdf`, `mtr_evid.pdf`). No separate criminal-procedure rule set is listed;
  Montana criminal procedure is statutory (Title 46 MCA), not a court-adopted rule set. Many
  other PDFs on the page (CLE, judicial conduct, bar admission, water/workers-comp courts).
- **Host:** court's own (courts.mt.gov), not a commercial publisher.
- **robots.txt (courts.mt.gov):** HTTP 404 — no robots file, no stated restriction on the
  `/external/rules/` path where the PDFs sit.
- **Terms page:** the rules page links no terms/copyright page; its footer links "Privacy &
  Security" → https://mt.gov/1240-X06.pdf (the state Internet Privacy and Security Policy).
  Deciding words (that policy, on reuse): none — it governs personal data only
  ("respects each individual website user's right to privacy"); no copyright/reuse terms.
- **Footer copyright wording (rules page):** none — the footer has About / Contact / Employment,
  Page History, ADA, Privacy & Security and MT.GOV links, and no "© ... All Rights Reserved" line.
- **Verdict:** candidate. 3 sets (civil, appellate, evidence) as one PDF each, court host,
  robots.txt absent (404), the one linked governance page (Privacy & Security) limits nothing
  about copying rule text, and the rules page footer carries no copyright claim.

## NE — Nebraska · verdict: partial (appellate only) · read Dec 24, 2026

- **Rules page:** https://nebraskajudicial.gov/supreme-court-rules (court's own host,
  nebraskajudicial.gov). "These rules are all the codified Nebraska Supreme Court Rules."
- **Sets with full current text / format:** The Supreme Court Rules are codified by topic into
  six chapters (1 Administrative Operations, 2 Appeals, 3 Attorneys, 4 Children and Families,
  5 Judges, 6 Trial Courts), each chapter > article > numbered section (e.g. "§ 1-1301.
  Donations."). Full current text is HTML, one page per section, with a "Printer-Friendly
  Version" HTML export per chapter (`/book/export/html/<id>`). Of the four standard sets, only
  **appellate** is a court-adopted rule set here: Chapter 2, Article 1 "Nebraska Court Rules of
  Appellate Practice." Nebraska's civil procedure, criminal procedure and evidence are
  **statutory** (Neb. Rev. Stat.), not court-adopted rule sets, so civil/criminal/evidence are
  not present as rules.
- **Host:** court's own (nebraskajudicial.gov), not a commercial publisher.
- **robots.txt (nebraskajudicial.gov):** HTTP 200, standard Drupal file. `User-agent: *`
  disallows only `/core/`, `/profiles/`, admin/search/user/media-oembed paths and README files;
  `/supreme-court-rules/` and `/book/export/html/` are not disallowed — the path the rule pages
  sit on is allowed.
- **Terms page:** the rules page links no terms/copyright page; its footer links only "Privacy
  Policy" → http://www.nebraska.gov/privacypol.html, which meta-refreshes to
  http://www.nebraska.gov/policies/ (the Nebraska.gov state-portal policies, operated by
  Nebraska Interactive, LLC / Tyler Technologies). Deciding words: that page governs the eGov
  portal's privacy, security, user submissions and DMCA process only; on reuse of rule text it
  says nothing. Its one use restriction is on user conduct: "You may not use contact information
  provided on the Site for unauthorized purposes, including marketing." (not about copying rule
  text). No Judicial Branch terms/copyright page was found linked.
- **Footer copyright wording (rules page):** "© 2026 Nebraska Judicial Branch" — no "All Rights
  Reserved."
- **Verdict:** partial. Only the appellate set (Ch. 2 Art. 1) is a court-adopted rule set; the
  rest of the four are statutory in Nebraska. For that appellate set the source is
  candidate-quality: court host, robots allows the path, full HTML text, and neither the linked
  state-portal Privacy Policy nor the "© 2026 Nebraska Judicial Branch" footer limits copying
  rule text.

## NV — Nevada · verdict: candidate · read Dec 24, 2026

- **Note on the directory link:** the `nv` directory address
  (https://selfhelp.nvcourts.gov/.../court-rules) 403'd on its robots.txt (first request), so
  per the rules I stopped for the nvcourts.gov host/subdomains and sent it no further requests.
  The official text is instead on a separate official publisher below.
- **Rules page:** https://www.leg.state.nv.us/CourtRules/ — "Court Rules of Nevada," published
  by the Legislative Counsel Bureau (the Legislature's nonpartisan legal/research office). This
  is the official host (leg.state.nv.us), not a commercial publisher.
- **Sets with full current text / format:** Nevada Rules of Civil Procedure
  (NRCP.html), Nevada Rules of Criminal Practice (NRCrP.html) and Nevada Rules of Appellate
  Procedure (NRAP.html) each as **one HTML page per set**, with the full current text (e.g.
  NRCP header: "[Rev. 4/15/2026] ... Amendments Through October 31, 2025"). Rules are marked
  "Rule N." with bracketed history notes ("[Added; effective March 1, 2019.]"); forms are
  appended. The index also lists many other sets (ADR, electronic filing, district/justice
  court local rules, professional conduct, Supreme Court Rules Parts I–XI). **Evidence** is not
  a court-rule set in Nevada: it is statutory (NRS Title 4), so no evidence rules here.
- **Host:** the Legislature's own (leg.state.nv.us), not a commercial publisher.
- **robots.txt (leg.state.nv.us):** HTTP 200. `User-agent: *` disallows only `/*.axd`, two
  FiscalNote paths, `*/Reports/*`, `/App/Lobbyist/Paytest`, `/App/Opinions/*` and
  `*/ExhibitDocument/*`; the `/CourtRules/` path where the rule files sit is allowed.
- **Terms page:** the site footer links only "Privacy Policy" →
  https://www.leg.state.nv.us/general/feedback.html, which is a contact/feedback page with no
  reuse terms; no terms-of-use or copyright policy page is linked. Deciding words: none on
  reuse (the page carries only contact numbers and addresses).
- **Footer copyright wording (home/footer):** "© Legislative Counsel Bureau." — no "All Rights
  Reserved."
- **Verdict:** candidate. 3 of the 4 standard sets (civil, criminal, appellate) as one HTML
  file each on the official Legislature host; evidence is statutory. robots.txt allows
  `/CourtRules/`, the only footer policy link (a contact page) states no reuse limit, and the
  footer carries a bare "© Legislative Counsel Bureau" with no rights-reserved claim.
