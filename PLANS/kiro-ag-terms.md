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
