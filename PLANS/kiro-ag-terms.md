# State attorney general opinion reuse terms (Kiro review)

Step 1 of KIRO TASKS item 3. For each state in `data/ag-links.json` except the
done states (CA, OH, MT) and the owner-only states (TX, FL, NY), this records the
attorney general opinions page, a terms/copyright/disclaimer page, the deciding
words copied exactly, what robots.txt says about the opinions path for a generic
agent, a verdict and the date read.

Verdict key:
- **clear reuse**: words on an official page permit copying or say the material is
  public domain.
- **unclear**: no affirmative permission found (silence is unclear).
- **restricted**: an official page limits or forbids reuse.
- **blocked**: the host refused automated access (403, captcha, login or robots ban);
  no further requests were sent to that host.

Requests used a generic user agent with no name or email, one at a time. Only pages
actually opened are recorded; "not opened" or "I did not find" marks everything else.

| State | Opinions page | Terms page | Deciding words (exact) | robots.txt on opinions path (generic agent) | Verdict | Date read |
|---|---|---|---|---|---|---|
| ak | https://law.alaska.gov/doclibrary/opinions_index.html | not opened | (none; host refused) | not opened: host returned 403 to robots.txt | blocked | 2026-12-23 |
| al | https://www.alabamaag.gov/opinions/ | http://isd.alabama.gov/isd/statements.aspx | I did not find words permitting copying or stating public domain; footer reads "Copyright © 2026 Office of Information Technology All rights reserved" | allowed: `User-agent: *` disallows only `/wp-admin/` | unclear | 2026-12-23 |
| ar | https://arkansasag.gov/divisions/opinions-foia/attorney-general-opinions-search/ | https://arkansasag.gov/privacy-policy/ | privacy policy covers personal data only; I did not find reuse words; footer "©2026 Arkansas Attorney General" | allowed: `User-agent: *` disallows only search, `/wp-json/`, `/?rest_route=`; Crawl-delay 10 | unclear | 2026-12-23 |
| az | https://www.azag.gov/opinions | not opened (statewide az.gov policy host returned 403) | I did not find reuse words on the opinions page opened at azag.gov | allowed: standard Drupal robots.txt disallows only admin/search/user paths | unclear | 2026-12-23 |
| co | https://coag.gov/attorney-general-opinions/ | https://coag.gov/privacy-policy/ (opened; rendered empty) | I did not find reuse words (opinions and privacy pages render client-side and returned no readable terms text) | allowed: robots.txt is empty (nothing disallowed) | unclear | 2026-12-23 |
| ct | https://portal.ct.gov/AG/Opinions | https://portal.ct.gov/policies | privacy/security/disclaimer policy only; I did not find a copyright or reuse grant | allowed: `User-agent: *` `Allow: /` with specific beta/search directories disallowed, not /AG/Opinions | unclear | 2026-12-23 |
| dc | https://oag.dc.gov/about-oag/our-structure-divisions/legal-counsel-division/opinions-attorney-general | https://dc.gov/page/terms-and-conditions-use | "content on this site is licensed under a Creative Commons Attribution 3.0 License" | allowed: standard Drupal robots.txt disallows only admin/search/user paths | clear reuse | 2026-12-23 |
| de | https://attorneygeneral.delaware.gov/opinions/ | not opened (guessed delaware.gov terms URLs returned 404) | I did not find reuse words on the opinions page opened at attorneygeneral.delaware.gov (mostly FOIA opinions) | allowed: `User-agent: *` disallows only `/wp-admin` | unclear | 2026-12-23 |
| ga | https://law.georgia.gov/opinions/official | https://georgia.gov/privacysecurity | privacy/security statement only, states it applies to georgia.gov sites that link it and other agencies may differ; I did not find a reuse grant | allowed: standard Drupal robots.txt disallows only admin/user paths (search allowed) | unclear | 2026-12-23 |
| hi | https://ag.hawaii.gov/publications/ag-opinions/ | https://portal.ehawaii.gov/terms-of-use.html | Terms of Use body did not render; only visible statement is footer "© 2026 State of Hawaiʻi. All Rights Reserved."; I did not find a reuse grant | allowed: `User-agent: *` Crawl-delay 10, disallows only specific /cpja and /afp paths | unclear | 2026-12-23 |

| ia | https://www.iowaattorneygeneral.gov/what-we-do/attorney-general-opinions/attorney-general-opinions | not opened (no AG-hosted terms; opinions page shows the terms are West's) | office hosts no opinion text itself; opinions are "maintained on Westlaw, a product and registered trademark of West Group, Inc."; footer "© 2026 State of Iowa Office of the Attorney General. All rights reserved." | allowed: `User-agent: *` disallows only /ecommerce, /accounts/, /gdpr; Crawl-Delay 5 | unclear | 2026-12-23 |
| id | https://www.ag.idaho.gov/office-resources/opinions/ | https://www.ag.idaho.gov/terms-privacy/ | Terms & Privacy covers only a Linking Policy and Privacy Policy; I did not find a copyright or reuse grant; footer "©2026 Idaho Office of the Attorney General. All Rights Reserved." | allowed: `User-agent: *` Yoast block `Disallow:` empty (all allowed); only /wp/wp-admin/ disallowed | unclear | 2026-12-23 |
| il | https://www.illinoisattorneygeneral.gov/opinions/ | https://www.illinoisattorneygeneral.gov/privacy/ | Privacy Policy and Legal Notices (disclaimer of liability and warranties) only; I did not find a copyright or reuse grant | allowed: robots.txt returns 404 (nothing disallowed) | unclear | 2026-12-23 |
| in | https://www.in.gov/library/collections-and-services/indiana/indiana-state-documents/locating-indiana-government-documents/ | not opened | the directory link is an Indiana State Library research guide, not an AG opinions collection; I did not find an own-hosted opinions text or a reuse grant | allowed: `User-agent: *` with only a Sitemap line (nothing disallowed) | unclear | 2026-12-23 |
| ks | https://www.ag.ks.gov/reports-resources/ag-opinions | not opened (host refused) | (none; host refused) | not opened: host returned 403 to robots.txt | blocked | 2026-12-23 |
| ky | https://www.ag.ky.gov/Resources/Opinions/Pages/Opinions.aspx | https://kentucky.gov/policies/Pages/default.aspx | privacy and a DMCA copyright-protection notice (respecting copyright holders); I did not find a grant to copy state content; footer "© Commonwealth of Kentucky. All Rights Reserved." | allowed: `User-agent: *` disallows only /civil/ | unclear | 2026-12-23 |
| la | https://ag.louisiana.gov/Opinions | not opened (no terms link on the opinions page) | I did not find a copyright or reuse grant on the opinions page opened at ag.louisiana.gov | allowed: robots.txt returns 404 (nothing disallowed) | unclear | 2026-12-23 |
| ma | https://archives.lib.state.ma.us/collections/da1daaee-b6d1-405b-b958-72fceaf86d60 | not opened (collection page is JavaScript-only and rendered empty) | collection (digitized historical annual reports) is a DSpace repository requiring JavaScript; I did not find a reuse grant | allowed: `User-agent: *` reaches collection pages; disallows /search, /browse/*, /entities/*/*/* and admin paths | unclear | 2026-12-23 |
| md | https://oag.maryland.gov/resources-info/pages/attorney-general%E2%80%99s-opinions.aspx | not opened (no terms link found on the opinions page) | opinions are own-hosted PDFs; I did not find a copyright or reuse grant on the opened page | allowed: robots.txt returns 404 (nothing disallowed) | unclear | 2026-12-23 |
| me | https://www.maine.gov/legis/lawlib/lldl/agops/agops.htm | not opened (host refused) | (none; host refused) | not opened: host returned 403 to robots.txt | blocked | 2026-12-23 |
