# Precedent survival (#/survival) — Duet, Dec 22, 2026

Storyboard: NEW FEATURE IDEAS 2, "precedent survival (M-L, Duet): survival curves by court and doctrine from the citator's
treatment events, with censoring and coverage notes. Describes patterns only."

## What was built

- `scripts/build_survival.py` → `docs/data/survival.js` (≈140 KB, one line). Pure Python, no downloads; reads
  `caseindex.js`, `overruled.js`, `citator/*.js`, `issues.js`, `stats.js`, `doctrines-index.js` and `doctrine-lists/*.js`.
- `docs/app-survival.js`: the page, loaded on first visit to `#/survival` (route in `app.js`, tab "Survival" under
  Supreme Court in `site-menu.js`, link from the intro of `#/overruled`, "Data as of" from the overruled list).
- Styles: `.sv-*` rules at the end of `docs/styles-stats.css` (sheet now also opens on `survival`).
- Tests: `node tests/survival.cjs` (data invariants, every view renders, picks), `python -m unittest discover -s tests -p
  test_survival.py` (Kaplan-Meier worked by hand, quartiles, Term parsing).

## Method

- Population: every decision in the case index (29,116), followed from its decision year to the first later event, or to
  2026 if none (right censoring). Kaplan-Meier estimate of the share that met the event within t years; 95% interval by
  Greenwood's variance on the log-log scale. Stored in basis points (hundredths of a percent).
- Three endpoints, each including the one before:
  - `o` overruled in whole or in part (overruled.js pairs; first overruling decision's year): 293 decisions.
  - `od` + repudiated without express overruling (overruled.js `rep` entries naming a later decision): 305. Dred Scott
    is left out (superseded by an amendment, no later decision named).
  - `odl` + limited: first later opinion the citator labels `o` or `l` (local model confirmed twice in
    build_citator.py): 331. Shown with an "AI-checked" mark.
- Groups: Court (Chief Justice of the Term, from stats.js; Term from the case id, else decision year − 1), Supreme Court
  Database issue area, and the 125 doctrine pages (membership bits 1 curated, 4 SCDB issue, 128 reviewed citation; the AI
  topic tag alone, bit 2, does not count). A curve is drawn only with 3+ events; the table shows every group, and a
  milestone past a group's longest follow-up shows a dash.

## Headline figures (overruled, all decisions)

About 0.2% of decisions are overruled within 10 years, 0.6% within 25, 0.9% within 50 and 1.1% within 100. Among the
overruled, the middle half had stood 11–40 years (median 21). By Court, Warren and Vinson Court decisions were overruled
fastest (about 1.7% and 2.2% within 25 years); among the larger subject areas, First Amendment and Criminal Procedure decisions were (2.1% and 1.6% within 25 years).

## Coverage and known limits (on the page under "How this is worked out")

- The overruled list follows the Constitution Annotated through June 2022 (constitutional only) plus Wikipedia's list.
- The citator has no records yet for decisions of the 2016–2021 Terms, and reads later opinions only where their text is
  on the site, so "limited" is a floor.
- Spot check of the 26 "limited only" events: most read right (Myers by Morrison, Solem by Harmelin, Buckley by
  McCutcheon, Teamsters by Dukes). One misread: Louisville, C. & C. R. Co. v. Letson (1844) is marked limited by Carden v.
  Arkoma (1990), whose sentence says Letson overruled Deveaux; the citator attached the overruling words to the wrong case.
  That is a citator issue (build_citator.py / local_llm_citator.py), not fixed here.
- Supreme Court only. Courts of appeals could follow from the circuit citator (site-data/ccit, red flags from subsequent
  history and en banc overrulings, excluding Supreme Court reversals of the same case), but the circuit index needed for
  decision years is large; left for later.

## Not checked

No browser in the cloud. Needs a look at `#/survival`, `#/survival?by=area`, `#/survival?by=doc&end=odl` at desktop and
phone width, light and dark: chart lines and bands, the tick boxes, table scroll on phones.

## Rebuild

`python scripts/build_survival.py` after build_overruled.py, build_citator.py / build_citator_extras.py and
build_doctrines.py, then `sh scripts/stamp.sh`. No PC data or R2 upload needed.
