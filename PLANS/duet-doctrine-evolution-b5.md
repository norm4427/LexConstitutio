# Doctrine evolution, batch 5 (duet/doctrine-evolution-b5)

Adds "How the test changed" to five more doctrines: taxing and spending (`spending-taxing`), state action
(`state-action`), incorporation (`incorporation`), preemption (`preemption`) and federal jurisdiction
(`federal-jurisdiction`). That makes 37 doctrines with the tab. Summaries, the arc and "now" lines are written by
Claude and carry the page's AI label; every quotation is checked word for word against the opinion text by
`build_doctrine_evolution.py` (332 against the site's opinion text, 2 against the Court's PDF, no misses).

## Builds on and conflicts with

- Branched from PR #483 (batch 4) at e211f79, before the batch 4 fixes that are still waiting to be pushed. It needs
  #483 merged first.
- Expect conflicts with #483 in `docs/data/doctrine-evolution.js` (generated), the `EVOLUTION` set in
  `docs/app-doctrines.js`, the doctrine list in `README.md` and my DUET STREAMS line in `ops/Storyboard.txt`. Resolve
  by keeping both sides' doctrine ids and text, then rebuild the generated file (steps below). `scripts/doctrine_evolution.py`
  only appends after `E['war-foreign-affairs']`, so it should merge cleanly unless the batch 4 fixes touch the file end.

## Rebuild steps after merging

1. `python3 scripts/build_doctrine_evolution.py` (writes `docs/data/doctrine-evolution.js`; it stops on any miss).
2. `sh scripts/stamp.sh code`, then `python3 scripts/fix_text.py`.
3. Optional: the jsdom check of the tab, which printed "all ok" for all 37 doctrines here.

No PC step and no R2 upload are needed.

## How the opinions were read

Following Jack's method: read each opinion itself, not just the holding line, and check the disposition, plurality or
majority, vote count, what each dissent argued, and whether a status such as "Replaced" is true. Core cases are the
ones a step's summary, quotation or position depends on; they were read in full, separate opinions included, except
where noted. Rest cases were read far enough to check each point the page makes about them. Where the site's text
doesn't show who joined an opinion, no vote count is stated.

### Core group (read in full)

- Taxing and spending: United States v. Butler; Steward Machine Co. v. Davis; Child Labor Tax Case (Bailey v. Drexel
  Furniture); South Dakota v. Dole; NFIB v. Sebelius. In NFIB, the joint dissent's tax and Medicaid sections were read
  paragraph by paragraph, but its severability section only by paragraph openings; nothing on the page rests on that
  section.
- State action: Civil Rights Cases (Harlan's dissent read with its longest paragraphs cut at about 1,000 characters);
  Shelley v. Kraemer; Jackson v. Metropolitan Edison; Manhattan Community Access Corp. v. Halleck; Lindke v. Freed.
- Incorporation: Barron v. Baltimore; Palko v. Connecticut; Duncan v. Louisiana; McDonald v. City of Chicago
  (Alito, Thomas, Stevens and Breyer in full; Scalia's concurrence Part I); Ramos v. Louisiana (Gorsuch and Sotomayor in
  full; Kavanaugh, Thomas and Alito in their main parts and conclusions).
- Preemption: Rice v. Santa Fe Elevator; Crosby v. National Foreign Trade Council; Wyeth v. Levine; Arizona v. United
  States (the Court's opinion in full; the three opinions concurring in part and dissenting in part read through, with
  some of their longest paragraphs read to about 1,100 to 1,500 characters; nothing on the page rests on the cut ends).
- Federal jurisdiction: Ex parte McCardle; United States v. Klein; Boumediene v. Bush (read for batch 4); Bank Markazi
  v. Peterson (a few of the longest paragraphs read to about 1,000 to 1,300 characters); Patchak v. Zinke.

### Rest group (checked on the page's points only)

- State action: Marsh v. Alabama; Burton v. Wilmington Parking Authority.
- Incorporation: Slaughter-House Cases; Gitlow v. New York; Adamson v. California; Malloy v. Hogan; Benton v. Maryland;
  Timbs v. Indiana.

## What I'm unsure of

- Patchak v. Zinke: the site's text (from the Caselaw Access Project) has lost Part I and every opinion header, so
  nothing is quoted from it. The line-up on the page (Thomas for four; Breyer concurring; Ginsburg with Sotomayor, and
  Sotomayor alone, concurring in the judgment; Roberts with Kennedy and Gorsuch dissenting) comes from the Supreme
  Court's docket page for No. 16-498. The slip PDF link on that page now returns 404, so it couldn't be added to `PDF`.
- Ex parte McCardle's text is a noisy scan; only one clean sentence is quoted.
- Statuses: in preemption and federal jurisdiction, the steps for Crosby, Wyeth, Arizona, Boumediene, Bank Markazi and
  Patchak are marked "Applied" rather than "Current law", because I didn't check later cases. Someone may prefer
  "Current law" for some of them.
- Federal jurisdiction leaves out habeas procedural default (Fay v. Noia, Wainwright v. Sykes, Coleman v. Thompson). I
  started Fay but didn't finish it, so no step rests on those cases. They could be a later step.

## Other changes

- `README.md`: doctrine count to 37 and the five names added.
- `ops/Storyboard.txt`: my own DUET STREAMS line only.
- Two helper scripts outside the repo were changed to work in a git worktree; nothing in the repo depends on them.

## Review (Claude Code, Dec 28)

Read against the opinions; line-ups checked against the site's opinion headings. Changes:

- Preemption: two new steps. "Express clauses are read by their words" (Puerto Rico v. Franklin, 2016; Monsanto v. Durnell,
  2026), because the page gave the Rice presumption without saying it does not apply to an express clause; and Hencely v.
  Fluor (2026).
- Steward Machine: Justice Van Devanter also dissented, joining Justice Sutherland. Burton: Justice Whittaker also dissented,
  joining Justice Harlan.
- Not covered yet: habeas procedural default, as Duet notes.
