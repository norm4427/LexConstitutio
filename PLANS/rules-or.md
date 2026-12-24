# Oregon court rules

## Dec 24, 2026 · Oregon Rules of Appellate Procedure (blocked at the file list)

Reviewed by Kiro for KIRO TASKS item 5. No rule text was collected; Oregon stays
link-only (directory entry in `data/rules-z-links.json`).

Only the Oregon Rules of Appellate Procedure (ORAP) are court-adopted rules here;
Oregon's civil, criminal and evidence rules are statutes (ORCP and ORS). The Supreme
Court and Court of Appeals adopt the ORAP, on www.courts.oregon.gov (Rules
Center → Current ORAP).

Access and terms (read Dec 24, 2026):
- robots.txt disallows only `/_Layouts`, Style Library, `/_vti_bin` and search/404
  pages; `/rules/` is allowed.
- The footer Policies page `/Pages/policies.aspx` says, word for word: "You may not
  use or copy information on this site for commercial purposes without our written
  consent. You may request our written consent by writing to the Office of the State
  Court Administrator." A non-commercial condition only, which the owner approved for
  this free, non-commercial site on Dec 24, 2026; ask again if the site ever carries
  ads or charges. The Privacy page `/Pages/privacy.aspx` sets no copying limit.
  Neither says "All rights reserved" or bars reproducing, republishing or
  redistributing the rule text.

Why blocked: the ORAP page draws the rule list by JavaScript from a SharePoint
library (`sharePointListUrl: "/rules/ORAP"`, view `Current-Future`); the rule PDFs
are enumerated only through it. The library view `/rules/ORAP` returns HTTP 401
(login), and its REST and view code sit under robots-disallowed `/_vti_bin` and
`/_layouts`. No linked page lists the PDF filenames without a login or blocked path,
so none were fetched or guessed; there is no sitemap.xml (404).

Counts: 0 collected; edition not reached; nothing imported, and no adapter, test or
state-materials file is added. Revisit if the court posts the ORAP as a court-hosted
PDF or a non-login list open to generic agents.
