# Agency guidance, labelled binding or not (Dec 22, 2026)

Live at `#/code/guidance`; regulation parts and U.S. Code sections list the documents that name them.

- Source: Federal Register API lists plus its phrase search, whose excerpts supply the quoted sentence. The Federal
  Register's own page and full-text addresses turn scripts away, so they are never fetched.
- Label order: the document's own whole sentence (not binding, partly binding, binds staff); Social Security rulings bind
  agency staff by regulation (20 CFR 402.35(b)); interpretive rules and policy statements are "not binding by type"; all
  else is "force not stated". A sentence about someone else's document, a court or a commenter doesn't count.
- No label says a document is binding on the public: a rule that is belongs in the CFR.

## Next
- Done Dec 29: agencies' own lists, `#/code/guidance/lists` (`scripts/build_guidance_lists.py`, monthly workflow): EPA 9,451, FDA 2,791,
  HUD 2,586, NLRB General Counsel memos 302, EEOC 58. Titles, dates and links only; no force label, only the agency's own sentence.
  Closed to the script (403), so left out: SEC, FCC, DOL, DOJ, HHS, SSA, Education, Transportation, FTC, FDIC, FERC, USDA, IRS
  (its guidance files). Not looked at closely: NRC, CMS, USPTO, SBA, DHS parts, FEC, CFPB.
- Done Dec 29: nine older court decisions added, 43 in all. What is left is in `PLANS/duet-guidance-court.md`.
- Guidance in the research assistant's sources (the header search has it since Dec 29, 2026).
