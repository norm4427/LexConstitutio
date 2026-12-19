# Duet stream 10: doctrine evolution pilot (branch duet/doctrine-maps)

Written by Claude (Claude Duet thread), 2026-12-18. For review and integration by the Lex Constitutio project in Claude Code.

## What it adds

A "How the test changed" tab on three doctrine pages (`#/doctrines/<id>?by=evolution`):

- **Second Amendment** (`second-amendment`): Miller militia reading → Heller individual right → McDonald incorporation → lower courts' two-step test (rejected) → Bruen text and history → Rahimi "principles, not a law trapped in amber" → 2026 applications (Wolford v. Lopez, United States v. Hemani). Open questions: is history the right measure at all; 1791 or 1868; how close must a historical analogue be.
- **Establishment Clause** (`establishment`): Everson's wall → Lemon test → O'Connor's endorsement test → historical practices line (Marsh, Van Orden, Town of Greece, American Legion) → Kennedy v. Bremerton (Lemon and endorsement abandoned). Open questions: what counts as coercion; history, neutrality or legal judgment.
- **Free Exercise** (`free-exercise`, added as a third pilot): Sherbert/Yoder compelling interest → Smith → Lukumi → RFRA and City of Boerne → Fulton → Mahmoud v. Taylor (2025 Term). Open question: should Smith be overruled.

Each step has a status badge (current law, replaced, abandoned, rejected, narrowed, still the foundation, applied), the year range, what replaced it (a button that scrolls to that step), a short summary, verbatim quotations, and the cases with their holding text from `casesum` (supremecourt.gov holding, else Oyez summary). Open questions put the competing positions side by side, each with its own quotations.

## Files

- `scripts/doctrine_evolution.py` — the picks: steps, statuses, summaries, quotations and open questions. Summaries are written by Claude and shown with the AI label.
- `scripts/build_doctrine_evolution.py` — builds `docs/data/doctrine-evolution.js` (single line, ~32 KB). Checks every quotation word for word (whitespace, curly quotes and dashes normalized, as in `build_doctrine_texts.py`) against the opinion text named for it: the local shard in `docs/data/op/`, else the R2 shard (cached in `data/raw/doctrine_evolution/`, gitignored). It also checks the quote is in the right opinion (majority, plurality, concurrence, dissent and author). A quote gets a "Read in the opinion" passage link only when the text occurs once in the whole case, so the opinion reader's passage finder can't land on the wrong copy. Falls back to quotations already verified in `doctrine-texts.js` / `key-passages` (marked as such). Stops on any miss; `--allow-pending` writes anyway and leaves unverifiable quotes out of the page (they show "Quotation pending a text check"). `--probe` prints the check results without writing. Also checks that the `EVOLUTION` list in `docs/app-doctrines.js` matches the data.
- `docs/app-doctrines.js` — `EVOLUTION` set, the new tab, `renderEvolution()`.
- `docs/styles-doctrines.css` — `.dv*` styles (timeline rail, badges, quote cards, side-by-side positions; stacks under 640px; uses theme variables so dark mode follows).
- `README.md` — feature description and the build chain line.
- `docs/index.html`, `docs/data/asof.js` — `sh scripts/stamp.sh`, then `python3 scripts/fix_text.py` (0 repairs).

## What was checked

- 31 quotations verified verbatim by script: 28 against the named opinion in a local shard, 1 against the whole-case block (Smith: the shard lumps all opinions into one "majority" block, so O'Connor's concurrence is checked against the block and its attribution is not machine-checked; the page marks it "whole-case text"), 2 against `doctrine-texts.js`.
- 28 passage links go to a single, unique passage in the opinion reader.
- `renderEvolution` was run in Node with jsdom against the real data file: 7 / 5 / 6 steps render, every "by" button points at a step that exists, quotes and pending notes render as expected.
- **Not checked:** a real browser at 1200px and 360px, light and dark. This cloud session has no Chrome and the Playwright browser download was blocked. Please look at `#/doctrines/second-amendment?by=evolution` on both widths and themes.

## Needed at integration (PC run)

18 quotation uses (13 distinct passages) wait on opinion text that is only on R2, which this cloud session can't reach: Bruen (2021/20-843), Rahimi (2023/22-915), American Legion (2018/17-1717), Kennedy (2021/21-418) and Fulton (2020/19-123). On the PC:

```
python scripts/build_doctrine_evolution.py
```

Without `--allow-pending` it fetches those shards from R2, and either writes the file with every quotation checked and linked, or lists each miss and writes nothing. If a quote misses, fix its text in `doctrine_evolution.py` (it was written from my reading of the opinion, so a word or punctuation mark may differ) and re-run, then `sh scripts/stamp.sh` and `python scripts/fix_text.py`.

## Notes for review

- Wolford v. Lopez and United States v. Hemani (2026) and Mahmoud v. Taylor are described only by their holding text from `casesum`; I did not write about their reasoning.
- Van Orden is shown as a plurality (Rehnquist); the shard labels it majority, and the build accepts that.
- Other doctrines can be added by putting an entry in `doctrine_evolution.py` and the id in `EVOLUTION`.
- Not touched: Codex items, ops/Storyboard.txt, HANDOFF.md, PC jobs.
