# Circuit courts phase 4 (Duet stream 4)

Branch `duet/circuit-phase4`. Storyboard item: "Circuit phase 4: likelihood score, each side's test quoted, en banc and unpublished labels" (PLANS/circuit-courts.md phase 4; Research Features Roadmap item 6). Built in a cloud session with no access to the opinion text on R2 or the courts' PDFs (the proxy refuses both), so everything here is computed from files already in `docs/data`. A PC run with `--shards` adds more (see "Left for the PC").

## What it adds

- **Signals for Supreme Court review** on split pages (open splits and splits with a petition pending): a count out of 13 with every input shown, never a probability.
  - Circuits on each side: 1 point per circuit after the first, at most 3.
  - Petitions from the split's decisions (cert watch data): 2 if one is pending, 1 if any was filed.
  - Solicitor General: 3 if the United States filed the petition, 2 if the Court invited its views, 1 if it responded for the United States; at most 3.
  - A side that holds a federal statute unconstitutional: 3. Found from the side label (AI-written, so the panel says so) or, with `--shards`, from a holding sentence that cites a U.S.C. section.
  - En banc dissents: 1 each (an en banc decision of the split with a dissent, or a dissent from denial of rehearing en banc in the same case), at most 2.
  - The splits list can sort by the count ("Most review signals") and shows it on open rows.
- **Each side's test in a court's own words**: one sentence per side, shown under the side label with the decision it comes from. In the cloud the sentence comes only from the split's quoted passages, which `build_splits.py` already verified against the opinion text; the builder checks it is a verbatim substring again. With `--shards` it can also come from the majority opinion and is kept only when found verbatim in the shard.
- **Unpublished label**: any decision whose reporter cite is the Federal Appendix (`F. App'x`, `Fed. Appx.`; 22,084 decisions) gets an "Unpublished" tag on court lists, case pages and split pages. The case page's Authority line now says it is not binding precedent (it used to call every decision "Published opinion: binding precedent"), and the "Cited by" tab no longer says later panels are bound by it.
- **En banc label**: `docs/data/circuit-flags.js` marks decisions that later opinions on this site cite with "(en banc)" (138), plus orders denying rehearing en banc that are cited with a dissent from the denial (2). The case page shows "En banc" and says the decision binds until the Supreme Court or a later en banc court overrules it.

## Files

- `scripts/build_split_signals.py` (new): writes `docs/data/split-signals.js` and `docs/data/circuit-flags.js`; `--check` writes the backtest and hand-check samples to `data/raw/splits/signals.md`; `--shards DIR` reads the opinion shards.
- `scripts/build_splits.py`: `--group` now runs the signals builder at the end (with `data/raw/circuits/shards` when it exists).
- `tests/test_split_signals.py` (new): `python -m unittest tests.test_split_signals`.
- `docs/app-circuits.js`, `docs/styles-circuits.css`: the panel, tests, labels and sort.
- `README.md`: the new script.

## Checks (December 18, 2026)

- Backtest: 74 splits the Court took up or resolved against 807 still open. Using only the signals that don't come from the Court's own docket (circuits, statute, en banc), AUC 0.51; mean count 2.08 against 2.06. The non-docket signals do not separate the splits the Court took up, so the page says the count is a checklist and not a forecast, and says why.
- Count distribution over all 881 splits: 1: 300, 2: 198, 3: 363, 4: 11, 5: 4, 6: 3, 8: 1, 9: 1.
- En banc flags: 22 of the first 22 in the hand-check sample are en banc decisions (checked against the cite and the court's known en banc opinions, e.g. Harrison v. Gillespie, 640 F.3d 888; EEOC v. Ford, 782 F.3d 753; United States v. Nasir, 982 F.3d 144). A panel opinion and its en banc opinion have different cites, so the flag goes to the right one.
- Side tests: 28 of 1,802 sides. All 28 read as a holding that matches the side label. A first run picked 36; 8 were dropped after hand checking (one was about the public disclosure bar on a first-to-file side, one was citation debris, four described the split or rejected another reading without stating a rule, and two lost their hyphenated term of art). The filters now err on leaving a side without a test.
- Federal statute held unconstitutional: 1 split (the Horseracing Integrity and Safety Act, already granted). The first rule also caught a Sentencing Guidelines ex post facto case; state laws, the Guidelines, regulations, policies and searches are now excluded.
- The pages were rendered in jsdom (split page open/pending/en banc examples, splits list sorted by signals, an unpublished Fourth Circuit case page, the Ninth Circuit's en banc Aguila-Montes de Oca page, a court list with Unpublished tags) with no script errors. No headless Chrome was available in the cloud session (no browser binary and no download allowed), so the layout at 1200px and 360px, light and dark, is not verified.

## Left for the PC

- Run `python scripts/build_split_signals.py --shards data/raw/circuits/shards --check` (or rerun `build_splits.py --group`): adds en banc flags from captions, tests from the full majority opinions, and statute holdings from opinion text. Review `data/raw/splits/signals.md` before committing.
- Rerun it after each petitions refresh (`cert_watch.py` / `build_pending.py`), e.g. from `scotus_daily.py`, so the petition and Solicitor General inputs stay current. Not wired here, to keep this branch to the files the plan assigns.
- Older years (before 2010) are left out, as the plan says.
- Check the panel and labels in a real browser at 1200px and 360px, light and dark.
- The split page follow button is wired by whichever of streams 3 and 4 merges second (plan doc).
