# Duet stream: clause drafting history (branch duet/clause-history)

Storyboard item: "clause drafting history: proposals, votes and changes at the 1787 Convention for each clause (L; Farrand's Records and Madison's notes, public domain)". Jack picked it as the next build on Dec 18 2026 (decision 5).

## What it does
- Each Article clause panel on the Annotated Constitution (`#/corner/constitution?c=<id>`) gets a **Drafting history** section and nav link, placed before Founding-era commentary.
- The section is a dated timeline: Virginia Plan (May 29) and New Jersey Plan (June 15) where they bear on the clause, the Committee of the Whole report (June 13), the resolutions sent to the Committee of Detail (July 26), the Committee of Detail report (Aug 6), key floor motions, debate and votes, Committee of Eleven reports (Sept 4-5), the Committee of Style report (Sept 12) and the signed text (Sept 17).
- Every step quotes Madison's notes as the site's library holds them and links the paragraph (`#/library/book/madison/<part>?p=<para>`) and the same day in Farrand's Records (`#/library/book/farrand-1-2/<part>`). Several floor entries on one day fold under one line.
- 39 steps carry a one-line note written by an AI model; each shows an "AI" label and the credit line says so. Stage labels (Virginia Plan, Committee of Detail report...) come from fixed paragraph ranges, not from the model.

## Files
- `scripts/clause_history.json`: curated events (ref = madison:<part>:<paragraph>, kind, optional excerpt and AI note), one per line for review.
- `scripts/build_clause_history.py`: checks every excerpt word for word against `docs/data/lib/madison-<part>.js` (quotes, dashes and spacing normalized), dates each step from the day heading, links Farrand by date, writes `docs/data/clause-history.js` (136 KB, single line). Stops on any miss. `--check` verifies without writing. No network.
- `docs/app-clause-history.js` + `docs/styles-clause-history.css`: the section, loaded lazily by one line in `renderConstitution` (`docs/app.js`); the module adds its own stylesheet, so `index.html` is unchanged.
- `tests/clause-history.cjs`: re-checks quotations, date order, Farrand days, links, and that every AI note is labelled.

## Coverage (Dec 18)
- 87 of 87 Article and Preamble clauses, 439 steps. 22 clauses trace back before Aug 6; 39 include floor motions, debate or votes.
- 36 clauses have only the three drafts (Committee of Detail, Committee of Style, signed text): preamble, house-qualifications, house-vacancies, speaker-impeachment-power, senate-classes, senate-qualifications, vice-president-senate, impeachment-judgments, adjournment-clause, speech-debate, ineligibility-incompatibility, orders-resolutions, borrowing, counterfeiting, define-punish, navy-clause, militia, appropriations, import-export, compact, natural-born, presidential-succession, presidential-compensation, presidential-oath, pardon, take-care, original-jurisdiction, criminal-jury-venue, treason-punishment, congress-assemble, military-regulation, organizing-militia, electors-timing, recess-appointments, property-clause, debts-engagements.
- Amendments are out of scope (the First Congress drafted them; a later pass could use the Annals of Congress and the House and Senate journals).

## How it was checked
- `python3 scripts/build_clause_history.py` and `node tests/clause-history.cjs` pass.
- Headless page test (jsdom, site served on 127.0.0.1) for war-powers, pardon, preamble, supremacy and house-vacancies: section renders, nav link sits in place, stylesheet loads, no script errors. Not checked in a real browser at 1200px and 360px or in dark mode (no Chrome in the cloud session); the CSS uses only the theme variables.
- `sh scripts/stamp.sh` and `python3 scripts/fix_text.py` were run (0 repairs); the stamp's changes to `docs/index.html` and `docs/data/asof.js` were reverted as in the other streams, so the integrator should re-run the stamp.
- The AI notes were read against their paragraphs; two attributions were corrected (stages on the post roads was Pinckney's list; the port-preference text was Sherman's committee report).

## What's left
- Add floor debate for the 36 three-draft clauses, most-litigated first (pardon, natural-born, militia, recess appointments, speech or debate, property clause).
- Farrand vol. III (later recollections) and the other delegates' notes (Yates, King, McHenry, Pierce) are in Farrand vols. I-II but are OCR; they could be quoted once the OCR is checked against page images.
- The cloud session could not reach Avalon, the Library of Congress, Wikisource or the Founders' Constitution (proxy refused them), so everything is drawn from the texts already in the repo.

## Dropped
- Cert-stage watch idea (Storyboard line after this item): dropped by Jack's decision 5 on Dec 18 2026; the live cert watch covers it. Recorded here only; `ops/Storyboard.txt` is the integrator's to edit.
