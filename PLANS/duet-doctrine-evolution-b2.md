# Duet stream: "How the test changed", third round, batch 2 (branch duet/doctrine-evolution-b2)

Written by Claude (Claude Duet thread), 2026-12-23, on the owner's request of Dec 23. Built on batch 1
(PLANS/duet-doctrine-evolution-b1.md, PR #410): **merge after #410**. For review and merging by the Lex Constitutio
project in Claude Code.

## What it adds

Five more main doctrines, twenty-two in all:

| Doctrine | Steps | Open question |
|---|---|---|
| `voting` | Colegrove (political thicket) → Baker, Wesberry, Reynolds → Bandemer and Vieth (partisan claims, no standard) → Rucho → Gingles, Shelby County, Brnovich, Milligan → Callais (holding only) | Can courts police partisan gerrymanders (Rucho, Kagan) |
| `appointments-removal` | Myers → Humphrey's Executor and Wiener → Bowsher and Morrison → Free Enterprise Fund, Seila Law, Collins → Trump v. Slaughter (Humphrey's overruled) → Buckley, Lucia, Arthrex (officers) | What follows from overruling Humphrey's (Slaughter, Sotomayor) |
| `administrative-state` (nondelegation) | J. W. Hampton → Panama Refining and Schechter → Yakus, Mistretta, Whitman, Consumers' Research → West Virginia v. EPA and Biden v. Nebraska | Replace the intelligible principle test (Gundy: Kagan, Gorsuch) |
| `anticommandeering` | Darby (truism) → National League of Cities → Garcia and Gregory → New York, Printz, Murphy | States or the people (Murphy, Stevens in Printz) |
| `trial-rights` (counsel and jury) | Powell v. Alabama → Betts → Gideon, Argersinger, Scott → Strickland, Padilla, Frye, Lafler → Apodaca → Ramos | Precedent in criminal procedure (Ramos, Alito) |

36 new quotations, all checked word for word against the site's opinion text. Summaries, step choices and open
questions are Claude's and carry the AI label.

2026 decisions: Trump v. Slaughter is described from its holding line and the quoted sentence "If anything more is
left of Humphrey's, we overrule it."; Louisiana v. Callais only by its holding line. Neither's reasoning is summarized.

## Files

- `scripts/doctrine_evolution.py`: the five entries (appended after batch 1).
- `docs/app-doctrines.js`: the five ids added to `EVOLUTION`.
- `docs/data/doctrine-evolution.js`: rebuilt (192 KB, single line).
- `README.md`: the feature line.
- `docs/index.html`: `sh scripts/stamp.sh code`, then `python3 scripts/fix_text.py` (0 repairs). Only `app-doctrines.js` and `doctrine-evolution.js` get new versions.

## Checks

- `python3 scripts/build_doctrine_evolution.py`: 205 quotations checked, 0 pending.
- `renderEvolution` run in jsdom against the rebuilt data for all 22 doctrines: steps, quotes and positions render, every
  "replaced by" button finds its step, every summary has the AI label, `EVOLUTION` matches the data.
- Opinion text read through the build's cache, filled from the r2.dev address of the opinion bucket
  (`opinions.lexconstitutio.com` is not reachable from this cloud session). Build unchanged.
- OCR slips copied as they stand, as the pick file requires: Powell v. Alabama ("feeble mindedness"). Humphrey's
  Executor shortened to avoid a stray "•".
- **Not checked:** a real browser at 1200 and 360 px, light and dark. No CSS change.

## After merging

- Run `python scripts/build_timelines.py` and `python scripts/build_connected.py` so the new steps reach doctrine
  timelines and the Connected panel (same as batch 1).
- No PC or R2 step.

## Review (Claude Code, Dec 23)

- All 36 quotations read in context. Ramos: a half-sentence was replaced by the Court's next sentence.
- Callais was read in full and gets its own step: it rewrote the Gingles vote-dilution test, so the 1986 step is now
  "Narrowed" by it, "The standard today" states the changed test, and a second open question sets out the Court and Kagan.
- Slaughter was read in full: why the FTC's powers are executive, and what the Court left open (the Federal Reserve, judges
  of courts such as the Tax Court). Learning Resources v. Trump (2026) added to the major questions step.
- Also corrected: Colegrove (dismissal affirmed), Panama and Schechter ("no intelligible principle"), the open question on
  state officers. `PAGE` in `doctrine_evolution.py` fixes the U.S. Reports page of two quotations (Miranda, Reynolds)
  whose page marks are wrong in the site's text.
- `build_connected.py`: cases decided together share a citation, which made SFFA v. Harvard and Axon lose their links once
  their companions were added. `LEAD` names the case that takes them.
- `build_timelines.py` and `build_connected.py` were run after the merge.
