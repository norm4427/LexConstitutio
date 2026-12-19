# Duet stream: opinion revisions (Dec 19, 2026)

Storyboard idea: "opinion revision tracker: changes between slip opinions and later prints". Branch duet/opinion-revisions.
Done in a Claude Duet cloud session; every source is the Court's own PDFs on supremecourt.gov (public domain).

## What it does

Each case page's Opinion tab gets a collapsed note, "Changed since the slip opinion", when a comparison exists: how many
changes in wording and in punctuation or capitals the Court made between its first slip opinion and the later print, each
wording change listed under its opinion with the print's page, a few words of context and the old text struck through
next to the new, links to both PDFs, and a smaller list of punctuation and capital-letter changes. Routine updates are
counted but not listed: page numbers filled in ("598 U. S. ___" to "598 U. S. 175", "ante, at 5" to "ante, at 582"),
"(slip op., at 7)" pin cites replaced, "id., at (slip op.)" turned into "ibid.", line-end hyphens, dropped fi/fl ligature
letters, quote glyphs and small capitals. The syllabus and the counsel lines are not compared.

First build: **99 cases** (68 of OT2018, 17 of OT2020, 10 of OT2024, 4 others): 53 compared with the bound volume, 45
with the preliminary print, 1 with a revised slip opinion. 72 have changes in wording: 544 listed in all, plus 519 in
punctuation or capitals and 6,746 routine updates. Examples: Knick v. Township of Scott, 588 U.S. 180 ("emphasis
deleted" added, a quotation re-attributed from Nichols to Clarke); Bucklew v. Precythe ("on" to "upon", "alterations omitted" to
"alteration omitted"); Republic of Sudan v. Harrison ("is" to "are"); Rehaif v. United States, Alito, J., dissenting
("concurring" to "concurring in judgment" in a citation); Nielsen v. Preap ("Court" to "plurality").

## Why only these cases

The Court's Term pages (supremecourt.gov/opinions/slipopinion/<yy>) link only the newest version of each opinion. Once the
preliminary print is out, the slip opinion's address (/opinions/<yy>pdf/<docket>_<code>.pdf, still served) is linked
nowhere on the Court's site, and its four-character code can't be guessed. So a comparison needs the slip address from a
record made while it was current:

- scotus.js keeps the first PDF address scotus_daily.py saw (it never overwrites one): 92 cases still hold a slip address
  (most of OT2018 and part of OT2020; the rest of the site's cases were first built after the Court had switched to prints).
- One copy of the 2024 Term page read at 00:32 UTC on Dec 19 still listed 10 slip addresses (a stale server; six minutes
  later the same page listed prints). They were added with `--add-slips`.
- CourtListener keeps the slip addresses too, but its API needs the token and its website refuses this cloud
  (CloudFront 403); the Wayback Machine host is not allowed here. Not used.

From now on every new decision keeps its slip address in scotus.js, and `--fetch` records any slip still current on the
Court's last three Term pages in the index ("pend"), so each case is compared once its print appears.

## How it works (scripts/build_revisions.py)

- `--fetch`: reads the Term pages of the Terms involved (and the last three), pairs each slip with the case's current link
  there (per-case preliminary print `<vol>us<part>r<n>_<code>.pdf`, a page of a whole preliminary-print or bound volume
  `#page=N`, or a revised slip), and caches both PDFs in data/raw/revisions/ (about 40 MB). supremecourt.gov at its
  robots.txt Crawl-delay (1 s; at least 1.5 s used); a Disallow or a 401/403/429 stops the run.
- `--build`: for a volume PDF, the case's pages run from its anchor to the page before the next case's anchor (or the next
  page headed "OCTOBER TERM"). Both versions go through `build_opinions_slip.parse_raw` (body and footnotes apart, so page
  breaks don't matter), opinions are paired by kind and author, and the words are compared with difflib. Passages that
  only moved (a footnote one parse kept in the body, text a parse gave to the wrong opinion), case captions, running heads,
  counsel and amicus lists, the reporter's notes, and words cut at a line end ("gov-", "ernment") are dropped as layout.
  A case where more than a quarter of the words differ is skipped as a parse problem.
- Output: docs/data/revisions-index.js (`cases: {id: [wording, punctuation, routine, kind]}`, `pend: {id: slip URL}`,
  4 KB) and one file per case in docs/data/revisions/ (450 KB in all; at most 60 wording and 30 punctuation changes listed
  per case, the rest counted).
- docs/app-revisions.js + docs/styles-revisions.css, loaded by app-opinion.js only when the index lists the case.

## Known limits

- It's a computer comparison of the PDFs' text layers. Some listed changes are still parse artifacts (a stray counsel line,
  a footnote fragment). The note says so and links both PDFs. The worst cases are long per curiams and opinions with
  many footnotes in the whole-volume PDFs.
- 3 cases didn't parse (2018/18-459, 2020/18-1447, 2020/19-963; short or per curiam layouts) and are left out.
- Changes inside the syllabus aren't compared; the preliminary print's changes on the way to the bound volume can't be
  compared, because the Court removes a preliminary print once the bound volume is out.

## Tests

`python -m unittest tests.test_revisions` (routine, layout and real edits; Term page rows; slip address forms) and
`node tests/revisions.cjs` (every shipped file matches the index, has an Opinion tab, and renders escaped).

## Left / PC steps

- Add `python scripts/build_revisions.py --all` to the PC's daily jobs after scotus_daily.py (fast when nothing changed;
  fetches only new PDFs), then commit docs/data/revisions*.
- Optional: a "Revised since the slip opinion" filter or list page, and a sentence on the Overview tab.
