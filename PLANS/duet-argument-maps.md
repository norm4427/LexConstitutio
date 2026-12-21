# Duet stream: argument maps (branch duet/argument-maps)

Written by Claude (Claude Duet thread), 2026-12-20. For review and integration by the Lex Constitutio project in Claude Code.
Storyboard features track item 7, "argument maps (L)", the next item after "How the test changed" (PLANS/duet-doctrine-maps.md,
PLANS/duet-doctrine-evolution-more.md). Roadmap entry: ops/Research Features Roadmap.md, B9 ("competing positions side by side
with quotes ... Start with 2-3 doctrines").

## The plan

"How the test changed" follows a doctrine's test across decades. An argument map does the other half of B9: it opens one
landmark decision and shows how its opinions argued.

- **The question** the Justices split over, in plain words, the case, what it was about, and how the Court answered (with the
  vote, and the Court's own holding line from `casesum`).
- **The sides**: each competing answer, with who took it and a short summary. A side may gather more than one opinion (the
  Court's opinion with a concurrence that argues the same way).
- **The arguments**, one card each: a one-sentence claim (AI) and the opinion's own words that make it (checked quotations,
  in the same cards as the evolution view, with "Read in the opinion" links to the passage).
- **Sorted by kind**, in rows across the sides: text and principle, history, structure and the courts' role, precedent, the
  facts and the record, purposes and consequences. The kinds match the interpretive-method tags planned in B11, so the two
  can be joined later.
- **Who answers whom**: each card has "Answers" buttons to the arguments it responds to, and "Answered by" buttons for the
  replies it drew (computed from the same links). A button scrolls to the card and highlights it.
- **At a glance**: a small table of each side's arguments by kind (dots in the side's colour). Tapping a kind shows only that
  row; "Show all" or any answer button clears it.
- **What came next**: one sentence and a link to the step of "How the test changed" that followed (`?by=evolution&step=<id>`,
  a new parameter that scrolls to and highlights that step). The evolution tab links back to the argument map.

Route: `#/doctrines/<id>?by=arguments` ("Argument map" tab, shown for doctrines in `ARGMAPS`). Optional `&map=<id>` scrolls to
one map when a doctrine has several.

## Pilot

Four doctrines, one map each, chosen because the opinions argue directly against each other and the site has the full text
of every opinion locally (`docs/data/op/`), so every check runs without the R2 mirror:

| Doctrine | Decision | Sides | Arguments |
|---|---|---|---|
| `second-amendment` | District of Columbia v. Heller (2008) | Scalia (Court); Stevens (militia right); Breyer (interest balancing) | 19 |
| `commerce-clause` | United States v. Lopez (1995) | Rehnquist (Court) with Kennedy; Thomas (reconsider substantial effects); Breyer with Souter (rational basis) | 17 |
| `fourth-amendment` | United States v. Jones (2012) | Scalia (Court, trespass); Alito concurring in the judgment (privacy); Sotomayor (both) | 13 |
| `affirmative-action` | Grutter v. Bollinger (2003) | O'Connor (Court) with Ginsburg; Rehnquist with Kennedy (racial balancing); Thomas (colorblind) | 15 |

64 arguments, 98 quotations, 108 answer links.

## Files

- `scripts/argument_maps.py`: the picks (questions, sides, claims, quotations, answer links, the "what came next" step).
  Claims and summaries are Claude's and shown with the AI label.
- `scripts/build_argument_maps.py`: builds `docs/data/argument-maps.js` (single line, about 46 KB). Uses the evolution build's
  quotation check (`build_doctrine_evolution.check`: word for word, the right opinion, the passage link only when the words
  are unique in the case, the Court's PDF for cases listed in `doctrine_evolution.PDF`). It adds:
  - an **author check**: the Justice named must be the first-named author of the opinion that holds the words. The shards
    head a joined dissent "Justice Stevens, with whom Justice Souter, Justice Ginsburg, and Justice Breyer join", so the
    plain check would accept a Stevens sentence labelled as Breyer's. Tested: that mislabel is now refused.
  - `judgment:Name` for an opinion concurring in the judgment only (Alito in Jones), checked as that Justice's
    concurrence and shown as "Alito, concurring in the judgment".
  - structure checks: known kinds, unique ids, every "answers" link points at an argument on another side, every
    "what came next" step exists in `doctrine-evolution.js`, and `ARGMAPS` in `docs/app-doctrines.js` matches the data.
  - `--probe` and `--allow-pending` as in the evolution build.
- `scripts/build_doctrine_evolution.py`: the build steps now sit in `main()` behind `if __name__ == '__main__'`, so the
  argument-map build can import the check without rebuilding the evolution file. No change to what it checks or writes.
- `docs/app-doctrines.js`: `ARGMAPS`, the tab, `renderArguments()`. The evolution view's quotation card, case link and cite
  helpers are lifted out (`dvQuote`, `dvCaseLink`, `dvCite`, `dvFlash`) so both views share them; `DV_WHO.judgment`;
  `renderEvolution` takes `params` for `?step=` and shows a one-line link to the argument map.
- `docs/styles-doctrines.css`: `.am*` styles. Sides use the camp palette (`--ck0..2`), already stepped for light and dark.
  Under 760px the side columns stack and each card shows its side's name and colour.
- `tests/argument-maps.cjs`: renders the tab for every doctrine against the shipped data, with no DOM library (the same
  style as `tests/doctrine-timelines.cjs`).
- `README.md`: feature description and the build chain.
- `docs/index.html`: `sh scripts/stamp.sh`, then `python3 scripts/fix_text.py` (0 repairs). `docs/data/asof.js` was put
  back after stamping, as in the earlier Duet streams: in this sparse checkout `build_asof.py` sees only a few data files.

## Checks

- `python3 scripts/build_argument_maps.py`: 98 quotations checked against the named opinion in the local opinion text,
  0 pending, 0 problems, on the first run.
- `node tests/argument-maps.cjs`: 4 maps, 64 arguments, 98 quotations shown, all 108 answer buttons point at cards on the
  page, every claim carries the AI label, nothing prints "undefined".
- `node tests/doctrine-timelines.cjs` still passes (125 timelines).
- In jsdom (not committed): the kind filter hides the other rows and shows "Show all"; an answer button clears the filter,
  scrolls and highlights its target; `?by=evolution&step=history` highlights that step, and the evolution tab shows the link
  to the argument map.
- `python3 scripts/build_doctrine_evolution.py --probe --allow-pending` still runs after the `main()` change.
- **Not checked:** a real browser at 1200px and 360px, light and dark. This cloud session has no browser for local pages.
  Please look at `#/doctrines/second-amendment?by=arguments` (three sides) and `#/doctrines/fourth-amendment?by=arguments`
  on both widths and themes, and tap a kind in "The arguments at a glance".

## Found along the way

- The opinion mirror moved: `OPINION_INDEX.base` is now `https://opinions.lexconstitutio.com/scotus/op/`, which cloud
  sessions can't reach, and the old `pub-5930371dc67b4fc1a53cbb336a43c187.r2.dev` address now answers 404 for opinion
  shards. So the evolution build (and any cloud build that reads opinions from R2) can't run in the cloud until
  `opinions.lexconstitutio.com` is on the cloud's allowed hosts. This pilot avoided it by using only cases whose text is in
  the repo.

## Next maps (not done here)

Good candidates, with full local text: Employment Division v. Smith (free exercise; note that the shard runs its opinions
together, so concurrence quotes would be checked against the whole case), Planned Parenthood v. Casey (abortion; stare
decisis), Town of Greece v. Galloway (establishment), Dennis v. United States (incitement), Wickard v. Filburn and NFIB v.
Sebelius (commerce). Cases on R2 only (Bruen, Dobbs, Kennedy v. Bremerton, Loper Bright, SFFA, Crawford) need the opinion
host reachable, or the Court's PDF for the newest ones.

## PC steps

None required. Optional: `python scripts/build_argument_maps.py` (all its cases are local, so it runs offline), then
`sh scripts/stamp.sh` and `python scripts/fix_text.py`, and the browser look above.

Not touched: ops/Storyboard.txt, HANDOFF.md, Codex items, other streams' files.
