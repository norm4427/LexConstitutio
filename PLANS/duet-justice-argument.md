# Justices at oral argument (Duet stream, branch duet/justice-argument)

Idea 4 of the data-integration brainstorm (Dec 20 2026; Jack asked to work through it). Per-justice, per-Term argument
figures already fed the Oral argument page (#/arguments) but never appeared on a justice's own page.

## What it does

Every justice who sat from October Term 2004 on (when transcripts began naming the justice speaking) gets an
"At oral argument" panel on #/justice/<id>, under the positions by doctrine:

- a bar per Term of words per argument, with the bench's median that Term as a tick;
- a table, newest Term first: arguments the justice spoke in, words per argument with the rank among the bench
  ("1st of 9"), questions and cut-ins per argument, each Term linking to #/arguments for that Term; the current Term is
  marked "so far";
- the words that set the justice apart in their latest Term, each linking to the Term's argument search.

Terms on the bench with no words at argument are kept as rows ("0 of 59", dashes) rather than dropped, so Justice Thomas's
silent Terms (2004, 2006-2011, 2013, 2014, 2016, 2017) show. "On the bench" means joined by December 31 of the Term's
first year and still serving on March 1. A justice is matched by surname only among those who sat in or after 2004, so
the 1940s Justice Robert H. Jackson gets nothing.

## Data and code

No new data: `docs/data/argstats-terms.js` (scripts/build_argument_analysis.py, 50 KB, loaded when the panel opens).
`mountJustice` and `justiceRows` in `docs/app-argument.js`; styles in `docs/styles-argument.css` (which that module
injects); the hook in `renderJustice` (docs/app.js). The bench for the rank and median is the justices who spoke in at least
a third of the Term's arguments, which drops the parser's few stray labels (BREYRE, PRELOGAR and the like).

## Checks

- `node tests/justice-argument.cjs`: Jackson's OT 2025 figures against the Term table (1st of 9), Robert H. Jackson gets
  none, Rehnquist only OT 2004 as Chief, Thomas's 11 silent Terms, no stray label in any Term's bench, and every justice
  who sat since 2004 (and no earlier one) gets the panel. `node tests/argument.cjs` still passes.
- Not checked in a real browser from the cloud; the chart in particular needs a look at desktop and phone width, light and
  dark.
