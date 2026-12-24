# Doctrine evolution, batch 4 (Duet, Dec 24, 2026)

Branch `duet/doctrine-evolution-b4`, built on main at 7090325. Batches 5 and 6 build on this branch and will conflict with it
in `scripts/doctrine_evolution.py`, `docs/data/doctrine-evolution.js`, the `EVOLUTION` set in `docs/app-doctrines.js`,
README.md and the DUET STREAMS line, so merge this one first.

Five new doctrines, 32 in total, 283 quotations (38 new). Picks and summaries are by Claude and the page labels them AI.

| Doctrine | Steps | Open question |
| --- | --- | --- |
| equal-protection | Plessy (replaced by Brown), Brown, Korematsu (abandoned; repudiated in Trump v. Hawaii), tiers with rational basis (Beach, Rodriguez), animus (Moreno, Cleburne, Romer), purpose (Davis, Arlington Heights, Feeney) | Tiers or a sliding scale (Rodriguez majority vs Marshall) |
| free-speech | Chaplinsky categories, O'Brien, content neutrality (Mosley, Ward), no new categories (Stevens, Brown v. EMA, R.A.V.), Reed (narrowed by City of Austin), City of Austin | How broad Reed is (Thomas dissent in Austin vs Kagan in Reed) |
| separation-of-powers | Youngstown and Jackson's categories, Chadha and Clinton v. City of New York, Morrison and Mistretta (narrowed), Zivotofsky | Text or function (Chadha majority vs White) |
| presidential-immunity | United States v. Nixon, Nixon v. Fitzgerald, Clinton v. Jones with Vance and Mazars, Trump v. United States | Criminal immunity (Roberts vs Sotomayor) |
| war-foreign-affairs | Prize Cases, Curtiss-Wright "sole organ" (narrowed by Zivotofsky), Dames & Moore, Quirin/Hamdan/Boumediene | Habeas in wartime (Boumediene majority vs Scalia) |

## What I checked

- Every quotation passes `build_doctrine_evolution.py` word for word (281 against the opinion text, 2 against the PDF), and each
  dissent or concurrence quotation is checked against that Justice's own opinion.
- Votes and line-ups against the opinions: Plessy 7-1 (Harlan alone), Brown unanimous, Korematsu 6-3 (Roberts, Murphy, Jackson),
  Rodriguez 5-4, Romer (Scalia for three), Stevens (Alito alone), City of Austin 6-3 (Thomas with Gorsuch and Barrett; Alito in
  part), Youngstown 6-3 (Vinson for three; the other five in the majority each wrote), Chadha (White and Rehnquist dissenting),
  Zivotofsky (Roberts and Scalia dissenting, Thomas in part), US v. Nixon 8-0 (Rehnquist out), Fitzgerald 5-4, Vance 7-2,
  Trump v. United States 6-3 (Barrett did not join Part III-C on evidence of official acts; Sotomayor and Jackson dissenting),
  Prize Cases 5-4, Boumediene 5-4 (Roberts and Scalia each for four).
- Trump v. United States read in full, not from its holding line: absolute immunity for conclusive and preclusive powers,
  at least presumptive immunity for other official acts, none for unofficial acts, remand to sort the indictment.
- "Replaced" and "narrowed by" pointers: only Plessy is shown as replaced (by Brown). Korematsu is shown as abandoned with
  no "replaced by", since Trump v. Hawaii repudiated it without putting a new test in its place. Reed is narrowed by City of
  Austin. Curtiss-Wright is narrowed, citing Zivotofsky ("This Court declines to acknowledge that unbounded power"), not
  Dames & Moore. Morrison is narrowed without a pointer, since the removal doctrine has its own page.
- Facts quoted in summaries ("equal but separate", "hippie communes", "damned Fascist", "no greater than is essential",
  Mazars' four considerations) are in the opinions.
- jsdom render of all 32 doctrines: steps, labels, jumps and the EVOLUTION list all pass. (The harness flagged the word
  "nullifying" as "null"; I fixed the harness, not the page.)
- `stamp.sh code` then `fix_text.py` (0 repairs); LC_FILES changed only for app-doctrines.js and data/doctrine-evolution.js.

## What I'm unsure of

- Hamdan and Morrison have no opinion text in the local shards (Morrison is on R2); they are cited, not quoted.
- Trump v. Hawaii's shard holds only the majority, so the Korematsu step quotes only the majority's line.
- Curtiss-Wright and Zivotofsky appear on both separation-of-powers and war-foreign-affairs. Claude Code may prefer one home.
- Trump v. Anderson (2024) is left out; it is about Section 3 of the Fourteenth Amendment, not immunity.

## Rebuild steps left (for Claude Code)

- `python3 scripts/build_timelines.py` and `python3 scripts/build_connected.py` on the PC, as for earlier batches (the sparse
  cloud checkout gives different timelines even for unchanged main, so I did not run them).
