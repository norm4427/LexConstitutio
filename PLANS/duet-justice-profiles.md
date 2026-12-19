# Duet stream: justice profiles (branch duet/justice-profiles)

Written by Claude (Claude Duet thread), 2026-12-19. For review and integration by the Lex Constitutio project in Claude Code.
Storyboard: features track, item 7 ("justice profiles (M)"); Research Features Roadmap item 12.

## What it adds

Three sections on every justice page (`#/justice/<id>`), between the opinion lists and the ratings:

1. **Positions by doctrine.** One row per doctrine page where the justice cast at least three votes (the same cases and the
   same counting as the doctrine page's Justices view): votes, how many in dissent (with the justice's overall dissent
   rate in the lede as a baseline), opinions written (for the Court, concurring, dissenting) and, where the doctrine has
   two camps, a bar showing which camp the votes supported (AI-labelled: the camps and the case labels are Claude's, from
   `data/doctrine_labels.json`). Ten rows show; "Show all" opens the rest. Narrower doctrines sit in a collapsed list.
   Opening a row lists the top opinions the justice wrote in that doctrine (ranked as on the doctrine page) and links to
   the doctrine's Justices view.
2. **Most-quoted passages.** Up to six passages of the justice's own opinions that later Supreme Court opinions quote
   most often (from `docs/data/key-passages/`, i.e. the citator). Shown in the opinion's own words, widened to the whole
   sentence; the words later opinions quote are highlighted; caption gives case, U.S. Reports page, which opinion
   (of the Court, concurring, dissenting), how many later opinions quote it, and "Read in the opinion" (opens the reader
   at the passage when the sentence occurs once in the case).
3. **How later decisions treated these opinions for the Court.** The justice's majority opinions that carry a citator
   flag (overruled, in part, repudiated, limited, questioned), grouped by flag, from `LexFlags` (app-flags.js). Computed
   in the browser; no new data.

No Claude-written prose is shown anywhere in these sections. The only AI element is the camp bar, labelled AI.

## How passages are checked (scripts/build_justice_profiles.py)

- **Who wrote it.** A key passage is credited to a justice only when the case's lineup in `votes.js` names exactly one
  writer of that kind of opinion (majority = wrote the opinion, concurrence, dissent) and, when the passage carries a
  surname, it matches (`Jr.`/`II` stripped). 99 passages with no single writer are dropped.
- **Where it is.** Later opinions alter quotations (`[t]he`, `swee[p]`, ellipses, a changed comma). The build finds the
  passage from the quotation's own words in order (each word exact; a bracket stands for a few characters, an ellipsis
  for an omitted stretch; at least six words), in the opinion text the site serves (`docs/data/op/`, else the R2 mirror,
  cached under `data/raw/justice_profiles/`, gitignored). It must sit in that justice's opinion (the scan's opinion
  kind and author); where the scan runs all opinions together as one block, it is marked "whole-case text".
- **What is shown.** The opinion's own characters, never the later opinion's altered copy (OCR quirks such as
  `that.while` stay as scanned). Highlight boundaries snap to whole words.
- **Left out.** Passages where the opinion itself is quoting someone else (an open quotation mark before the words, or
  most of the passage inside quotation marks): 74 dropped. Also 24 not found, 22 found only in another justice's opinion.
- Result (this run): 424 passages for 79 justices; 200 matched the later quotation word for word, 230 needed its
  alterations undone; 17 whole-case text. Doctrine rows: 3,180 for 105 justices across 110 doctrines.
- The build stops and writes nothing if a count doesn't add up (dissents > votes, written > majority votes, camp votes
  > votes) or a case or doctrine is unknown.

## Files

- `scripts/build_justice_profiles.py` (new): writes `docs/data/justice-profiles/<id>.js`, one single-line file per
  justice (`window.JUSTICE_PROFILES=Object.assign(...)`), 105 files, 694 KB in all, 0.4 to 19 KB each. `--probe`, `--offline`.
- `docs/app-justice-profile.js` (new): the three sections; loaded on first visit to a justice page.
- `docs/styles-justice.css` (new): small additions; tables and quote cards reuse `.dj-*` and `.dv-q` from
  styles-doctrines.css, so dark mode and the phone layout follow theirs.
- `docs/app.js`: a `#justice-profile` slot and a 2-line hook in `renderJustice`; the Justices page blurb mentions the
  new sections.
- `docs/index.html`: stylesheet link; restamped by `sh scripts/stamp.sh`. `python3 scripts/fix_text.py`: 0 repairs.
  `docs/data/asof.js` unchanged.
- `README.md`: feature line and build line.

## Checked

- `node --check` on app.js and app-justice-profile.js.
- The module rendered in Node with jsdom against the real data (votes, scotus, case_impact, citator flags, real
  app-flags.js) for Holmes, Scalia, Thomas, Ginsburg, Barrett, Jackson, Jay and Cushing: rows, hidden rows, quotes,
  highlights (none empty), "Read in the opinion" links (6 of 6 where shown), flagged-opinion lists, no empty case links.
  Justices with no data (Jay) render nothing.
- Read through the passages for Holmes, Thomas, Kagan, Gorsuch, Sotomayor, Jackson, Harlan and Thurgood Marshall.

**Not checked:** a real browser. This cloud session can't download a browser (the Playwright download host is disabled),
so nothing was looked at in Chrome at 1200 px or 360 px, light or dark. Please look at `#/justice/oliver-wendell-holmes-jr`
and `#/justice/clarence-thomas` at both widths and themes, open a doctrine row, press "Show all", and follow one "Read in
the opinion" link to make sure the reader lands on the sentence.

## Left for later

- **Interpretive method over time** (the roadmap's third part): needs the local model's method tags on opinion passages
  (Roadmap item 11, PC). Once those exist, add a per-justice method-by-decade chart to this module.
- John Marshall and other early justices have few or no quoted passages because `key-passages/` only has passages
  whose opinion text was on hand when it was built; rebuilding key passages on the PC with all R2 opinions, then
  re-running this script, would add them.
- Camp bars only count cases Claude labelled into a camp, so most doctrines show "too few" for most justices.

## PC steps at integration

None required. Optionally, after any rebuild of `key-passages/`, `doctrines.js` or `votes.js`:

```
python scripts/build_justice_profiles.py
sh scripts/stamp.sh
python scripts/fix_text.py
```
