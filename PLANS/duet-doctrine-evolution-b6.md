# Doctrine evolution, batch 6 (duet/doctrine-evolution-b6)

Adds "How the test changed" to the last two of the 12 doctrines Jack assigned on Dec 24: judicial review
(`judicial-review`) and constitutional interpretation (`interpretation`). That makes 39 doctrines with the tab.
Summaries, the arc and "now" lines are written by Claude and carry the page's AI label; every quotation is checked word
for word against the opinion text by `build_doctrine_evolution.py` (363 against the site's opinion text, 2 against the
Court's PDF, no misses).

## Builds on and conflicts with

- Branched from PR #487 (batch 5) at 30cd11c, which already contains PR #483 (batch 4) merged with main. Merge #483,
  then #487, then this one.
- Possible conflicts with those PRs or main: `docs/data/doctrine-evolution.js` (generated: rebuild it), the `EVOLUTION`
  set in `docs/app-doctrines.js`, the doctrine list in `README.md`, my DUET STREAMS line in `ops/Storyboard.txt`, and
  `docs/index.html` (stamp: take either side and restamp). `scripts/doctrine_evolution.py` only appends after
  `E['federal-jurisdiction']`.

## Rebuild steps after merging

1. `python3 scripts/build_doctrine_evolution.py` (writes `docs/data/doctrine-evolution.js`; it stops on any miss).
2. `sh scripts/stamp.sh code`, then `python3 scripts/fix_text.py`.
3. Optional: the jsdom check of the tab, which printed "all ok" for all 39 doctrines here once it stopped treating
   the words "null and void" in Marbury's Oyez summary as a rendering fault.

No PC step and no R2 upload are needed.

## How the opinions were read

Following Jack's method: read each opinion itself, not just the holding line, and check the disposition, plurality or
majority, vote count, what each dissent argued, and whether a status such as "Replaced" is true. Core cases, the ones a
step's summary, quotation or position depends on, were read in full, separate opinions included. Where the site's text
doesn't show who joined an opinion, the page gives a count only when the dissenters are named and the rest follows.

### Core group (read in full)

- Judicial review: Marbury v. Madison; Martin v. Hunter's Lessee (Story for the Court and Johnson's concurrence; the scan
  is noisy, so only clean sentences are quoted); Cooper v. Aaron (the opinion of all the members of the Court and
  Frankfurter's separate opinion); Rucho v. Common Cause (Roberts for the Court and Kagan's dissent).
- Interpretation: McCulloch v. Maryland; Home Building & Loan Assn. v. Blaisdell (Hughes for the Court and Sutherland's
  dissent, joined by Van Devanter, McReynolds and Butler); District of Columbia v. Heller (Scalia, Stevens and Breyer);
  New York State Rifle & Pistol Assn. v. Bruen (Thomas; Alito, Kavanaugh and Barrett concurring; Breyer dissenting);
  United States v. Rahimi (Roberts; Sotomayor, Gorsuch, Kavanaugh, Barrett and Jackson concurring; Thomas dissenting).
  The site's Heller text leaves out the long indented block quotations, so nothing is quoted from them.

### Rest group (checked on the page's points only)

- City of Boerne v. Flores: the Court's supremacy passage and conclusion, the opening of each separate opinion, and
  O'Connor's agreement with Part III-A, which the quotation comes from. Boerne's full reading is in batch 2's notes.
- Baker v. Carr: not read; the page describes it only as Rucho does, and it is not quoted or listed as a case.

## Calls I made

- Statuses. Marbury, Martin, Cooper with Boerne, McCulloch and Heller are "foundation"; Bruen and Rahimi are
  "current", matching the Second Amendment page; the political question step is "applied". Nothing on these two pages
  is marked "Replaced", because none of these cases has been overruled on the point shown.
- Blaisdell is the open question (does meaning change, or only its application?) rather than a step, since its method
  was never formally rejected and its holding still stands.
- Rahimi: the victim and her child appear in the opinion only by initials; the page names neither.

## What I'm unsure of

- Martin v. Hunter's Lessee: the scan has OCR damage in places, so I checked the holding sentences against clean
  passages only. The page doesn't give a vote count for Martin, because the text shows Story's opinion and Johnson's
  concurrence but not whether any Justice sat out.
- Heller and Bruen majority line-ups are counted from the named dissenters (four and three), since the site's text
  doesn't list who joined the majority.

## Review (Claude Code, Dec 28)

Read against the opinions; Duet's summaries and counts held up. Added what 2025 and 2026 changed, each read in the opinion:

- Judicial review: a step for Trump v. CASA (2025) on universal injunctions, and the Court's own words from Boerne beside
  Justice O'Connor's.
- Interpretation: a step for Trump v. Barbara and Wolford v. Lopez (2026).
- Second Amendment (older page): the "Later decisions" step now explains Wolford and Hemani, whose opinions can now be read.

All 12 doctrines assigned Dec 24 are done; 39 doctrines have the tab.
