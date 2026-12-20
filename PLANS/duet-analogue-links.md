# Historical laws on doctrine and case pages (Duet stream, branch duet/analogue-links)

Idea 6 of the data-integration brainstorm (Dec 20 2026; Jack asked to work through it). The historical analogue finder
(#/analogues) sorts the founding-era enactments into 22 subjects with their leading cases, but neither doctrine pages nor
case pages pointed to it.

## What it does

- Doctrine pages (#/doctrines/<id>): "Historical laws · N enactments" cards in the study row beside the Guide, Advanced
  doctrine and Originalist's Corner cards, one per tied subject (the Second Amendment page gets militia; arms; aliens,
  enemies and people treated as dangerous; keeping the peace and sureties). 19 doctrine pages.
- Case pages: a "Historical laws" panel at the foot of the sidebar on the 24 cases the finder names as a subject's leading
  case (Bruen, Rahimi, Heller, Marbury, Myers, Seila Law, Jarkesy, Kennedy v. Bremerton and others).
- `scripts/build_analogue_links.py` writes `docs/data/analogue-links.js` (2 KB).

## The doctrine mapping (hand-picked, in the script)

Matching on shared Originalist's Corner topics alone tied keeping the peace to self-incrimination, money and banks to the
Commerce Clause and the aliens subject to equal protection, so the pairs are listed by hand: militia, arms, dangerous people
and keeping the peace to the Second Amendment (arms also to "Gun regulation after Bruen"; militia and dangerous people also
to war powers); crimes to punishment and trial rights; speech to free speech and the press; religion to both religion
clauses; searches to search and seizure; juries and bail to trial rights and excessive fines and bail; offices to
appointments and removal; courts to federal jurisdiction, judicial review and Article III courts; elections to voting; war
to war powers; taxes to taxing and spending; trade to the Commerce Clause. Slavery, Indian affairs, money and banks, the
post office, patents and copyrights, territories and public health have no doctrine page of their own and get no card;
their leading cases still link from the case pages. Worth a read from Jack.

## Checks

- `node tests/analogue-links.cjs`: names and counts match analogues.js, every doctrine and case exists, every leading case
  the finder names is linked back, the Second Amendment and Rahimi rows, the dropped loose pairs, and the hooks.
  `node tests/analogues.cjs` still passes.
- Not checked in a real browser from the cloud.

## Rebuild

`python scripts/build_analogue_links.py` after `build_analogues.py`. No PC step.
