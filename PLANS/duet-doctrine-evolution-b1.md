# Duet stream: "How the test changed", third round, batch 1 (branch duet/doctrine-evolution-b1)

Written by Claude (Claude Duet thread), 2026-12-23, on the owner's request of Dec 23 ("How the test changed for more
doctrines … in batches of four or five"). For review and merging by the Lex Constitutio project in Claude Code.
Earlier rounds: PLANS/duet-doctrine-maps.md (#48) and PR #55.

## What it adds

Five more doctrines, seventeen in all. All five are main doctrines (no parent in `doctrines.js`), chosen among the
most-litigated ones whose test the Court has replaced or reshaped:

| Doctrine | Steps | Open questions |
|---|---|---|
| `takings` | Mahon (too far) → Penn Central factors → Loretto and Lucas (per se rules) → Agins "substantially advances" (dropped by Lingle) → Nollan, Dolan, Koontz, Sheetz (exactions) → Williamson County (replaced by Knick) → Knick and Cedar Point → Berman, Midkiff, Kelo (public use) | Economic development as public use (Kelo majority, O'Connor, Thomas) |
| `standing` | Mellon (direct injury) → Flast and Hein (taxpayers) → Data Processing and Sierra Club (injury in fact) → Allen v. Wright and Lujan → Spokeo and TransUnion → Lexmark (zone of interests) | Special solicitude for states (Massachusetts v. EPA, Roberts); who decides what is concrete (TransUnion, Thomas) |
| `self-incrimination` | Voluntariness → Miranda → Harris, Innis, Quarles, Berghuis → Dickerson → Vega v. Tekoh | What kind of rule Miranda is (Dickerson, Scalia, Kagan in Vega) |
| `dormant-commerce` | Cooley → Dean Milk and Philadelphia v. New Jersey → Pike → Complete Auto and Quill → Wayfair → National Pork Producers | Pike balancing (Gorsuch plurality, Roberts) |
| `punishment` | Trop (evolving standards) → Furman → Gregg and Woodson → Penry and Stanford (overruled) → Coker, Atkins, Roper, Kennedy v. Louisiana, Graham, Miller → Baze, Glossip, Bucklew | Whose judgment decides (Roper majority, Scalia) |

47 new quotations, all checked word for word against the site's opinion text by `build_doctrine_evolution.py`; no new
PDF checks. Summaries, step choices and open questions are Claude's and carry the AI label on the page.

## Files

- `scripts/doctrine_evolution.py`: the five entries (appended).
- `docs/app-doctrines.js`: the five ids added to `EVOLUTION`.
- `docs/data/doctrine-evolution.js`: rebuilt (152 KB, single line).
- `README.md`: the feature line.
- `docs/index.html`: `sh scripts/stamp.sh code` (only the two changed files get new versions), then `python3 scripts/fix_text.py` (0 repairs).

## Checks

- `python3 scripts/build_doctrine_evolution.py`: 169 quotations checked, 0 pending (167 against the opinion text, 2
  against the Court's PDF, both from earlier rounds).
- `renderEvolution` run in jsdom against the rebuilt data for all 17 doctrines: every step, quote and position renders,
  every "replaced by" button finds its step, every summary has the AI label, and `EVOLUTION` matches the data.
- Opinion text came from the R2 mirror. `opinions.lexconstitutio.com` (the base in `op-index.js`) is not reachable from
  this cloud session, so the shards were read from the r2.dev address of the same files into the build's cache
  (`data/raw/doctrine_evolution/`); the build itself is unchanged.
- **Not checked:** a real browser at 1200 and 360 px, light and dark (no Chrome in this session). No CSS or layout change.

## After merging

- `docs/data/timelines/` and the Connected panel read `doctrine-evolution.js`. The new steps appear there after the next
  `python scripts/build_timelines.py` and `python scripts/build_connected.py`. I didn't run them here: this sparse cloud
  checkout gives different timelines even for unchanged main, and `build_connected.py` fetches from everycrsreport.com.
- No PC or R2 step otherwise.

## Notes for review

- OCR slips avoided by shortening quotes (Mahon, Allen v. Wright).
- Pork Producers: the Gorsuch passage on weighing is shown as a plurality opinion; the open-question text says he wrote
  for three Justices on that point.
- Not touched: ops/Storyboard.txt, HANDOFF.md, the build script.

## Review (Claude Code, Dec 23)

- All 47 quotations read in context: words, page and Justice are right. Three were swapped for ones that support their step
  better (Wayfair on nexus, Pork Producers on effects outside the state, Roper on the Court's own judgment); see the script.
- Summaries corrected against the opinions: Lucas (remanded on state property law), Miranda (one of the four judgments was
  affirmed), Scalia's Dickerson dissent, Wayfair (vacated and remanded), Trop (a plurality; Brennan on another ground),
  Pork Producers (six Justices kept Pike), Roper (O'Connor did use her own judgment), Williamson County (finality rule
  stands), Cedar Point (its exceptions), Massachusetts v. EPA. Injury in fact is no longer marked "Replaced" by Lujan.
- `build_timelines.py` and `build_connected.py` were run after the merge.
