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
the owner decides); **restricted** (the site's terms claim ownership or bar copying, or the rules page's footer says "All
rights reserved"); **partial** (only amendments/orders or some sets); **vendor-hosted**;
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

## NE — Nebraska · verdict: terms question (appellate only) · read Dec 24, 2026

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
  Nebraska Interactive, LLC / Tyler Technologies). Deciding words (corrected in review): "You may
  access, copy, download, and print the material contained on the Site for your personal and
  non-commercial use" and "You may not republish the content from this Site on another website ...
  without our permission." The page is the state portal's; whether "this Site" takes in the
  court's own site is not stated. No Judicial Branch terms/copyright page was found linked.
- **Footer copyright wording (rules page):** "© 2026 Nebraska Judicial Branch" — no "All Rights
  Reserved."
- **Verdict:** terms question. Only the appellate set (Ch. 2 Art. 1) is a court-adopted rule set; the
  rest of the four are statutory in Nebraska. Access and format are clean, but the one policy page
  the site links bars republishing, so the owner decides.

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
- **Review (Claude Code, Dec 28, 2026): built on kiro/rules-nv, not published.** The footer is settled: the
  Legislature's own pages say only "© Legislative Counsel Bureau."; the "All Rights Reserved" line belongs to
  nv.gov and ag.nv.gov, other hosts. The hold is about access. From the cloud, www.leg.state.nv.us refused an
  address on Dec 24 (403), and on Dec 28 refused its robots.txt to Python's default agent (401 or 403) while
  opening it for a browser-style one. A refusal means stop, so the 182 rules were not compared with the source
  and wait for the owner's decision.
- **Footer copyright wording (home/footer):** "© Legislative Counsel Bureau." — no "All Rights
  Reserved."
- **Verdict:** candidate. 3 of the 4 standard sets (civil, criminal, appellate) as one HTML
  file each on the official Legislature host; evidence is statutory. robots.txt allows
  `/CourtRules/`, the only footer policy link (a contact page) states no reuse limit, and the
  footer carries a bare "© Legislative Counsel Bureau" with no rights-reserved claim.

## OR — Oregon · verdict: terms question (appellate + UTCR; civil/criminal/evidence statutory) · read Dec 24, 2026

- **Rules page:** https://www.courts.oregon.gov/rules/Pages/default.aspx (Oregon Judicial
  Department's own host, courts.oregon.gov).
- **Sets with full current text / format:** The Rules Center lists Uniform Trial Court Rules
  (UTCR, statewide trial-court rules), Supplementary Local Court Rules, and the Oregon Rules of
  Appellate Procedure (ORAP). Of the four standard sets, only **appellate (ORAP)** is a
  court-adopted rule set here; its current text is served from a court document library at
  `/rules/ORAP/` (per-rule PDFs rendered through a SharePoint "Current and Future Rules" table).
  Oregon's **civil** procedure (ORCP) is adopted by the Council on Court Procedures and
  codified, not in this center; **criminal** procedure is statutory (ORS); **evidence** is
  statutory (Oregon Evidence Code). So civil/criminal/evidence are not present as court rules.
- **Host:** court's own (courts.oregon.gov), not a commercial publisher. (ORAP amendment
  temporary-text PDFs also live on the court host; a few cross-links point to
  oregonlegislature.gov for ORS, and to oregonlaws.org, a third-party, for ORS citations.)
- **robots.txt (courts.oregon.gov):** HTTP 200. `User-agent: *` disallows only `/_Layouts`,
  `/Style%20Library`, `/_vti_bin`, `/Pages/Search*.aspx`, `/Pages/404.aspx` and a few test
  payment/billing pages; `/rules/` and `/courts/appellate/rules/` are allowed.
- **Terms page:** footer links "Policies" → https://www.courts.oregon.gov/Pages/policies.aspx
  and "Privacy" → /Pages/privacy.aspx. Deciding words (Policies page, corrected in review): "You may not use
  or copy information on this site for commercial purposes without our written consent." The rest
  disclaims accuracy and liability.
- **Footer copyright wording (rules page):** none — the footer is Site Information / Policies /
  Privacy / Site Map / ADA, with no "© ... All Rights Reserved" line.
- **Verdict:** terms question. Only the appellate set (ORAP) is a court-adopted rule set (plus the
  statewide UTCR, not one of the four); the other three are statutory. Access is fine, but the
  Policies page bars commercial copying, so the owner decides. Note the ORAP list is JS-rendered
  (SharePoint), so an importer would read the document-library view, not static HTML.

## SC — South Carolina · verdict: blocked · read Dec 24, 2026

- **Rules page (directory link, not opened):** https://www.sccourts.org/resources/judicial-community/court-rules/
  (South Carolina Judicial Branch host, sccourts.org). Not requested — see robots below.
- **robots.txt (sccourts.org):** HTTP 200. `User-agent: *` is set to `Disallow: /`
  (`Crawl-delay: 120000`), with the comment "# No one else"; GPTBot is also fully disallowed.
  A generic nameless agent falls under `User-agent: *` and is barred from the whole site,
  including the rules path. Under the project's rules a robots ban means stop for the host: no
  rules page or other sccourts.org page was requested.
- **Sets with full current text / format:** not opened (robots ban).
- **Host:** sccourts.org is the court's own host; the SC court rules are adopted by the SC
  Supreme Court and I found no official off-site host. I did not look further after the ban.
- **Terms page:** not opened.
- **Footer copyright wording:** not opened.
- **Verdict:** blocked. The only robots.txt line for a generic agent is `Disallow: /`.
  Revisit if sccourts.org changes its robots policy.

## SD — South Dakota · verdict: partial (adoption orders only on the court host) · read Dec 24, 2026

- **Rules page:** https://ujs.sd.gov/supreme-court/rules-hearings/ (directory link) and
  https://ujs.sd.gov/supreme-court/published-rules/ (South Dakota Unified Judicial System host,
  ujs.sd.gov).
- **Sets with full current text / format:** On the court host, the "Published Rules" page lists
  only individual **rule-adoption orders / amendments** as PDFs (e.g. "Rule #26-09 ... to be
  added to SDCL Chapter 25-4A"), each tied to an SDCL chapter; the "Rules Hearings" page lists
  hearing notices and audio. Neither hosts the **consolidated current text** of the civil,
  criminal, appellate or evidence rule sets. South Dakota's rules of procedure and evidence are
  **codified into the South Dakota Codified Laws (SDCL)** and published by the Legislature at
  sdlegislature.gov (civil = SDCL Title 15, appellate = ch. 15-26A, criminal = Title 23A,
  evidence = Title 19), where they are in statute form.
- **Host:** court's own (ujs.sd.gov) for the orders, not a commercial publisher. The
  consolidated text is on the Legislature's host (sdlegislature.gov).
- **robots.txt (ujs.sd.gov):** HTTP 200, `User-agent: * / Allow: /` — everything allowed.
  robots.txt (sdlegislature.gov): HTTP 200, `User-agent: *` disallows only browser-logo SVGs,
  `/Unsupported.js` and `/pdfviewer`; statute paths allowed. But sdlegislature.gov is a
  JavaScript single-page app ("Loading...") that serves statute text through an `/api/`
  endpoint, and its "Rules" sitemap is the Administrative Rules (agency regs), not court rules.
- **Terms page:** the ujs.sd.gov footer links "Privacy Policy" and "Disclaimer" to the state
  portal (www.sd.gov ServiceNow knowledge-base articles). I did not open them: their URLs
  contain `&` (a shell chaining character disallowed in this run) and the pages are
  JS-rendered. So I did not read their deciding words.
- **Footer copyright wording (published-rules page):** "© South Dakota UJS 2026" — no "All
  Rights Reserved."
- **Verdict:** partial. The court host publishes only adoption orders/amendments, not the
  consolidated rule sets; the full text is statute-form in the SDCL on a JS-SPA Legislature
  host. I did not read the state-portal Privacy/Disclaimer pages (URLs use `&`), so the terms
  are not fully checked. Not a clean four-set candidate on the court host.


## UT — Utah · verdict: candidate · read Dec 24, 2026

- **Rules page:** https://legacy.utcourts.gov/rules/ (Utah State Courts' own host,
  legacy.utcourts.gov; this is the `ut` directory address). The main site www.utcourts.gov
  links to it as "Court Rules."
- **Sets with full current text / format:** All four standard sets, each its own set index with
  one HTML page per rule at `/rules/view.php?type=<set>&rule=<n>`, organized into Parts with
  headings, plus a "View all" single page (`viewall.php?type=<set>`):
  - Rules of Civil Procedure (urcp.php)
  - Rules of Criminal Procedure (urcrp.php)
  - Rules of Appellate Procedure (urap.php)
  - Rules of Evidence (ure.php)
  Also present: Small Claims, ADR, Juvenile, Business & Chancery, Code of Judicial
  Administration, and Rules of Professional Practice. Full current text in HTML.
- **Host:** court's own (legacy.utcourts.gov), not a commercial publisher.
- **robots.txt (legacy.utcourts.gov):** HTTP 200. `User-agent: *` disallows many paths
  including `/resources/rules/comments/` and `/resources/rules/approved/` (the amendment/comment
  areas), `*/search/*` and `/*?site=*`, but **not** `/rules/` or `/rules/view.php?type=...` —
  the path the rule pages sit on is allowed. (The main host www.utcourts.gov robots is similar
  and also allows the `/rules/`-equivalent content; its only rules-area disallows are the same
  comments/approved amendment paths.)
- **Terms page:** the rules pages' footer links only "Privacy Policy" →
  https://www.utcourts.gov/en/about/administration/privacy-policy.html (plus Contact and
  Website Comments). Deciding words: the policy "describes how the Administrative Office of the
  Courts ... collects, uses, and discloses" information — it governs data collection (cookies,
  social media) only; its one "terms of use" reference is to **external** sites ("please refer
  to the website's posted privacy policy and terms of use"). It states no limit on copying the
  rule text and claims no copyright over the court's content. No separate terms-of-use page is
  linked.
- **Footer copyright wording (rules pages):** "© 2017-2026 Utah Courts" — no "All Rights
  Reserved."
- **Verdict:** candidate. All four sets as per-rule HTML on the court's own host; robots allows
  `/rules/`; the only footer policy link (Privacy Policy) imposes no reuse limit; and the footer
  carries "© 2017-2026 Utah Courts" with no rights-reserved claim.


## VT — Vermont · verdict: vendor-hosted (full text on LexisNexis); restricted footer · read Dec 24, 2026

- **Rules page:** https://www.vtcourts.gov/attorneys/rules — "Proposed and Promulgated Rules,"
  Vermont Judiciary's own host (vtcourts.gov; same site as vermontjudiciary.org).
- **Sets with full current text / format:** The page states plainly: "All Vermont court rules
  are available through **LexisNexis**" and links advance.lexis.com (a commercial publisher).
  The court's own host posts only **Proposed Amendments** and **"Promulgated Rules Over the Last
  Two Years"** (amendment orders), not the consolidated current text of the civil, criminal,
  appellate or evidence rule sets. So the full current text is vendor-hosted; no set is a clean
  court-hosted full text.
- **Host:** the current consolidated rule text is on LexisNexis (advance.lexis.com), a
  commercial publisher. The court host (vtcourts.gov) carries only proposals and recent
  amendments.
- **robots.txt (vtcourts.gov):** HTTP 200, standard Drupal file; `/attorneys/rules` is allowed
  (disallows only `/core/`, `/profiles/`, admin/search/user/media-oembed paths and READMEs).
  Access to the court host is fine; it just does not hold the consolidated text.
- **Terms page:** footer links "Terms of Use" → https://www.vtcourts.gov/about-vermont-judiciary/terms-use
  ("Website Policies"). Deciding words: it disclaims accuracy and liability and governs linking
  ("The Judicial Branch shall not be held liable for any losses caused by reliance on the
  accuracy or reliability of this website."); its body states no copyright/reuse restriction.
- **Footer copyright wording (rules page and terms page):** "© 2026 Vermont Judiciary. All
  rights reserved." — the "All rights reserved" footer marks it **restricted** (per the run's
  added terms rule, used as in PLANS/kiro-ag-terms.md).
- **Verdict:** vendor-hosted (and restricted footer). The consolidated current rules are only
  on LexisNexis; the court host offers proposals and two years of promulgated amendments; and
  every page's footer reserves all rights, so even the amendment text is the owner's call. Not
  a candidate.

## CO — Colorado · verdict: partial (rule-change orders only on the court host) · read Dec 24, 2026

- **Rules page:** https://www.coloradojudicial.gov/supreme-court/adopted-proposed-rule-changes?status_rule_change=adopted
  (Colorado Judicial Branch host, coloradojudicial.gov). This is the `co` directory address.
- **Sets with full current text / format:** The page lists only **rule-change orders** as PDFs
  (e.g. "Rule Change 2026(16)"), each showing "rules with edits and strikethroughs, then ... the
  rules in their updated form after changes." It does not host the **consolidated current text**
  of the civil (C.R.C.P.), criminal (Crim. P.), appellate (C.A.R.) or evidence (C.R.E.) rule
  sets. Colorado's consolidated "Colorado Court Rules" are published commercially (LexisNexis),
  not on the court host.
- **Host:** court's own (coloradojudicial.gov) for the change orders. No court-hosted
  consolidated set was found.
- **robots.txt (coloradojudicial.gov):** HTTP 200, standard Drupal file. `User-agent: *`
  disallows only `/core/`, `/profiles/`, `/web.config`, admin/search/user/media-oembed paths,
  `/dockets` and `/sealed-case`; the `/supreme-court/adopted-proposed-rule-changes` path and
  `/sites/default/files/` (where the order PDFs sit) are allowed.
- **Terms page:** the page footer links no terms/copyright/privacy page — the footer is an A-Z
  Directory / Glossary / How Do I? list with a feedback form. No terms page was found linked;
  I did not find one.
- **Footer copyright wording:** none — no "© ... All Rights Reserved" line in the footer.
- **Verdict:** partial. The court host publishes only adopted/proposed rule-change orders, not
  the consolidated rule sets; the full current text is a commercial (LexisNexis) publication.
  Access to the change orders is clean (robots allows, no restrictive terms, no rights-reserved
  footer), but there is no full-text set on an official host to import.

## KS — Kansas · verdict: restricted · read Dec 24, 2026

- **Rules page:** https://kscourts.gov/Rules-Orders/Rules (Kansas Judicial Branch host,
  kscourts.gov). This is the `ks` directory address.
- **Sets with full current text / format:** The page is a searchable rule list and links the
  consolidated current adopted rules as one court PDF: "BROWSE: Rules Adopted by the Supreme
  Court (**2026 Rulebook in PDF**)" at `/KSCourts/media/KsCourts/Rules/2026-RuleBook.pdf`;
  individual rules also have their own HTML pages (e.g. "General Principles and Guidelines for
  the District Courts"). These are the Kansas Supreme Court Rules (appellate practice, district
  courts, attorney/judicial discipline, etc.). Kansas's **civil** and **criminal** procedure
  and **evidence** are statutory (Kansas Code of Civil Procedure K.S.A. ch. 60; Code of Criminal
  Procedure ch. 22; evidence in ch. 60), not separate court-rule sets, so those three sets are
  not court rules here.
- **Host:** court's own (kscourts.gov), not a commercial publisher.
- **robots.txt (kscourts.gov):** HTTP 200. `User-agent: *` has `Allow: /` with
  `Content-Signal: search=yes,ai-train=no,use=reference` (AI-training reserved; search and
  reference use allowed). Named AI-training crawlers (GPTBot, ClaudeBot, CCBot, etc.) are fully
  disallowed, but a generic nameless agent is allowed. The rules path and `/KSCourts/media/...`
  PDF path are allowed. (No 403 occurred; robots and both pages returned 200.)
- **Terms page:** footer links "Terms & Conditions" → https://kscourts.gov/Footer/Terms-Conditions
  (plus Privacy, ADA, Non-Discrimination). Deciding words (Intellectual Property section):
  "original content ... are and will remain the exclusive property of Kansas Judicial Branch."
  (The terms also say "If you disagree with any part of the terms then you do not have
  permission to access the Service.")
- **Footer copyright wording (rules page and terms page):** "Copyright © 2026 Kansas Judicial
  Branch. All Rights Reserved." — restricted.
- **Verdict:** restricted. The full current rules (2026 Rulebook PDF + per-rule
  HTML) are on the court host and a generic agent is allowed by robots, but the Terms &
  Conditions claim the site's "original content ... exclusive property of Kansas Judicial
  Branch" and the footer reserves all rights, so reuse is the owner's call.

## KY — Kentucky · verdict: vendor-hosted (statewide rules on Westlaw); restricted footer · read Dec 24, 2026

- **Rules page:** https://www.kycourts.gov/Courts/Pages/Rules-of-Practice.aspx (Kentucky Court
  of Justice host, kycourts.gov). This is the `ky` directory address.
- **Sets with full current text / format:** The directory page is **"Local Rules of Practice"**
  — county-by-county and by court level (Circuit, Family, District, Business, Court of Appeals,
  Supreme Court) **local** rules, not the statewide rule sets. For the statewide rule sets the
  page links out to "**West's Rules & Procedures**" at govt.westlaw.com/kyrules, a commercial
  publisher. So the statewide Rules of Civil Procedure (CR), Criminal Procedure (RCr),
  Appellate Procedure (RAP) and Evidence (KRE) are vendor-hosted; only local rules sit on the
  court host.
- **Host:** the statewide consolidated rule text is on Westlaw (govt.westlaw.com), a commercial
  publisher. The court host (kycourts.gov) carries only local rules of practice.
- **robots.txt (kycourts.gov):** HTTP 200. `User-Agent: *` disallows only SharePoint internal
  paths (`/_Layouts/`, `/SiteAssets/`, `/Lists/`, `/_catalogs/`, `/WorkflowTasks/`); the
  `/Courts/Pages/` rules path is allowed. Access to the court host is fine; it just does not
  hold the statewide rule sets.
- **Terms page:** footer links "Policies", "Security" and "Disclaimer" to the state portal
  (kentucky.gov/policies). I did not open the kentucky.gov disclaimer, because the statewide
  rule text is not on this host (it is on Westlaw) and the footer already reserves all rights;
  no further terms reading would change the vendor-hosted finding.
- **Footer copyright wording (rules page):** "© Kentucky Court of Justice. All rights
  reserved." — restricted.
- **Verdict:** vendor-hosted (and restricted footer). The statewide rule sets live only on
  Westlaw; the court host carries local rules under an "All rights reserved" footer. Not a
  candidate. (Matches the standing rules-a.md note that Kentucky still lacks a verified public
  statewide rules source.)

## AL — Alabama · verdict: terms question (West© print named authoritative) · read Dec 24, 2026

- **Rules page:** https://judicial.alabama.gov/Library/RulesOfCourt (Alabama Judicial System /
  State Law Library host, judicial.alabama.gov). This is the `al` directory address.
- **Sets with full current text / format:** All four standard sets, each its own set index that
  lists the rules as **one PDF per rule** on the court host (e.g.
  `/docs/library/rules/cv1.pdf`), organized into Parts with Roman-numeral headings, plus
  appendices:
  - Rules of Civil Procedure (/library/CivilProcedure)
  - Rules of Criminal Procedure (/library/CriminalProcedure)
  - Rules of Appellate Procedure (/library/AppellateProcedure)
  - Rules of Evidence (/library/RulesEV)
  Also: Expedited Civil Action, Small Claims, Juvenile, Judicial Administration, Canons, JIC,
  COJ. "All rules are in pdf format."
- **Host:** court's own (judicial.alabama.gov), not a commercial publisher — but see the terms
  note about West.
- **robots.txt (judicial.alabama.gov):** HTTP 404 — no robots file, no stated restriction on
  the `/docs/library/rules/` path where the PDFs sit.
- **Terms page:** the rules page links no separate terms/copyright page; instead it carries an
  on-page **Notice**. Deciding words: "the print version published by West© ... will be
  considered authoritative." (full sentence: "In the event of discrepancies between the
  electronic version of the Alabama Rules of Court and the print version published by West© the
  print version will be considered authoritative.") It also disclaims accuracy/timeliness and
  says the site "is not intended to replace the official version found in Code of Alabama 1975."
- **Footer copyright wording (rules pages):** "Copyright © 2026 Alabama Judicial System" — no
  "All Rights Reserved."
- **Verdict:** terms question. Access and format are clean (all four sets as per-rule PDFs on
  the court host, no robots file, no rights-reserved footer), but the court names "the print
  version published by West©" as the authoritative text and the online compilation is unofficial
  — so whether the posted PDFs carry West's editorial copyright, and whether to rely on them, is
  the owner's call. (Matches the rules-a.md note that Alabama is pending permission/extraction
  review and that some court pages point to external publishers.)

## AR — Arkansas · verdict: blocked (403 on the rules database host) · read Dec 24, 2026

- **Rules page:** https://arcourts.gov/administration/professional-programs/bar-exam/arkansas-court-rules
  (Arkansas Judiciary host, arcourts.gov; the `ar` directory address). This page is a landing
  page whose "Court Rules" link points off to the court's opinions/rules **database** at
  https://opinions.arcourts.gov/ark/cr/en/nav_date.do.
- **Sets with full current text / format:** The actual rule text is on the database host
  opinions.arcourts.gov (a Lexum/CanLII-style "nav_date" collection), not on arcourts.gov
  itself. I could not read it — see robots/403 below — so I did not confirm which sets or the
  format. The main arcourts.gov page carries only links.
- **Host:** the rule text is on opinions.arcourts.gov (court-operated database). arcourts.gov
  (reachable) holds only the landing/links.
- **robots.txt:** arcourts.gov — HTTP 200, standard Drupal, rules landing path allowed.
  opinions.arcourts.gov — HTTP 200, `User-agent: *` disallows only two specific `/icm/` item
  pages; the `/ark/cr/` rules path is **allowed** by robots. **But** my first request to the
  rules database page (https://opinions.arcourts.gov/ark/cr/en/nav_date.do) returned **HTTP 403
  Forbidden**. Under the project's rules a 403 means stop for that host: I sent opinions.arcourts.gov
  no further requests. (Arkansas is not one of the two states where one 403 stops the whole
  state, so the main arcourts.gov host was still read.)
- **Terms page:** the main arcourts.gov footer links "Policies" → https://arcourts.gov/policies
  (not opened — the rule-text host is blocked, so its terms would not change the verdict).
- **Footer copyright wording (main rules landing page):** none visible — the footer is a menu
  (Careers / Contact / Directions / Policies / Login) with no "© ... All Rights Reserved" line.
- **Verdict:** blocked. The rule text sits on opinions.arcourts.gov, which returned 403 to a
  generic agent even though its robots.txt allows the path; the block was not worked around.
  (The earlier rules-a.md note recorded a certificate error for Arkansas; on this read the
  cert was fine and the stop was a 403 on the database host.) Revisit if opinions.arcourts.gov
  stops returning 403.

**Correction, Dec 24:** Indiana is not a candidate. The courts' Online Services Terms of Use cover incourts.gov and bar automated
collection and copying; see [rules-in.md](rules-in.md). The row below was written before that page was found.

## IN — Indiana · verdict: candidate · read Dec 24, 2026

- **Rules page:** https://rules.incourts.gov/Content/index.htm ("Indiana Rules of Court"),
  linked from the Indiana Judicial Branch site (www.in.gov/courts) under "Court Rules." The `in`
  directory address (https://rules.incourts.gov/) is a JS app shell, but the actual rule content
  lives at static `/Content/...` pages. (On this read the host loaded cleanly; the earlier
  rules-a.md certificate error did not recur.)
- **Sets with full current text / format:** All four standard sets, each a set index listing
  **one HTML page per rule** (`/Content/<set>/rule<n>/current.htm`), organized into Parts with
  Roman-numeral headings, with a "current as of August 1, 2026" note, plus whole-set **Word and
  PDF downloads** per set (e.g. `/pdf/PDF - Trial/trial.pdf`):
  - Trial Procedure = civil (/Content/trial/)
  - Criminal Procedure (/Content/criminal/)
  - Appellate Procedure (/Content/appellate/)
  - Evidence (/Content/evidence/)
  Many more sets listed (ADR, Small Claims, Jury, Admin, Admission & Discipline, etc.).
- **Host:** court's own (rules.incourts.gov / Indiana Office of Judicial Administration), not a
  commercial publisher.
- **robots.txt (rules.incourts.gov):** HTTP 404 — no robots file, no stated restriction on the
  `/Content/` path where the rule pages and the PDF/Word downloads sit. (The parent portal
  www.in.gov robots.txt has no Disallow for a generic agent either.)
- **Terms page:** the rule-content pages (rules.incourts.gov) link no terms/copyright page of
  their own; their footer is the OJA mailing address and "courts.in.gov." The parent courts
  site (in.gov/courts) footer links "Privacy" → http://www.in.gov/core/privacy.html (the state
  portal privacy policy). I did not find a terms page that restricts copying the rule text
  linked on the rule host.
- **Footer copyright wording (rule pages):** none — the footer carries only "Indiana Office of
  Judicial Administration / 251 N. Illinois Street ... Indianapolis, IN 46204" with no "© ...
  All Rights Reserved" line.
- **Verdict:** candidate. All four sets as per-rule HTML (plus whole-set PDF/Word) on the
  court's own host; no robots file restricts the `/Content/` path; the rule host links no terms
  page limiting reuse and carries no rights-reserved footer.

## CT — Connecticut · verdict: restricted · read Dec 24, 2026

- **Rules page:** https://www.jud.ct.gov/pb.htm ("Court Rules — Connecticut Practice Book, Code
  of Evidence and Probate Court Rules of Procedure"), CT Judicial Branch host (jud.ct.gov). The
  `ct` directory address. (On this read jud.ct.gov loaded cleanly; the earlier rules-a.md TLS
  handshake failure did not recur; certificate checks were not disabled.)
- **Sets with full current text / format:** Full current text on the court host as whole-set
  PDFs:
  - **2026 Connecticut Practice Book** — one PDF (`/Publications/PracticeBook/PB.pdf`). This
    single compilation holds the Superior Court rules (civil/criminal), the Rules of Appellate
    Procedure and the Rules of Professional Conduct — i.e. civil + criminal + appellate.
  - **Connecticut Code of Evidence, 2023 Edition** — one PDF (`/Publications/Code2023.pdf`) =
    evidence.
  So all four standard sets are present, but as two consolidated PDFs (one Practice Book PDF +
  one Code of Evidence PDF), not per-rule files.
- **Host:** court's own (jud.ct.gov), not a commercial publisher.
- **robots.txt (jud.ct.gov):** HTTP 200. `User-agent: *` disallows only a short list of
  specific pages/PDFs (none of them the Practice Book or Code of Evidence); AI-training/scraper
  bots (GPTBot, ClaudeBot, CCBot, etc.) are fully blocked, but a generic nameless agent is
  allowed, and `/Publications/PracticeBook/PB.pdf` and `/Publications/Code2023.pdf` are allowed.
- **Terms page:** no separate terms page — the rules page itself carries a "Copyright Statement
  and Disclaimer." Deciding words: "The Official Connecticut Practice Book is copyrighted by the
  Secretary of the State." (and: "The explanatory notes, commentaries ... histories and tables
  may not be reproduced in any form or distributed without the express written permission of the
  State of Connecticut Judicial Branch."). Discrepancies defer to the print version.
- **Footer copyright wording:** the operative copyright claim is the on-page statement above
  (no separate "All Rights Reserved" footer line was shown).
- **Verdict:** restricted. The full current rules (Practice Book PDF + Code of
  Evidence PDF) are on the court host and a generic agent is allowed by robots, but the court
  expressly states the Practice Book "is copyrighted by the Secretary of the State" and that the
  notes/commentaries/histories/tables "may not be reproduced ... without ... express written
  permission." Reuse is the owner's call (the promulgated rule text vs the copyrighted
  apparatus).

## NH — New Hampshire · verdict: blocked · read Dec 24, 2026

- **Rules page (not opened):** the NH Judicial Branch publishes the court rules on
  courts.nh.gov (no verified directory link is in data/rules-z-links.json for `nh`). I did not
  open the rules page — see robots/403 below.
- **robots.txt (www.courts.nh.gov):** my first request, to robots.txt itself, returned **HTTP
  403 Forbidden**. Under the project's rules a 403 means stop for that host: I sent courts.nh.gov
  no further requests of any kind (no rules page, no other page, no subdomain). (New Hampshire
  is not one of the two states where one 403 stops the whole state, but the only official host
  for NH court rules is courts.nh.gov.)
- **Sets with full current text / format:** not opened (403).
- **Host:** courts.nh.gov is the court's own host; NH's court rules (Rules of Civil/Criminal
  Procedure, Rules of the Supreme Court incl. appellate, Rules of Evidence) are adopted by the
  NH Supreme Court. The Legislature's site publishes the RSA (statutes), not court rules.
- **Terms page:** not opened.
- **Footer copyright wording:** not opened.
- **Verdict:** blocked. The court host returned 403 to a generic agent on robots.txt; the block
  was not worked around. Revisit if courts.nh.gov stops returning 403.

## NJ — New Jersey · verdict: blocked · read Dec 24, 2026

- **Rules page (not read):** the NJ Judiciary publishes the "Rules Governing the Courts of the
  State of New Jersey" on njcourts.gov. I requested
  https://www.njcourts.gov/attorneys/rules-of-court and it returned **HTTP 403 Forbidden**.
- **robots.txt (www.njcourts.gov):** HTTP 200, standard Drupal file; the rules path is not
  disallowed. Access was allowed by robots, but the rules page itself 403'd.
- **Stop for the state:** under this run's rule, one 403 on a New Jersey state host means stop
  for the whole state. After the 403 I sent no further requests to any NJ state host.
- **Sets with full current text / format:** not read (403). (New Jersey's court rules are a
  single unified body — Part I general, Part II appellate, Part III criminal, Part IV civil,
  plus the Rules of Evidence — adopted by the NJ Supreme Court.)
- **Host:** njcourts.gov is the court's own host.
- **Terms page:** not opened.
- **Footer copyright wording:** not opened.
- **Verdict:** blocked. The rules page returned 403 to a generic agent; per the New Jersey stop
  rule, no further NJ state host was requested. Revisit if njcourts.gov stops returning 403.

## NM — New Mexico · verdict: blocked (403 on the official rules host) · read Dec 24, 2026

- **Rules page:** the NM Judiciary site (nmcourts.gov) has no court-rules section in its
  navigation (it offers Forms & Files, Resources, etc., not the rule text). New Mexico's court
  rules are the NMRA (New Mexico Rules Annotated), the official publication of the **New Mexico
  Compilation Commission** at **nmonesource.com** ("New Mexico One Source of Law").
- **Sets with full current text / format:** not read — the official rules host 403'd (below).
  (New Mexico's rule sets include Rules of Civil Procedure for the District Courts, Rules of
  Criminal Procedure, Rules of Appellate Procedure and Rules of Evidence, all compiled in the
  NMRA.)
- **Host:** the official rules publisher is nmonesource.com (Compilation Commission, a Lexum/
  CanLII-style platform — same software as Arkansas). nmcourts.gov (reachable) does not host the
  rule text.
- **robots.txt:** nmcourts.gov — HTTP 200 but empty (0 bytes), no restriction. nmonesource.com
  — HTTP 200, `User-agent: *` disallows only a few specific `/icm/` item pages; the rules nav is
  allowed by robots. **But** my first request to the rules navigation
  (https://nmonesource.com/nmos/en/nav.do) returned **HTTP 403 Forbidden**. Under the project's
  rules a 403 means stop for that host: nmonesource.com got no further requests. (New Mexico is
  not one of the two states where one 403 stops the whole state, so nmcourts.gov was still read.)
- **Terms page:** not reached for the rules host (403). On nmcourts.gov the footer is the policy
  itself (see below); no separate terms page was opened because that host does not carry the
  rule text.
- **Footer copyright wording (nmcourts.gov):** "© 2026 New Mexico Judicial Branch. All rights
  reserved." (nmcourts.gov does not host the rules; the rules host nmonesource.com was blocked
  before any footer could be read).
- **Verdict:** blocked. The official rule text host (nmonesource.com) returned 403 to a generic
  agent though robots allowed the path; the block was not worked around, and the court site does
  not carry the rule text. Revisit if nmonesource.com stops returning 403.

## DC — District of Columbia · verdict: blocked · read Dec 24, 2026

- **Rules page (directory link, not opened):** https://www.dccourts.gov/superior-court/superior-court-resources/rules-of-the-superior-court/
  (DC Courts host, dccourts.gov). Not requested — see robots/403 below.
- **robots.txt (www.dccourts.gov):** my first request, to robots.txt itself, returned **HTTP
  403 Forbidden**. Under the project's rules a 403 means stop for that host: I sent dccourts.gov
  no further requests of any kind (no rules page, no other page, no subdomain).
- **Sets with full current text / format:** not opened (403). (DC's rule sets include the
  Superior Court Rules of Civil Procedure and of Criminal Procedure and the DC Court of Appeals
  Rules; DC does not have a separate adopted evidence code — DC follows common-law/federal
  evidence principles.)
- **Host:** dccourts.gov is the courts' own host; I found no official off-site host for DC court
  rules and did not probe further after the 403.
- **Terms page:** not opened.
- **Footer copyright wording:** not opened.
- **Verdict:** blocked. The court host returned 403 to a generic agent on robots.txt; the block
  was not worked around. Revisit if dccourts.gov stops returning 403.

## IL — Illinois Supreme Court Rules (civil, criminal, appellate) · verdict: candidate · read Dec 24, 2026

- **Rules page:** https://www.illinoiscourts.gov/rules/supreme-court-rules/ (Illinois Courts'
  own host, illinoiscourts.gov). The `il` directory address. (Illinois **evidence** rules are
  already on the site, imported Dec 22, 2026 via `fetch_rules_a_il.py`; this row covers the
  civil, criminal and appellate Supreme Court Rules.)
- **Sets with full current text / format:** The Supreme Court Rules index lists every rule by
  Article, each rule linking to a court **resource** (`/resources/<uuid>/file`) that redirects
  to the signed PDF of that rule (one PDF per rule), with the amendment/effective-date note
  beside it. The relevant Articles:
  - **Civil:** Article II "Rules on Civil Proceedings in the Trial Court" and Article III
    "Civil Appeals Rules."
  - **Criminal:** Article IV "Rules on Criminal Proceedings in the Trial Court," Article V
    (traffic/misdemeanor/ordinance) and Article VI "Appeals in Criminal Cases, Post-Conviction
    Cases, & Juvenile Court Proceedings."
  - **Appellate:** Article III (civil appeals) and Article VI (criminal appeals), plus the
    general Article I rules on documents/service that apply in reviewing courts.
  (Illinois has no separate "Rules of Civil Procedure" set — trial practice is in the Supreme
  Court Rules plus the Code of Civil Procedure statute; the Supreme Court Rules are the
  court-adopted set.) Format is the same per-rule signed-PDF mechanism already used for the IL
  evidence import on the site.
- **Host:** court's own (illinoiscourts.gov); the rule PDFs are served from the court's own
  Azure storage (`ilcourtsaudio.blob.core.windows.net`) via the court's `/resources/<uuid>/file`
  redirect. (Per the site's Dec 22 IL-evidence note, that storage root returns 401 to robots.txt
  but the court-linked rule PDFs are publicly accessible without credentials; I did not
  re-request the storage root here.)
- **robots.txt (illinoiscourts.gov):** HTTP 200. `User-agent: *` is `Allow: /` with only
  `/antilles/`, `/App_Code/`, `/Bin/` disallowed; the `/rules/` index and `/resources/` paths
  are allowed.
- **Terms page:** the rules page links no terms/copyright/privacy page in its footer (only
  Public / Judges / Lawyers / Media / Translate / Feedback / Email Updates / Accessibility). I
  searched the page and found no "copyright," "terms of use," "privacy policy" or "all rights
  reserved" text. (Matches the site's own Dec 22 note: "No restriction on reuse of judicial
  rules appeared on the index.") So no terms page was found linked.
- **Footer copyright wording:** none — no "© ... All Rights Reserved" line appears on the page.
- **Verdict:** candidate. The civil, criminal and appellate Supreme Court Rules are on the
  court's own host as per-rule PDFs reached through the court's resource redirect; robots allows
  the `/rules/` and `/resources/` paths; and the page carries no copyright claim, no terms page
  and no rights-reserved footer. (Evidence is already imported, so this completes the four sets
  for Illinois.)

---

# Ranking of candidates (best first)

Candidates (full current text on an official host, robots allows the path, terms + footer
impose no limit): **UT, IL, NV, MT** (IN was removed Dec 24: its terms bar automated collection). (Not candidates: terms question AL, NE, OR; restricted KS, CT;
partials CO, SD; vendor-hosted VT, KY; blocked SC, NH, NJ, NM, DC, AR.)

Ranked by: number of sets, how cleanly the format splits into rules, then state size.

1. **Indiana (IN)** — 4 sets (Trial=civil, Criminal, Appellate, Evidence). Cleanest split:
   one HTML page per rule (`/Content/<set>/rule<n>/current.htm`) **and** a whole-set Word + PDF
   download per set. Large state (~6.9M). Court host, no robots file, no terms/rights-reserved.
2. **Utah (UT)** — 4 sets (URCP, URCrP, URAP, URE). Per-rule HTML (`view.php?type=X&rule=N`)
   plus a single "view all" page per set. Large state (~3.4M). Court host, robots allows
   `/rules/`, Privacy-only policy, no rights-reserved footer. (Per-rule URLs use `&`, so an
   importer on this machine would read the `viewall.php?type=<set>` page, which has no `&`.)
3. **Illinois (IL)** — effectively 4 (civil Art. II/III, criminal Art. IV–VI, appellate
   Art. III/VI here; **evidence already on the site**). One signed PDF per rule, reached through
   the court's `/resources/<uuid>/file` redirect. Largest of the five (~12.5M). Court host, robots
   allows `/rules/` and `/resources/`, no terms page, no rights-reserved footer. Ranked below
   IN/UT because the index is ASP.NET-rendered (rule list + resource UUIDs must be parsed from
   the `?a=<article>` pages) and the text is in PDFs, not HTML.
4. **Nevada (NV)** — 3 sets (NRCP, NRCrP, NRAP; evidence is statutory). One big HTML file per
   set on the Legislature (LCB) host; rules split internally by "Rule N." headers and `[...]`
   history notes. ~3.2M.
5. **Montana (MT)** — 3 sets (civil, appellate, evidence; no court criminal-rule set). One PDF
   per set on the court host; rules split internally. Small state (~1.1M).

# Top three — how to split the rules (for an importer)

## 1. Indiana — rules.incourts.gov
- **Rule boundary / heading:** each rule is its own page `/Content/<set>/rule<id>/current.htm`
  (ids like `rule1`, `rule3-1`, `rule4-11`; evidence `rule101`). The page's first content line
  is the heading "Rule N. Title" (e.g. "Rule 101. Scope"). The set index
  (`/Content/<set>/default.htm`) lists every rule link grouped under Part headings
  (Roman numerals, e.g. "I. Scope of Rules").
- **Rule text:** plain paragraphs after an "Effective <date>" line; subsections carry labels
  "(a)", "(b)", "(1)", "(A)" with their own run-in sub-headings in evidence.
- **History notes:** a "Version History" table at the foot (columns Effective / Obsolete /
  Amended) links prior-version pages (`/<id>/<mm-dd-yyyy>.htm`) and the amending order PDF on
  in.gov. A whole-set "Updated, Effective <date>" line sits on the set index.
- **Committee comments:** not shown as a block on these current-rule pages (Indiana's comments,
  where they exist, are in the amending orders). An importer takes heading + body; drop the
  Version History table and the site chrome. Whole-set Word/PDF downloads
  (`/pdf/PDF - <Set>/<set>.pdf`, `/docx/DOCX - <Set>/<set>.docx`) are an alternative source.

## 2. Utah — legacy.utcourts.gov
- **Rule boundary / heading:** on the per-set "view all" page (`viewall.php?type=<set>`), each
  rule begins with a bold "Rule N. Title." line; the set index (`<set>.php`) groups rules under
  Part headings. (The per-rule page is `view.php?type=<set>&rule=N`.)
- **Rule text:** after a "Rule printed on <date> ... Go to .../rules for current rules" line and
  an "Effective: <date>" line, the body uses "(a)", "(b)", "(1)", "(A)" labels (criminal uses
  the expanded "(b)(1)(A)" style).
- **History notes:** amendment info appears inline as the "Effective:" date and, in evidence,
  as trailing "Amended effective <date>, pursuant to ..." lines.
- **Committee comments:** an "Advisory Committee Notes" (civil/appellate) or "2011 Advisory
  Committee Note." + "Original Advisory Committee Note." (evidence) block follows the rule text;
  appellate notes carry an "Adopted <year>" marker. An importer keeps heading + body and must
  decide whether to keep the Advisory Committee Notes; drop the "Rule printed on ..." line and
  the "Only currently active rules are being displayed" banner.

## 3. Illinois — illinoiscourts.gov (Supreme Court Rules)
- **Rule boundary / heading:** the Article listing (`?a=<article>`, e.g. `a=ii` civil, `a=iv`
  criminal, `a=iii` appellate) is an ASP.NET table pairing a rule number
  (`lblRuleNum_<n>` → "Rule 101") with a resource link `/resources/<uuid>/file`. Each resource
  is one PDF whose first line is "Rule N. Title".
- **Rule text:** PDF body with "(a)", "(b)", "(1)" labels; the PDF is digitally signed by the
  Reporter of Decisions (a signature block appears in the extracted text and should be dropped).
- **History notes:** a single "Amended effective <date>; amended <date>, eff. <date>; ..." line
  after the rule body lists the full amendment chain.
- **Committee comments:** a "Committee Comments" section (with "(Revised <date>)") and sometimes
  a separate "Commentary" block follow the history line. An importer parses the PDF per rule,
  keeps heading + body (+ optionally the committee comments), and drops the Reporter's digital-
  signature text and page running heads ("-2-"). Evidence is already imported by the same
  signed-PDF mechanism (`fetch_rules_a_il.py`).

---

# Summary

**Counts by verdict (20 jurisdictions):**
- candidate — 4: MT, NV, UT, IL (IN was removed Dec 24, see its row)
- terms question — 3: AL (West print named authoritative), NE (linked policies bar republishing; appellate only), OR (no
  commercial copying; ORAP + UTCR only)
- restricted — 2: KS (terms claim ownership, "All Rights Reserved"), CT (Practice Book "copyrighted by the Secretary of
  the State")
- partial — 2: CO (rule-change orders only), SD (adoption orders only)
- vendor-hosted — 2: VT (LexisNexis; also "All rights reserved" footer), KY (Westlaw; also "All
  rights reserved" footer)
- blocked — 6: SC (robots `Disallow: /`), AR (403 on opinions.arcourts.gov), NH (403), NJ (403,
  state stop), NM (403 on nmonesource.com), DC (403)

**Ranked candidates (sets · format · address):**
1. IN · 4 sets (civil/criminal/appellate/evidence) · per-rule HTML + whole-set Word/PDF ·
   https://rules.incourts.gov/Content/index.htm
2. UT · 4 sets · per-rule HTML (+ per-set "view all") ·
   https://legacy.utcourts.gov/rules/
3. IL · 3 here + evidence already on site · per-rule signed PDFs via `/resources/<uuid>/file` ·
   https://www.illinoiscourts.gov/rules/supreme-court-rules/
4. NV · 3 sets (civil/criminal/appellate; evidence statutory) · one HTML file per set ·
   https://www.leg.state.nv.us/CourtRules/
5. MT · 3 sets (civil/appellate/evidence; no criminal rule set) · one PDF per set ·
   https://courts.mt.gov/Courts/rules/

**Terms question and restricted, with the exact deciding words:**
- **AL** — "the print version published by West© ... will be considered authoritative." (full:
  "In the event of discrepancies between the electronic version of the Alabama Rules of Court and
  the print version published by West© the print version will be considered authoritative.")
- **NE** — "You may not republish the content from this Site on another website ... without our permission."
  (state portal policies, linked from the court's footer)
- **OR** — "You may not use or copy information on this site for commercial purposes without our written consent."
- **KS** — "original content ... are and will remain the exclusive property of Kansas Judicial
  Branch." (+ footer "Copyright © 2026 Kansas Judicial Branch. All Rights Reserved.")
- **CT** — "The Official Connecticut Practice Book is copyrighted by the Secretary of the State."
  (+ "The explanatory notes, commentaries ... histories and tables may not be reproduced in any
  form or distributed without the express written permission of the State of Connecticut
  Judicial Branch.")

**Also restricted by footer wording** (not candidates): VT and KY carry "All rights reserved"
footers; their rule text is vendor-hosted (LexisNexis / Westlaw).

**Unfinished / uncertain:**
- SD: I could not read the state-portal Privacy/Disclaimer pages (www.sd.gov URLs use `&`, a
  shell chaining character disallowed this run); the SDCL full text is on a JS-SPA Legislature
  host served through an `/api/`. Recorded as partial on the court host.
- OR: the current ORAP list is a JS-rendered SharePoint document-library view, so the per-rule
  PDF URLs were not enumerated from static HTML.
- NV: reached via the Legislative Counsel Bureau host after the nvcourts.gov self-help subdomain
  403'd on robots; I stopped for nvcourts.gov and used the separate official LCB host.
- AR / NM: the official rule-text hosts (opinions.arcourts.gov, nmonesource.com — same Lexum
  platform) return 403 to a generic agent although robots allows the path; recorded blocked,
  not worked around.
- Utah per-rule URLs (`view.php?type=X&rule=N`) and some state-portal pages use `&`, a shell
  chaining character disallowed this run, so they could not be fetched directly; where that
  mattered I used the `&`-free equivalent (UT `viewall.php?type=<set>`, IL
  `/resources/<uuid>/file`).

**Owner's decision (Dec 24):** official state court rules and regulations may be used where the site doesn't clearly allow reuse
but doesn't forbid it for a free site; ask again if the site ever charges or carries ads. OR can be built (appellate rules). NE
(its policies bar republishing) and AL (West's print edition is the authoritative one) stay link-only. Sites that block
automated tools, reserve all rights or bar republishing stay out.

**Claude's review (Dec 24):** opened robots.txt, the rules pages, their footers and the policy pages they link for IN, UT, IL,
NV, MT, NE and OR. The first five match the rows above. NE and OR changed from partial to terms question: the first check had
missed the deciding words on both policy pages. The other rows were not rechecked. KS and CT name Claude's crawler in the
robots.txt bans quoted above, which is one more reason not to build them. "Candidate" means no limit was found on the pages
opened, not that a licence was given: the rule text itself is imported as government edicts, as for the states already built.

**Second terms check (Dec 24):** after Indiana's separate courts terms page was found, looked for one for IL, NV, MT and OR: home
pages, policy links, the IL and MT sitemaps, and one web search each for IL, NV and MT. None was found beyond the pages already listed.
