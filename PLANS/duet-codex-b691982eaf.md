# Codex checkpoint b691982eaf, carried onto main (Dec 22, 2026)

Codex ran out of weekly usage and the owner saved its work as commit b691982eaf (pushed as `codex/b691982eaf`).
It was built on 4be08f1c, which main had passed by 295 commits. This branch (`duet/codex-b691982eaf`) applies it to
current main.

## What the commit adds

- OLC volumes 1–6: reviewed opening-page indexes (`data/executive/olc-1.json` … `olc-6.json`) and 26 further openings
  or corrected destinations in later volumes (`olc-additions.json`): 205 new catalog entries (1,477 → 1,682).
- Attorney General opinions: three volume 2 transcriptions (refund of moneys, pardons and forfeitures, Navy agents in
  the recess), so 14 of 278 selections have opinion text.
- Illinois Rules of Evidence: 61 rules (`docs/data/state-materials/il-evidence.js`, adapter `scripts/fetch_rules_a_il.py`).
- Decision below: 32 more state appeals (104 reviewed, 94 direct links) in `data/decision-below.tsv` and `docs/data/sc-below.js`.
- Tests: `test_coverage_readers.py` (reviewed openings, volume 2 transcriptions), `test_decision_below.py`, `test_rules_il.py`.

## How it was merged

- Code, data, plans and tests applied cleanly.
- `site-data/executive/*.js` conflicted: since Codex's build, main ran the text clean-up passes (45a50a31f, d2f4aaa93,
  3543f40d4: gaps inside words, line-end hyphens, "per se"). Instead of picking one side, main's files were kept and the
  catalog was rebuilt with Codex's builder in `--supplement` mode, which reads main's (cleaned) page text. Every new
  opening passed the builder's date, heading and page-number checks against the cleaned text.
  www.justice.gov can't be reached from the cloud, so posted opinions (`recent.js`) were reused as they are on main
  rather than re-downloaded; they're unchanged.
- Result: the same 1,682 entries, ids, titles, dates and books as Codex's own build, except ten volume 13 titles that now
  read "of" where Codex's had "o f" (main's fix). Four more entries count as constitutional topics because the cleaned
  text matches the topic words.
- `ops/Storyboard.txt`: Codex's count updates merged into main's wording of the Codex items. No item is marked done;
  they're open queues.

## Checks

`python -m pytest tests/test_coverage_readers.py tests/test_decision_below.py tests/test_rules_il.py
tests/test_state_materials.py tests/test_rules_wy.py tests/test_texas_rules.py`: 19 passed, 104 subtests.
`scripts/text_check.py` on every changed data file: no new garbled passages (the one in `olc-4B.js` is on main already).
Not done here: a browser look at `#/executive` and the Illinois rules reader at desktop and phone width.

## After merge (PC)

Nothing needs uploading: `site-data/` goes to R2 through the "Site data to R2" workflow on push to main.
Rebuild what reads these files:

    python scripts/build_connected.py      # Connected panel uses site-data/executive (needs data/raw/crs, fetched when missing)
    node tests/connected.cjs

and the search build if it indexes executive opinions (`build_search_v2.py`), as after any executive rebuild.
On the PC, a full `python scripts/build_executive.py` (with the justice.gov cache) reproduces this branch's catalog.
