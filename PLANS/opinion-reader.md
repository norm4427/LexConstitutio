# Opinion reader: integrated opinion text on case pages

Owner storyboard: "include Supreme Court opinions in integrated format on the site, rather than as embedded pdfs -> use hyperlinks to
other cases and articles mentioned within the opinion -> do with other court documents, as appropriate". Research plan D2: parse once
(cites, quotations, footnotes, page breaks); the parse feeds opinion hyperlinks, the citator proxy and the Brief Analyzer.

## 1. Sources and storage (inventory, Dec 2, 2026)

| Source (cached under `data/raw/`) | What it is | Page breaks | Footnotes | Use |
|---|---|---|---|---|
| `cap/text/us-150..572`, `s-ct-134..140` (CAP, public domain) | plain opinion text per opinion, 18,940 cases over 3,000 chars, about 520 MB raw | no | no | metadata, cite map, fallback |
| **CAP volume zips** (`static.case.law/us/<vol>.zip`, `html/` folder) | same cases as HTML with `*116` page labels, `<aside class="footnote">`, `footnotemark`, CAP's own cite links | **yes** | **yes** | **source for the reader** (re-fetched only for needed volumes; the zips are not kept) |
| `aibriefs/op/*.txt` (1,498 files; slip opinions 2020-2025 and older PDF text) | plain text from PDFs | no | inline | fallback for cases after 2020 (next step) |
| `opinions/*.txt` (106), `loc_syl`, `slip` | PDFs text, syllabi, slip opinions | no | no | not used in batch 1 |
| `transcripts/` (oral argument, 50 terms, 184 MB) | Oyez transcripts, CC BY-NC | n/a | n/a | not public domain: NOT mirrored; see section 4 |

Of the site's 27,714 cases, 16,871 match a CAP U.S. Reports or S. Ct. text by cite (493 MB raw).
**Storage decision:** the repo is already large (docs 516 MB, .git 437 MB). Batch 1 = the 600 most-cited cases (by later Supreme Court
citations, `case_impact.js`) plus every `essential.js` landmark that CAP covers (recent landmarks are cited rarely) with CAP HTML, as per-case shards in `docs/data/op/`, about 35 MB raw. That stays inside GitHub Pages
limits (no file near 50 MB, a few tens of MB added). The remaining ~16,000 cases would add about 500 MB raw (about 150 MB gzip):
too much for the repo, so they go to the Cloudflare R2 mirror (`r2:lex-audio/scotus/op/`, public domain only, CORS to be checked)
in a later batch; the reader loads a shard from `docs/data/op/` if listed in `op-index.js`, else from the R2 base in `op-index.js`.
Cases without text fall back to the PDF as today.

## 2. Parsed format (version 1), reusable by the citator

One shard per case: `docs/data/op/<id with / replaced by _>.js`, single line:
`window.OPINIONS=window.OPINIONS||{};window.OPINIONS["1972/71-1332"]={...};`
`docs/data/op-index.js`: `window.OPINION_INDEX={"v":1,"ids":[...]}` (case ids that have a shard).

```
{ "v":1, "cite":"410 U.S. 113", "first":113, "src":"Caselaw Access Project (Harvard Law School Library), public domain",
  "ops":[ { "k":"majority|concurrence|dissent|part|percuriam|other", "a":"Mr. Justice Blackmun",
            "p":[PARA,...], "fn":[ [label,[PARA,...]], ... ] } ] }
PARA = [text, stars, notes, ital, cites, flag]
  text   plain text of the paragraph (no markup)
  stars  [[offset, page]]       a page break "*page" before this character offset
  notes  [[offset, i]]          footnote mark before offset; i indexes the opinion's "fn" array
  ital   [[start, end]]         italic spans (case names, id., see)
  cites  [[start, end, type, target, pin, sentStart]]
           start/end  offsets in `text` of the citation as printed (the case name before it is not included)
           type  "c" site case (target = site case id, e.g. "1972/71-1332")
                 "x" case cited but not on the site (target = normalized reporter cite, e.g. "83 S. Ct. 1028")
                 "k" Constitution unit (target = unit id in constitution.js: "am14s1", "a1s8c3")
                 "s" site statute page (target = statute id in statutes.js)
                 "a" law review article on the site (target = article id; matched on journal + volume + first page)
           pin    pinpoint page as printed ("120") or ""
           sentStart  offset where the sentence containing the cite begins (for the citing-sentence "reason for the signal")
  flag   1 for a block quotation
```
A citator reads every shard, takes `type in {"c","x"}`, and uses (case id of the shard, op index, paragraph index, start, sentStart)
as the location of one citation. Offsets are into the paragraph `text`, which is UTF-16 safe because the browser slices JS strings.

## 3. Parser (`scripts/build_opinions.py`)

- `--fetch`: picks the target cases, downloads each needed CAP volume zip once, keeps only the target cases' HTML in
  `data/raw/opinions_html/us-<vol>.json.gz` (`{cite: html}`), deletes the zip.
- `--build`: HTML to the format above. Majority, concurrences and dissents come from CAP's `<article data-type>`; page labels,
  footnote marks and footnote text are kept; citations are found by regex on the clean text.
- Linking: U.S. Reports cites to site case pages by `cit`; S. Ct. and L. Ed. cites through the CAP volume cite lists (parallel
  cites); statutes only by exact "N U.S.C. § N" or the exact statute name; Constitution by amendment/article/section/clause
  mentions; law review articles only on journal + volume + first page (existing `build_crosslinks.ArticleMatcher`, `ABBR`).
  Anything uncertain is left unlinked.
- Spot-check of about 10 opinions across eras for parse quality and false links (results in the log at the end of this file).

## 4. Reader UI (`docs/app.js`, `docs/styles-opinion.css`)

An "Opinion" tab on case pages that have a shard: serif column, a contents row (Opinion of the Court, each concurrence and dissent
with its author), text-size buttons, `*410` page markers in the margin with copy-pin-cite on tap, footnotes opening in a popover on
tap, cited cases as links with a hover/tap card (case name, year, cite), cited statutes, Constitution clauses and articles as
links, and a "Table of authorities" panel (cases, statutes, Constitution, articles with counts). Fallback to the PDF/syllabus
where there is no text.

## 5. Other court documents

Oral-argument transcripts are cached (Oyez, 184 MB, CC BY-NC) but Oyez text is not public domain, so they are not mirrored and
not shown in this reader in batch 1. Next steps: briefs are copyrighted; the Court's own public-domain argument transcripts
(supremecourt.gov PDFs) would need a fetch and the same parser minus citations. Not started.

## Log

- Dec 2, 2026, batch 1 built: **763 opinions** (600 most cited + 163 essential landmarks, all U.S. Reports vols 150-572, 1893-2014), 55 MB of
  shards in `docs/data/op/` (largest 0.45 MB), 36 MB HTML cache in `data/raw/opinions_html/` (not committed). Links found: 29,039 cases
  (1,478 more cited but not on the site as "x"), 11,082 Constitution clause mentions, 1,421 statutes, 185 law review articles.
  The reader links Constitution and statute mentions again only after 10 paragraphs (Heller says "Second Amendment" 137 times).
- Spot-checks (Roe, Miranda, Heller, Gideon, Plessy, Lochner, Korematsu, Brown I, Wickard, Mapp): 79 article links first batch read by hand,
  all matched journal + volume + first page and the printed title. Fixes made after the checks: "Title VII"-style statute names are no longer
  linked (ambiguous between Acts); an opinion CAP cut in two at a wrapped author line (Breyer in Heller) is merged.
- Known gaps: the "x" cites (S. Ct./L. Ed./F.2d not matched to a site case) are plain text; no star pages or footnotes before 1893
  (vols 1-149 not fetched yet); opinions after 2014 (vols 573+, S. Ct. only in CAP up to 2020, slip opinions after) are not in batch 1;
  Brown I's companion cases and cases that share one cite are skipped when the names do not match.
- Next: remaining ~16,000 CAP cases and vols 1-149 to R2 (check CORS first), slip-opinion text for 2020-2025 from `aibriefs/op`,
  citator reuse of the shards (the `c`/`x` cites with `sentStart`), oral-argument transcripts.

- Dec 3, 2026, batch 2 (`scripts/build_opinions_r2.py`): **12,825 more opinions** on R2 (`r2:lex-audio/scotus/op/`, 262 MB, public base in
  `op-index.js`), covering U.S. Reports vols 1-572 (1790-2014) and 392 cases from 2013-2020 from S. Ct. vols 134-140 (pin cites there are S. Ct. pages).
  Total with batch 1: 13,588 opinions. The loader uses `<script>` tags, so CORS is not needed (the bucket already allows
  https://lexconstitutio.com for fetches). 237 cases had no usable text. Links: 87,287 cases, 13,480 Constitution, 5,619 statutes, 262 articles.
- Missing: cases CAP lacks or has only as orders (about 14,000 of the 27,700 site cases: memorandum orders and cert denials mostly);
  2020-2025 slip opinions (text exists only as PDF extractions in `aibriefs/op`, no pages or footnotes: needs its own parser);
  S. Ct. cases after vol 140; vols 1-149 have page labels but fewer footnotes and older citation forms (nominative reporters are mapped to U.S. cites).

- Dec 3, 2026, batch 3 (`scripts/build_opinions_slip.py`): **360 opinions of 2014-2025** from the Court's own preliminary-print PDFs
  (CourtListener was not used: its token allows 125 requests a day and the daily runner takes most of them; supremecourt.gov answered
  scripts normally, requests 1.5 s apart). Cases decided 2020 or later with an opinion in the reader: **411 of 438** (the rest are orders);
  2014-2019: 354 of 459 (CAP's S. Ct. volumes plus these). Text via `pdftotext -raw` (the PDFs' "Page Proof" watermark garbles a line per page
  in normal reading order); the PDF font drops the "i"/"l" of fi/fl ligatures ("frearm"), repaired where the result is a word already seen in the
  opinion text. Page stars (`[*N]` of the U.S. Reports page) and footnote anchors (2,426 of 2,990 footnotes anchored by the glued number;
  the rest are listed but not anchored) are recovered; italics and block quotes are not, and 2026 slip opinions are unpaginated (no stars).
  Links: 10,226 case cites, plus Constitution, statute and article links as before. Shards share `data/raw/op_r2/` and the `--upload` step.

- Dec 18, 2026 (Duet, PLANS/duet-opinion-coverage.md): the "about 14,000 missing" above were mostly not orders. `build_opinions_r2.py --fetch`
  skipped the 337 U.S. Reports volumes that batch 1 had cached with only its own cases, so ~14,600 CAP opinions were never built. Fixed
  (a cache must hold every wanted case); `scripts/opinion_coverage.py` reports the gap; the slip builder also takes the bound-volume
  PDFs (LoC, GovInfo) of vols 573 on. Needs a PC run of `build_opinions_r2.py --all`, then `build_opinions_slip.py --all`.
- Dec 18 2026 (Duet, PR #45, second pass): with PDFs downloadable in the cloud, three slip-parser bugs showed up and were fixed:
  a "* * *" break dropped the rest of its page (286 of 352 Court PDFs for 2021-2025), footnote numbers set on their own line ran
  footnotes into the text (179 footnotes found before, 3,094 after), and watermark/slug lines merged separate opinions (712 opinions
  before, 872 after). 52 bound-volume cases of 2014-2017 parse (LoC links fetched from GovInfo's copy). PC: `build_opinions_slip.py
  --fetch`, `--build --force`, then `build_opinions_r2.py --upload` (PLANS/duet-opinion-coverage.md).
