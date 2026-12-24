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
