# Plan: link each Supreme Court case to the circuit decision it reviewed

## Status (keep current)
- Dec 7, 2026: approved ("go", both recommendations) and **done**. `scripts/scotus_lower.py`: 5,046 verified links
  (pre-1950 700, 1950-2010 3,824, 2011+ 522), 4,485 decisions imported from the dumps, 5,023 Supreme Court case pages show
  "Decision below" (the rest wait for a decision with too little text to build). Two hand-check passes of about 50 links
  each: the first found 4 wrong picks (earlier rounds of the same litigation; a shared "postmaster"), fixed by rule
  (latest passing decision wins; titles and agency words don't count as a shared party name); the second was clean.
- The owner also widened the circuit section to every published decision since 2010 ("conlaw or not"): 101,829 live.
- Not done (Phase C, if wanted): unpublished decisions below and pre-1950 cases through the headnote text (about 3,400).
- The 55 GB opinions dump is no longer needed for this plan.
- Keep `data/raw/cl-bulk/opinions-2026-09-30.csv.bz2` (55 GB) until this import is done: the missing decisions come
  from it. (HANDOFF step 1 said to delete it after the circuit rebuild.)

## Owner's request
Every Supreme Court decision that reviewed a lower court should link to the circuit court decision it reviewed, and the
circuit decisions we don't have should be imported.

## Sources (all free to reuse, no API calls, nothing fetched from the web)
1. **Supreme Court Database** (already on disk): `caseSource` says which Supreme Court cases came from a federal court of
   appeals (the 12 regional circuits plus the Federal Circuit). 9,955 cases do.
2. **The Supreme Court's own opinion text** (already on disk): Caselaw Access Project text for U.S. Reports vols 1-572,
   and the site's opinion shards for later cases. The Court cites the decision below in its opinion
   ("The Court of Appeals affirmed. 742 F.3d 409 (CA9 2014)"). That cite is the link.
3. **CourtListener bulk dumps** (already on disk, Sept 30, 2026 release, CC0 data, public-domain opinions): the
   `citations` table to turn the cite into a CourtListener decision, `opinion-clusters` for its name, court and date,
   and `opinions` for its text. Same pipeline as `circuit_bulk.py`; text goes to R2 like the other circuit opinions.

## Matching method (strict; no link when unsure)
1. Take the federal-reporter cites (F., F.2d, F.3d, F.4th, F. App'x) in the procedural part of the Court's majority
   opinion. Drop a cite whose parenthetical names a different court, or whose year is more than 5 years before the term.
   Rank by: names the same circuit, sits next to "Court of Appeals / affirmed / reversed / en banc / we granted
   certiorari", appears early.
2. Confirm the first candidate that passes all of: the CourtListener decision is from the circuit the Database names,
   it was filed before the Supreme Court decided, and it shares a party name with the Supreme Court case (after dropping
   "United States", "In re", "Inc." and the like). If none passes, no link.
3. Before shipping: hand-check 50 random links across eras and all rejected-but-close cases in a sample; fix the rule,
   not the instance.

## What the prototype found (Dec 7)
| Era (term) | Cases from a court of appeals | Cite found in the opinion | In CourtListener | We hold it now |
|---|---|---|---|---|
| Before 1950 | 4,117 | 796 | 790 | 0 |
| 1950-2010 | 4,965 | 4,153 | 4,122 | about 18 |
| 2011 on | 873 | 625 | 583 | 571 (bulk data), 313 on the site |

- **2011 on:** 522 links pass the full check (court and party name agree). 287 of those decisions are already on the
  site; 235 we hold in the bulk data but left off the site because the circuit section keeps only constitutional cases.
  The rest (about 350) are mostly unpublished decisions below (the Court cites the petition appendix or Westlaw, not a
  reporter), 2025-26 slip opinions without text yet, and picks that failed the check.
- **1950-2010:** none are on the site (the circuit section starts in 2010). About 4,100 cites resolve in CourtListener;
  after the name check I expect roughly 3,500-3,900 links (the 2011+ pass rate was about 90%).
- **Before 1950:** old opinions rarely cite the decision below in the text (the reporter's headnote does), so only about
  800 are found this way.
- So **about 4,000-4,500 circuit decisions are missing** and would be imported, and about 520 links can ship quickly.

## Scope and phases
- **Phase A (quick):** link the 2011+ cases: show the 287 already on the site, and add the 235 statutory ones to the
  circuit index marked "Reviewed by the Supreme Court" (outside the constitutional filter, labelled as such).
- **Phase B (the import):** 1950-2010 and pre-1950 found cites. One pass over the `opinion-clusters` dump (about
  7 minutes) and one over the `opinions` dump (about 2.5 hours, detached, resumable), shards to R2 (about 200 MB), new
  court-year index files for the older years, judges and audio where CourtListener has them.
- **Phase C (later, if wanted):** unpublished decisions below (match by Westlaw cite or docket number plus party name and
  date) and pre-1950 cases through the U.S. Reports headnote text.

## On the site
- Supreme Court case page, Overview: "Decision below: *Name*, 742 F.3d 409 (9th Cir. 2014)", linking to the circuit page.
- Circuit case page: "Supreme Court review: affirmed / reversed / vacated in *Name* (2016)", from the Database's
  disposition, linking back.
- Later: reversal rate per circuit on court pages (the circuit plan's Phase 2 idea), computed from these links.
- The circuit-splits page can use the same links (its answer key matches Supreme Court opinions to circuit decisions by cite).

## Cost
- Claude usage: about 2-4% of a week (one Sonnet build session, an Opus review of the matcher sample). The heavy work is
  local Python over files already on disk; no GPU, so the local-model jobs are not touched.
- Disk: the 55 GB opinions dump must stay until Phase B finishes. Repo grows by about 1-2 MB of index files.

## Decisions for the owner
1. Go ahead with Phases A and B (recommended), or Phase A only.
2. Include reviewed decisions that are not constitutional, labelled (recommended: yes, since every Supreme Court case on
   the site gets its link), or constitutional only.
