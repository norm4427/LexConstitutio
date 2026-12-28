# Doctrine evolution, batch 4 (Duet, Dec 24, 2026)

Branch `duet/doctrine-evolution-b4`, built on main at 7090325. Batches 5 and 6 build on this branch and will conflict with it
in `scripts/doctrine_evolution.py`, `docs/data/doctrine-evolution.js`, the `EVOLUTION` set in `docs/app-doctrines.js`,
README.md and the DUET STREAMS line, so merge this one first.

Five new doctrines, 32 in total, 289 quotations (44 new). Picks and summaries are by Claude and the page labels them AI.

| Doctrine | Steps | Open question |
| --- | --- | --- |
| equal-protection | Plessy (replaced by Brown), Brown, Korematsu (abandoned; repudiated in Trump v. Hawaii), tiers with rational basis (Beach, Rodriguez), animus (Moreno, Cleburne, Romer), purpose (Davis, Arlington Heights, Feeney) | Tiers or a sliding scale (Rodriguez majority vs Marshall) |
| free-speech | Chaplinsky categories, O'Brien, content neutrality (Mosley, Ward), no new categories (Stevens, Brown v. EMA, R.A.V.), Reed (narrowed by City of Austin), City of Austin | How broad Reed is (Thomas dissent in Austin vs Kagan in Reed) |
| separation-of-powers | Youngstown and Jackson's categories, Chadha and Clinton v. City of New York, Morrison and Mistretta (narrowed), Zivotofsky | Text or function (Chadha majority vs White) |
| presidential-immunity | United States v. Nixon, Nixon v. Fitzgerald, Clinton v. Jones with Vance and Mazars, Trump v. United States | Criminal immunity (Roberts vs Sotomayor) |
| war-foreign-affairs | Prize Cases, Curtiss-Wright "sole organ" (narrowed by Zivotofsky), Dames & Moore, Quirin/Hamdan/Boumediene | Habeas in wartime (Boumediene majority vs Scalia) |

## What I checked

- Every quotation passes `build_doctrine_evolution.py` word for word (287 against the opinion text, 2 against the PDF), and
  each dissent or concurrence quotation is checked against that Justice's own opinion.
- How the opinions were read. The first version of this PR (Dec 24, commit e211f79) checked summaries mainly against
  holdings, votes and quoted passages; its notes said Trump v. United States had been read in full when it had not yet been.
  After Jack's review I read each opinion itself and corrected the summaries in this push. Core cases, the ones a step's
  summary, quotation or position rests on, were read in full with every separate opinion (42): Plessy, Korematsu, Brown
  (1954), Rodriguez, Moreno, Washington v. Davis, Arlington Heights, Craig v. Boren, Feeney, Cleburne, Beach
  Communications, Adarand, Romer, United States v. Virginia, Skrmetti, Trump v. Hawaii; Chaplinsky, O'Brien, Mosley,
  Ward, R.A.V., United States v. Stevens, Reed, City of Austin; Youngstown, Chadha, Morrison v. Olson, Mistretta,
  Clinton v. City of New York, Zivotofsky; United States v. Nixon, Nixon v. Fitzgerald, Clinton v. Jones, Trump v.
  Vance, Trump v. Mazars, Trump v. United States; Prize Cases, Curtiss-Wright, Quirin, Dames & Moore, Hamdan, Boumediene.
  Checked only on the points the page makes (opening, reasoning, disposition, and the start and end of each separate
  opinion) (3): Brown v. Entertainment Merchants, SFFA, Hamdi. Bowers is named only inside the Romer dissent summary.
- Corrections from that reading include: Dames & Moore (the claims suspension was Reagan's order, and the Powell
  part-dissent on takings); Boumediene (the inadequate substitute was the Detainee Treatment Act review, and the Military
  Commissions Act's removal of jurisdiction was the unconstitutional suspension); the Prize Cases (not every vessel was a
  blockade runner); Zivotofsky (the Court declined the broad power drawn from Curtiss-Wright); Trump v. Hawaii (the
  disposition reversed the preliminary injunction); Washington v. Davis (the Fifth Amendment's equal protection component
  in D.C.); plus each dissent's argument added where the page names a dissent.
- Votes and line-ups against the opinions: Plessy 7-1 (Harlan alone), Brown unanimous, Korematsu 6-3 (Roberts, Murphy,
  Jackson), Rodriguez 5-4, Romer 6-3 (Scalia for three), Stevens 8-1 (Alito alone), City of Austin 6-3 (Thomas with Gorsuch
  and Barrett; Alito in part), Youngstown 6-3 (Vinson for three; the other five in the majority each wrote, and Clark
  joined only the judgment), Chadha 7-2, Zivotofsky 6-3, Morrison v. Olson 7-1, Mistretta 8-1, Clinton v. City of New
  York 6-3, US v. Nixon 8-0 (Rehnquist out), Fitzgerald 5-4, Vance 7-2, Mazars 7-2, Trump v. United States 6-3 (Barrett
  did not join Part III-C on evidence of official acts; Sotomayor and Jackson dissenting), Prize Cases 5-4, Hamdan 5-3
  (Roberts out; parts for four), Boumediene 5-4 (Roberts and Scalia each for four). Where the site's text does not show who
  joined an opinion (Ward, Trump v. Hawaii's dissents), the page names no joiners.
- "Replaced" and "narrowed by" pointers: only Plessy is shown as replaced (by Brown). Korematsu is shown as abandoned with
  no "replaced by", since Trump v. Hawaii repudiated it without putting a new test in its place. Reed is narrowed by City of
  Austin. Curtiss-Wright is narrowed, citing Zivotofsky ("This Court declines to acknowledge that unbounded power"), not
  Dames & Moore. Morrison is narrowed without a pointer, since the removal doctrine has its own page.
- jsdom render of all 32 doctrines: steps, labels, jumps and the EVOLUTION list all pass.
- `stamp.sh code` then `fix_text.py`; LC_FILES changed only for app-doctrines.js and data/doctrine-evolution.js.

## What I'm unsure of

- Morrison v. Olson is cited, not quoted, on this page (the removal doctrine quotes it).
- Trump v. Hawaii's text has a header only for the majority (the separate opinions run on without headers), so the Korematsu
  step quotes only the majority's line.
- Curtiss-Wright and Zivotofsky appear on both separation-of-powers and war-foreign-affairs. Claude Code may prefer one home.
- Trump v. Anderson (2024) is left out; it is about Section 3 of the Fourteenth Amendment, not immunity.

## Rebuild steps left (for Claude Code)

- `python3 scripts/build_timelines.py` and `python3 scripts/build_connected.py` on the PC, as for earlier batches (the sparse
  cloud checkout gives different timelines even for unchanged main, so I did not run them).

## Review (Claude Code, Dec 28)

Read against the opinions; line-ups checked against the site's opinion headings. Duet's corrected summaries held up. Added
what the 2025 and 2026 decisions changed, each read in the opinion itself:

- Equal protection: West Virginia v. B.P.J. (2026) applied intermediate scrutiny, so Skrmetti is no longer called the
  latest case; Justice Kagan added to the Students for Fair Admissions dissenters.
- Free speech: new step for Chiles v. Salazar (2026, viewpoint discrimination); Free Speech Coalition v. Paxton (2025)
  added to the O'Brien step.
- War and foreign affairs: Learning Resources v. Trump (2026), which called Dames & Moore "exceedingly narrow".
- Separation of powers: what Seila Law and Trump v. Slaughter (2026) did to Morrison.
