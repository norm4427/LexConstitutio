# Duet stream: "How the test changed", third round, batch 3 (branch duet/doctrine-evolution-b3)

Written by Claude (Claude Duet thread), 2026-12-23, on the owner's request of Dec 23. Batches 1 and 2 are on main (Claude Code merged them, corrected, as #417). Built on batch 2
(PLANS/duet-doctrine-evolution-b2.md); main has been merged in, so this branch now adds batch 3 only.

## What it adds

Five more main doctrines, twenty-seven in all:

| Doctrine | Steps | Open question |
|---|---|---|
| `procedural-due-process` | Goldberg → Roth and Sindermann → Arnett's "bitter with the sweet" (rejected) → Mathews → Loudermill → Hamdi (applied) | none |
| `substantive-due-process` | Meyer and Pierce → Griswold and Loving → Bowers (overruled) → Glucksberg → Lawrence and Obergefell → Dobbs | History and tradition or reasoned judgment (Obergefell, Roberts, Thomas in Dobbs) |
| `sovereign-immunity` | Chisholm (cases only) → Fitzpatrick → Union Gas (overruled) → Seminole Tribe, Alden, Allen v. Cooper | Text or structure (Alden, Souter in Seminole) |
| `section-five` | South Carolina v. Katzenbach and Katzenbach v. Morgan → Boerne → Kimel, Garrett, Hibbs, Lane | Keep congruence and proportionality (Lane, Scalia) |
| `campaign-finance` | Buckley → Austin and McConnell (overruled in part) → Bellotti and Citizens United → Arizona Free Enterprise, McCutcheon, Cruz → Colorado I and II (replaced) → NRSC v. FEC (2026) | What counts as corruption (Citizens United, Stevens) |

35 new quotations, all checked word for word against the site's opinion text. Summaries, step choices and open
questions are Claude's and carry the AI label. After Claude Code's review of #410 and #413 read the 2026 cases in full,
NRSC v. FEC (2026) was read in full too (opinion and dissent) and has its own step, with Colorado II as the step it
replaced, instead of a holding-only "Later decisions" step. 35 quotations in this batch.

## Files

- `scripts/doctrine_evolution.py`: the five entries (appended after batch 2).
- `docs/app-doctrines.js`: the five ids added to `EVOLUTION`.
- `docs/data/doctrine-evolution.js`: rebuilt (228 KB, single line).
- `README.md`: the feature line.
- `docs/index.html`: `sh scripts/stamp.sh code`, then `python3 scripts/fix_text.py` (0 repairs). Only `app-doctrines.js` and `doctrine-evolution.js` get new versions.

## Checks

- `python3 scripts/build_doctrine_evolution.py`: 243 quotations checked, 0 pending (after merging main with Claude Code's corrections to batches 1 and 2).
- `renderEvolution` run in jsdom against the rebuilt data for all 27 doctrines: steps, quotes and positions render, every
  "replaced by" button finds its step, every summary has the AI label, `EVOLUTION` matches the data.
- Opinion text read through the build's cache, filled from the r2.dev address of the opinion bucket.
- Quotes shortened to avoid OCR slips: Seminole Tribe ("uncon-senting"), Alden ("suit.is"), Boerne ("must-be").
  McCutcheon's plurality is labelled "majority" with no author in the site's text, so the quote is checked as the lead
  opinion and shown as the plurality (Roberts).
- **Not checked:** a real browser at 1200 and 360 px, light and dark. No CSS change.

## After merging

- Run `python scripts/build_timelines.py` and `python scripts/build_connected.py` (as for batches 1 and 2).
- The Dobbs shard on R2 now has its concurrences separated; the `PDF` entry for Dobbs in `doctrine_evolution.py` is no
  longer needed for the quote that used it, but it is harmless (the site's text is tried first). Left as is.
- Main doctrines still without the tab: federal jurisdiction, equal protection, free speech, preemption, war powers,
  separation of powers, state action, judicial review, taxing and spending, incorporation, interpretation, presidential
  immunity.

## Review (Claude Code, Dec 23)

- All 33 quotations read in context. One swapped (Souter in Seminole Tribe: an unfinished sentence that did not state his view).
- Sovereign immunity: Chisholm was shown as replaced by Fitzpatrick; it is now replaced by a new step for the Eleventh
  Amendment and Hans. Another new step covers immunity given up in the Constitution itself (Katz, PennEast, Torres), which
  the standard today had left out.
- Campaign finance: NRSC v. FEC (2026) read in full. It overruled what was left of Colorado II, so Colorado II and NRSC are
  now steps of their own, and the standard today says so.
- Lawrence and Obergefell run "2003 to today": Dobbs left them in place.
- Timelines and the Connected panel rebuilt.
