# State administrative code and register terms (reuse check only)

KIRO TASKS item 2 (`kiro/state-admin-terms`). **Check only:** no adapters, no code-text downloads, no data
files, no site changes. This file records what the terms, copyright or disclaimer page and `robots.txt` of each
state's official administrative-code and register sites actually say about reuse.

How this was done (Kiro rules and the skill's sourcing/robots/licensing rules bind it):

- One generic user agent, no name or email; requests spaced out; one page at a time.
- A 403, captcha, login or robots ban: noted, that host sent no more requests of any kind, and moved on. No
  block was worked around.
- Only what was seen on a page actually opened is recorded. "not opened" or "I did not find" otherwise.
- No guessing at terms. Silence is not permission: with no terms page, the verdict is **unclear** and says so.
- Hosts the two earlier files (`PLANS/duet-state-admin-codes.md`, `ops/state-admin-codes.csv`) already recorded
  as blocked or do-not-fetch (AI-crawler bans, `Disallow: /`, HTTP 403, vendor-hosted) were **not re-fetched**;
  their rows carry that earlier record and no new request was made to them. This file adds the reuse-terms reading
  that those files left as "Not reviewed" for the states still open.

**Verdicts:** `clear reuse` (a terms/disclaimer page grants reuse, e.g. "may be copied"); `unclear` (no terms page,
or the terms page is silent on reuse); `restricted` ("All rights reserved" or a reuse limit); `blocked` (403,
captcha, login, or a `robots.txt` ban reaching the code path for a generic agent); `vendor-hosted` (the official
text is on a commercial vendor's site or sold, so link-only).

Dates are the date each page was read.

## Table

| ST | Code address | Register address | Terms page address | Deciding words (exact, <15 words) | robots.txt on the code path (generic agent) | Verdict | Date read |
|---|---|---|---|---|---|---|---|
| FL | https://www.flrules.org/ | https://www.flrules.org/ | none found (landing-page footer only) | "Copyright @ 2010 State of Florida Department of State" | allows (only a few specific notice files disallowed) | unclear | 2026-12-23 |
| IN | https://iar.iga.in.gov/code/current | https://iar.iga.in.gov/ | not opened (code page is a JS app; no terms page found) | I did not find | allows (request-rate for named search engines only; no Disallow) | unclear | 2026-12-23 |
| VA | https://law.lis.virginia.gov/admincode/ | https://register.dls.virginia.gov/ | https://law.lis.virginia.gov/admincode/ (page footer) | "Copyright Commonwealth of Virginia,. All rights reserved." | allows; Crawl-delay 10 for `*`; only GPTBot disallowed | restricted | 2026-12-23 |
| DE | https://regulations.delaware.gov/AdminCode/ | https://regulations.delaware.gov/register/ | not opened (pages returned no readable text; no terms page found) | I did not find | allows (empty robots.txt) | unclear | 2026-12-23 |
| OR | https://secure.sos.state.or.us/oard/ruleSearch.action | https://sos.oregon.gov/archives/Pages/oregon_bulletin.aspx | https://sos.oregon.gov/Pages/terms-and-conditions.aspx | "provided \"as is\" and without warranties of any kind" | code host robots unknown (earlier file: HTTP 426) | unclear | 2026-12-23 |
| ID | https://adminrules.idaho.gov/rules/current/ | https://adminrules.idaho.gov/bulletin/ | https://adminrules.idaho.gov/rules/current/ (page footer) | "2026 Division of Financial Management. All rights reserved." | no robots.txt (404) | restricted | 2026-12-23 |
| MO | https://www.sos.mo.gov/adrules/csr/csr | https://www.sos.mo.gov/adrules/moreg/moreg | none found (Internet Privacy Policy only; no terms/reuse page) | I did not find | allows (disallows only /BusinessEntity/, /utility/Tiff2PDFKit/, death certs) | unclear | 2026-12-23 |
| KS | https://rules.ks.gov/ | https://sos.ks.gov/publications/kansas-register.html | not opened (rules.ks.gov is a JS app; no terms page found) | I did not find | allows (rules.ks.gov: `Disallow:` empty) | unclear | 2026-12-23 |
| NM | https://www.srca.nm.gov/nmac-home/ | https://www.srca.nm.gov/new-mexico-register/ | https://www.srca.nm.gov/nmac-home/ (page footer) | "Copyright 2025. All Rights Reserved." | allows (`Disallow:` empty) | restricted | 2026-12-23 |
| ND | https://www.ndlegis.gov/agency-rules/north-dakota-administrative-code | https://www.ndlegis.gov/agency-rules/administrative-code-supplements | https://www.ndlegis.gov/disclaimer (accuracy and privacy only; silent on reuse) | I did not find | allows (standard Drupal robots; code path not disallowed) | unclear | 2026-12-23 |
| WV | https://apps.sos.wv.gov/adlaw/csr/ | https://apps.sos.wv.gov/adlaw/register/ (earlier: HTTP 403, not fetched) | none found (no terms/copyright statement on the CSR search page) | I did not find | allows (code path /adlaw/csr/ not disallowed) | unclear | 2026-12-23 |
| MI | https://ars.apps.lara.state.mi.us/AdminCode/AdminCode | https://ars.apps.lara.state.mi.us/MiRegister/Issues | none found (code page shows only an accessibility note) | I did not find | no robots.txt (404) | unclear | 2026-12-23 |
| NE | https://rules.nebraska.gov/ | same site | not opened (JS app; no terms page found) | I did not find | allows (`Disallow:` empty) | unclear | 2026-12-23 |
| MT | https://rules.mt.gov/ | same site | not opened (JS app; no terms page found) | I did not find | allows (`Disallow:` empty) | unclear | 2026-12-23 |
| MD | https://dsd.maryland.gov/Pages/COMARHome.aspx (text host: regs.maryland.gov) | https://dsd.maryland.gov/Pages/MarylandRegister.aspx | https://dsd.maryland.gov/Pages/COMARHome.aspx (page text) | "the printed version of COMAR is the official and enforceable text" | allows (dsd: disallows only SharePoint internals) | unclear | 2026-12-23 |
| RI | https://rules.sos.ri.gov/ | same site | login gate at the code root (RICR Login); no terms page found | "RICR Login / Please sign in" | no robots.txt (404) | blocked | 2026-12-23 |
| CT | https://eregulations.ct.gov/eRegsPortal/ | same site | not opened (earlier record: F5 bot-protection script on every page) | not opened (bot protection; no further requests) | not read (bot protection) | blocked | 2026-12-22 (earlier record) |
| SC | https://www.scstatehouse.gov/coderegs/statmast.php | https://www.scstatehouse.gov/state_register.php | https://www.scstatehouse.gov/coderegs/statmast.php (DISCLAIMER) | "may be copied from this website ... without need for permission" | allows (code path /coderegs/ not disallowed) | clear reuse | 2026-12-23 |
| IA | https://www.legis.iowa.gov/law/administrativeRules | https://www.legis.iowa.gov/law/administrativeRules/bulletinSupplementListings | https://www.legis.iowa.gov/law/disclaimer | "The image may not be copied, reproduced, distributed, or otherwise used" (images only) | allows (disallows only /chambers/) | unclear | 2026-12-23 |
| AL | https://admincode.legislature.state.al.us/ | same site | not opened (JS app; no readable text; no terms page found) | I did not find | no robots.txt readable (JS app returned) | unclear | 2026-12-23 |
| AR | https://sos.arkansas.gov/rules-regulations/ | https://sos.arkansas.gov/rules-regulations/arkansas-register/ | https://sos.arkansas.gov/rules-regulations/ (page footer) | "© Arkansas Secretary of State. All Rights Reserved." | allows ("Crawling welcome"; `*` Crawl-delay 5; only /wp-login.php disallowed) | restricted | 2026-12-23 |
| HI | https://ltgov.hawaii.gov/the-office/administrative-rules/ | none (notices in newspapers) | https://ltgov.hawaii.gov/the-office/administrative-rules/ (page footer; the rules are on department sites) | "Copyright © 2026, State of Hawaii. All rights reserved." | allows (disallows only /wp-admin/) | restricted | 2026-12-23 |
| NV | https://www.leg.state.nv.us/NAC/ | https://www.leg.state.nv.us/Register/ | https://www.leg.state.nv.us/NAC/ (NAC cover page) | "Copyright © by State of Nevada All rights reserved." | allows (code path /NAC/ not disallowed) | restricted | 2026-12-23 |
| SD | https://sdlegislature.gov/Rules/Administrative | https://sdlegislature.gov/Rules/Register | not opened (JS app; no terms page found) | I did not find | allows (/Rules/ not disallowed; a Rules.xml sitemap is listed) | unclear | 2026-12-23 |
| MN | https://www.revisor.mn.gov/rules/ | https://mn.gov/admin/bookstore/register.jsp | https://www.revisor.mn.gov/rules/info/ ("Fair Use") | "does not authorize further dissemination of this material for sale or any commercial purpose" | allows (disallows only /alpha/, /beta/, some search scripts) | restricted | 2026-12-23 |
| KY | https://apps.legislature.ky.gov/law/kar/titles.htm | https://apps.legislature.ky.gov/law/kar/registertoc.htm | https://apps.legislature.ky.gov/law/kar/titles.htm (page footer); the Disclaimer page is silent on reuse | "Copyright © 2024 Kentucky Legislative Research Commission All rights reserved" | no robots.txt (404) | restricted | 2026-12-23 |
| LA | https://www.doa.la.gov/doa/osr/louisiana-administrative-code/ | https://www.doa.la.gov/doa/osr/louisiana-register/ | earlier direct read (CSV): site disclaimer covers only outside links | earlier record: "disclaimer covers only outside links" | no robots.txt | unclear | 2026-12-22 (earlier record) |
| NC | https://www.oah.nc.gov/rules-division/north-carolina-administrative-code | https://www.oah.nc.gov/rules-division/north-carolina-register | https://www.nc.gov/disclaimer-terms-use (linked from the OAH site) | "for non-commercial use, provided they are copied and distributed without alteration" | no robots.txt (reports.oah.state.nc.us host) | restricted | 2026-12-23 |
| NH | https://gc.nh.gov/rules/ | https://gc.nh.gov/rules/ | none found (rules page footer + informational note only) | "© Copyright 2026 State Of New Hampshire" | allows (`*` Crawl-delay 11; no Disallow) | unclear | 2026-12-23 |
| AK | https://www.akleg.gov/basis/aac.asp | https://aws.state.ak.us/OnlinePublicNotices/ | not opened (earlier record: robots.txt names Claude and other AI crawlers) | not opened (AI crawlers named not allowed) | AI crawlers named not allowed (do not fetch) | blocked | 2026-12-22 (earlier record) |
| CO | https://www.sos.state.co.us/CCR/Welcome.do | https://www.sos.state.co.us/CCR/RegisterHome.do | not opened (earlier record: robots.txt names Claude and other AI crawlers) | not opened (AI crawlers named not allowed) | AI crawlers named not allowed (do not fetch) | blocked | 2026-12-22 (earlier record) |
| GA | https://rules.sos.ga.gov/ | none (agencies give notice) | not opened (earlier record: robots.txt closes the site to a long crawler list) | not opened (crawler list closed) | long crawler list disallowed (do not fetch) | blocked | 2026-12-22 (earlier record) |
| WA | https://app.leg.wa.gov/wac/ | https://lawfilesext.leg.wa.gov/law/wsr/ | not opened (earlier record: app.leg.wa.gov robots.txt answers HTTP 403) | not opened (robots.txt 403) | robots.txt returns HTTP 403 (do not fetch) | blocked | 2026-12-22 (earlier record) |
| OH | https://codes.ohio.gov/ohio-administrative-code | https://www.registerofohio.state.oh.us/ | not opened (earlier record: robots.txt `Disallow: /`) | not opened (`User-agent: * Disallow: /`) | `Disallow: /` (do not fetch) | blocked | 2026-12-21 (earlier record) |
| PA | https://www.pacodeandbulletin.gov/ | https://www.pacodeandbulletin.gov/ | not opened (earlier record: robots.txt `Disallow: /`) | not opened (`User-agent: * Disallow: /`) | `Disallow: /` (do not fetch) | blocked | 2026-12-21 (earlier record) |
| AZ | https://azsos.gov/rules/arizona-administrative-code | https://azsos.gov/rules/arizona-administrative-register | not opened (earlier record: HTTP 403) | not opened (HTTP 403) | not read (host returned 403) | blocked | 2026-12-22 (earlier record) |
| ME | https://www.maine.gov/sos/cec/rules/rules.html | https://www.maine.gov/sos/cec/rules/notices.html | not opened (earlier record: HTTP 403) | not opened (HTTP 403) | not read (host returned 403) | blocked | 2026-12-22 (earlier record) |
| MS | https://www.sos.ms.gov/regulation-enforcement/administrative-procedures | same site | not opened (earlier record: HTTP 403) | not opened (HTTP 403) | not read (host returned 403) | blocked | 2026-12-22 (earlier record) |
| OK | https://rules.ok.gov/code | https://rules.ok.gov/registers | not opened (earlier record: HTTP 403; robots carries content-signal) | not opened (HTTP 403) | not read (host returned 403) | blocked | 2026-12-21 (earlier record) |
| TN | https://sos.tn.gov/publications/services/rules-and-regulations | https://sos.tn.gov/publications/services/tennessee-administrative-register | not opened (earlier record: HTTP 403) | not opened (HTTP 403) | not read (host returned 403) | blocked | 2026-12-22 (earlier record) |
| CA | https://oal.ca.gov/publications/ccr/ | https://oal.ca.gov/publications/notice_register/ | not opened (code is on a commercial vendor's site; earlier record) | not opened (vendor-hosted) | code on a commercial vendor's site | vendor-hosted | 2026-12-22 (earlier record) |
| MA | https://www.sec.state.ma.us/divisions/regulations/ | same site | not opened (official CMR text is sold; earlier record) | not opened (official text sold) | official text sold; agency copies unofficial | vendor-hosted | 2026-12-22 (earlier record) |
| NJ | https://www.nj.gov/oal/rules/accessp/ | same site | not opened (free access through a commercial publisher; earlier record) | not opened (vendor-hosted) | free public access through a commercial publisher | vendor-hosted | 2026-12-22 (earlier record) |
| NY | https://govt.westlaw.com/nycrr/ | https://dos.ny.gov/state-register | not opened (code on Westlaw; earlier record: HTTP 403) | not opened (vendor-hosted; HTTP 403) | code on a commercial vendor's site (Westlaw) | vendor-hosted | 2026-12-22 (earlier record) |
| VT | https://sos.vermont.gov/.../administrative-rules/ | https://secure.vermont.gov/SOS/rules/ | not opened (official compilation through a commercial publisher; earlier record) | not opened (vendor-hosted) | official compilation through a commercial publisher | vendor-hosted | 2026-12-22 (earlier record) |
| IL | https://www.ilga.gov/commission/jcar/admincode/titles.html | https://www.ilsos.gov/departments/index/register/home.html | not opened (earlier record: ilga.gov SSL cert error; register ilsos.gov HTTP 403) | not opened (SSL error / 403) | not read (SSL cert error on code host) | unclear | 2026-12-21 (earlier record) |
| TX | https://texreg.sos.state.tx.us/public/readtac$ext.viewtac | https://www.sos.state.tx.us/texreg/index.shtml | not opened (earlier record: code host DNS lookup failed) | not opened (DNS failure on code host) | not read (DNS failure on code host) | unclear | 2026-12-22 (earlier record) |
| WI | https://docs.legis.wisconsin.gov/code | https://docs.legis.wisconsin.gov/code/register | not opened | not opened | allows (/code not disallowed; /search, /feed/, /scroll/ and similar are) | unclear | 2026-12-23 (robots only) |
| WY | https://rules.wyo.gov/ | none (notices on the same site) | not opened (earlier record: connection closed) | not opened (connection closed) | not read (connection closed) | unclear | 2026-12-22 (earlier record) |
| UT | https://adminrules.utah.gov/public/home | https://adminrules.utah.gov/public/bulletins | not opened (earlier record: HTTP 404 at this address) | not opened (HTTP 404) | not read (HTTP 404 at the recorded URL) | unclear | 2026-12-22 (earlier record) |

## Notes

- **KS:** the KAR code text is on a separate host, `rules.ks.gov` (linked from the SOS page); its `robots.txt` is
  `User-agent: * Disallow:` (allows all). On the SOS host (`sos.ks.gov`) the Kansas Register volume paths
  (`/publications/register/Volume-40/`..`45/`) and `/api/` are `Disallow`ed for a generic agent, so the register
  volumes there are robots-closed even though the code host is open.
- **OR:** the code itself is on `secure.sos.state.or.us/oard/`; its `robots.txt` could not be read as rules (the
  earlier file recorded HTTP 426), so robots on the code path is treated as unknown. The SOS Terms and Conditions
  page governs the SOS sites but says nothing about reuse of the rules text in the part read.
- **FL:** the landing page links "Privacy Policies" and an "Accessibility Statement" but no terms-of-use/reuse
  page; the Privacy page URL was not guessed (a guessed URL returned HTTP 500 and was not pursued).
- **SC:** the code page's DISCLAIMER grants reuse of the unannotated text; only the printed annotated Code is the
  official version. Code path robots-allowed. Best clear-reuse candidate seen so far.
- **IA:** the site's disclaimer page (opened by Claude in review) limits photographs and other images and says nothing
  about the rule text, so there is no stated grant: unclear. The site already carries Iowa's rules as government edicts.
- **MD:** the official online home of COMAR moved to `regs.maryland.gov` (March 2026), which the earlier file
  recorded as carrying `content-signal` lines (`ai-input`, `ai-train`) in `robots.txt` — an owner policy call
  before any automated download. The printed COMAR is the official, enforceable text and is sold. Verdict unclear.
- **RI:** the code root `rules.sos.ri.gov/` served a "RICR Login" sign-in page. Treated as a block: no further
  requests sent to that host. A public RICR reader may exist at another path, but it was not reached.
- **CT:** not fetched here. The earlier direct record (`ops/state-admin-codes.csv`, Dec 22) found an F5
  bot-protection script on every page of `eregulations.ct.gov`; treated as a block, no requests sent.
- **AR, HI, KY, MN, NC:** changed from unclear to restricted in Claude Code's review, which read the page footers and linked terms
  pages. MN and NC limit commercial use; NC also asks for unaltered copies that cite the source. AR, HI and KY carry only an "All
  rights reserved" footer. KY, MN and NC regulations are already on the site as government edicts. The owner decided Dec 23 to keep MN and NC;
  look again if the site ever charges or carries ads.
- **NV:** regulations are Nevada law, but the NAC cover page carries a "Copyright © by State of Nevada / All
  rights reserved." line, so the terms as written are a restriction. The owner's build (Dec 22) treated the
  regulations as law despite the line; this row records the words on the page, not a re-decision of that build.
- **AK, CO, GA, WA, OH, PA:** not fetched. The earlier direct records show AK/CO/GA name AI crawlers (incl.
  ClaudeBot) as not allowed, WA's `robots.txt` answers 403, and OH/PA use `User-agent: * Disallow: /`. All are
  do-not-fetch; no request of any kind was sent to them here.
- **AZ, ME, MS, OK, TN:** not fetched. The earlier direct records show HTTP 403 on these hosts; no request sent.
- **WI:** robots.txt opened normally in review on Dec 23, although the Dec 21 check could not connect. Its terms are still
  unread, so this is the easiest open state to finish.
- **IL, TX, WY, UT:** not fetched. The earlier direct records show an SSL-certificate error (IL code),
  a DNS failure (TX code host), a closed connection (WY) and an HTTP 404 at the recorded Utah address. These are
  technical failures, not terms readings, so the reuse verdict stays unclear until the page can be opened.
- **Vendor-hosted (CA, MA, NJ, NY, VT):** the official code text is on a commercial vendor's site or sold in
  print, so it stays link-only. Each state's own register may be a separate, state-published document; that was
  not examined here beyond what the earlier files recorded.

## Clear-reuse states

One state gives an explicit grant for the code text:

1. **SC, South Carolina.** The Code of State Regulations disclaimer says the unannotated text "may be copied from this
   website at the reader's expense and effort without need for permission." The code path is open in robots.txt. Already built.

The other 49: 22 unclear, 9 restricted as worded (AR, HI, ID, KY, MN, NC, NM, NV, VA), 13 blocked and 5 vendor-hosted. "Unclear" and
"restricted" record what the pages say. They do not decide whether the government edicts doctrine lets the site carry a
state's rules, which is the basis for the states already built.
