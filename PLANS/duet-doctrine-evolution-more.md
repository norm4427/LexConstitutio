# Duet stream: more doctrines for "How the test changed" (branch duet/doctrine-evolution-more)

Written by Claude (Claude Duet thread), 2026-12-19. For review and integration by the Lex Constitutio project in Claude Code.
Follows the pilot in PLANS/duet-doctrine-maps.md (PR #48, merged).

## What it adds

Nine more doctrines get the "How the test changed" tab (`#/doctrines/<id>?by=evolution`), twelve in all. They are
among the site's most-litigated doctrines (by `nCases` in `doctrines.js`) whose governing test the Court has replaced
at least once:

| Doctrine | Steps |
|---|---|
| `commerce-clause` | E. C. Knight to Carter Coal (commerce vs. production, direct vs. indirect) → Jones & Laughlin, Darby, Wickard (substantial effects, aggregation) → Lopez and Morrison → Raich → NFIB. Open question: keep substantial effects, return to the original meaning (Thomas), or defer to Congress (Breyer). |
| `incitement` | Schenck (clear and present danger) → Gitlow and Whitney (bad tendency) → Dennis (gravity discounted by improbability) → Brandenburg → Humanitarian Law Project and Counterman. Open question: material support and Brandenburg. |
| `fourth-amendment` | What counts as a search: Olmstead (trespass) → Katz → Miller and Smith (third parties) → Kyllo → Jones and Jardines (property back) → Carpenter. Open question: privacy, property or positive law (majority, Thomas, Gorsuch). |
| `economic-liberty` | Lochner and Adkins → Nebbia, West Coast Hotel, Carolene Products → Lee Optical and Skrupa. No open question (the due process line only; Contracts Clause cases stay on the Material tab). |
| `abortion` | Roe → Casey (undue burden; WWH, June Medical) → Dobbs. Open question: what Dobbs means for other rights (majority, Thomas, joint dissent). |
| `sex-discrimination` | Bradwell and Goesaert → Reed → Frontiero (strict scrutiny, one vote short) → Craig (intermediate scrutiny; Hogan) → VMI (Morales-Santana) → Skrmetti (holding only). Open question: did VMI change the test (majority, Scalia). |
| `affirmative-action` | Bakke (Powell's diversity rationale) → Croson and Adarand (strict scrutiny for all) → Grutter and Gratz → Fisher I and II → SFFA. Open question: what a university may still consider (majority, Thomas, Sotomayor). |
| `chevron` | Skidmore → Chevron → Mead, King v. Burwell, Kisor → Loper Bright. Open question: who resolves statutory ambiguity (majority, Kagan). |
| `confrontation` | Ohio v. Roberts → Crawford → Davis, Melendez-Diaz, Bryant → Smith v. Arizona. Open question: primary purpose or formality (Thomas). |

Same format as the pilot: status badges, what replaced what, AI-labelled summaries, verbatim quotations and the Court's
holding line for each case. 73 new quotations.

## Pilot quotes now checked

The R2 opinion mirror named in `op-index.js` (`OPINION_INDEX.base`) is reachable from the cloud now, so the build ran
without `--allow-pending`. Of the pilot's 18 pending quotation uses, 6 were wrong and are fixed in `doctrine_evolution.py`:

- Bruen: the "pegged to the public understanding" sentence was misquoted; now the Court's own words.
- Rahimi (Thomas dissent): the sentence ends "at issue, 18 U. S. C. §922(g)(8)." not "at issue." (used twice).
- Kennedy and Fulton: the nested quotation marks (“‘…’”) are now as the opinions print them.
- American Legion: the quote was right, but the site's text of the case has no opinion of the Court (see below).

All 49 pilot quotations are now checked; nothing is pending (`pending: 0` in the data file).

## Build changes (`scripts/build_doctrine_evolution.py`)

- **The Court's PDF for incomplete texts.** `doctrine_evolution.PDF` maps a case id to its slip opinion on
  supremecourt.gov. For those cases a quotation is checked against the site's text first; only if that fails (missing
  or misattributed) is it checked against the PDF (pdftotext, else pypdf), with the opinion read from the slip's running
  heads ("Opinion of the Court", "THOMAS, J., dissenting", "BREYER, SOTOMAYOR, and KAGAN, JJ., dissenting"); syllabus
  pages never count. Such a quote is marked `chk: "pdf"`, carries the PDF address as its 9th field, has no passage link,
  and the page says "(checked against the Court's PDF) · Read in the Court's PDF". PDFs are cached in
  `data/raw/doctrine_evolution/` (gitignored). Used for 4 quotes: Rahimi (Thomas dissent ×2), American Legion, Dobbs
  (Thomas concurrence).
- **Matching:** a backtick counts as an apostrophe, and a space between two quotation marks (scans print `" \`text' "`)
  is ignored. Accents in Justices' names are ignored when checking attribution ("Brandéis").
- **Attribution:** a new opinion kind `own:Name` for a part of the lead opinion no other Justice joined (Powell in
  Bakke, Roberts on the Commerce Clause in NFIB); and an optional third field on `who` for the name shown on the page
  (`dissent:Breyer:Breyer, Sotomayor and Kagan`, `plurality:Kennedy:O’Connor, Kennedy and Souter (joint opinion)`).
- `docs/app-doctrines.js`: the nine ids added to `EVOLUTION`; `DV_WHO.own`; the PDF note and link (only for
  `https://www.supremecourt.gov/` addresses).

## Site text problems found (not fixed here)

The opinion text the site serves is incomplete or mislabelled for these cases. Each would affect the opinion reader too:

- **2018/17-1717 American Legion** (R2, CAP scan): no opinion of the Court at all. Breyer's concurrence is labelled
  "majority" and Kavanaugh's block runs on into the other separate opinions.
- **2023/22-915 Rahimi** (R2, preliminary print): Justice Thomas's dissent is run into Justice Jackson's concurrence and
  is not findable by its opening ("Not a single historical regulation…"); Sotomayor's concurrence is not separate.
- **2021/19-1392 Dobbs** (R2, preliminary print): Justices Thomas's and Kavanaugh's concurrences are inside the
  opinion of the Court.
- **2023/22-451 Loper Bright** (R2): the paragraph that begins "Chevron is overruled." is missing.
- **1979/76-811 Bakke**: only Powell's and Stevens's opinions; Brennan's, White's, Marshall's and Blackmun's are missing.
- **2017/16-402 Carpenter**: Kennedy's and Alito's dissents are missing.
- One OCR slip is copied as it stands, as the pick file requires: Schenck ("as to. create"). Other quotes were shortened
  or swapped to avoid slips (Olmstead, Reed, Jones, Carolene Products, Whitney, Melendez-Diaz).

## Checks

- `python scripts/build_doctrine_evolution.py`: 122 quotations checked, 0 pending: 117 against the named opinion in the
  site's text (local shard or R2), 1 against a whole-case block (Smith, as in the pilot), 4 against the Court's PDF.
- `renderEvolution` run in Node with jsdom against the real data file for all twelve doctrines (`tests/` not changed;
  harness described here): every step, quote and position renders, every "replaced by" button points to a step that
  exists, every summary carries the AI label, nothing prints "undefined", and `EVOLUTION` matches the data.
- `sh scripts/stamp.sh` then `python3 scripts/fix_text.py` (0 repairs). `docs/data/asof.js` was put back after
  stamping: in this sparse cloud checkout `build_asof.py` can only see 3 of its 21 files and would have dropped the
  rest. Re-run `sh scripts/stamp.sh` on the PC if you want asof refreshed.
- **Not checked:** a real browser at 1200px and 360px, light and dark. This cloud session has no Chrome and the
  Playwright browser download is blocked. The layout is the pilot's (no CSS change); the one new element is the PDF
  note, which reuses `.dv-note`. Please look at `#/doctrines/abortion?by=evolution` (has a PDF quote) and
  `#/doctrines/commerce-clause?by=evolution` on both widths and themes.

## Notes for review

- Summaries, the choice of steps and the open questions are Claude's, labelled AI on the page. Skrmetti (2025) is
  described only by its holding text.
- The pilot's "Later decisions" steps (Wolford, Hemani, Mahmoud) still say their opinion text could not be read when the
  page was built. That was true then; their text may be on R2 now. Not changed here.
- Data file: 106 KB (was 32 KB), single line, `window.DOCTRINE_EVOLUTION = {...};`.
- Not touched: ops/Storyboard.txt, HANDOFF.md, PC jobs, Codex items, other PRs' files.

## PC steps

None required. Optional: `python scripts/build_doctrine_evolution.py` (needs network to R2 and supremecourt.gov, and
pdftotext or `pip install pypdf` for the 4 PDF-checked quotes), then `sh scripts/stamp.sh` and `python scripts/fix_text.py`.
