# Where scholars disagree (#/debates)

Storyboard: NEW FEATURE IDEAS 4. Branch duet/scholars-disagree. First set: 10 questions, 37 articles, 70 quotations.

## What a reader gets
- #/debates lists the questions, the short answers and who gives each. #/debates/<id> puts the answers side by side: each
  article with its citation, an AI summary, one to three quotations, what the author grants the other side and whom the article
  answers; then what the dispute turns on, the cases, decisions since, and how the set was chosen.
- ?p=2 opens at the second answer, ?a=<article id> at one article. Article and doctrine pages link the questions they belong to.

## Files
- data/scholar_debates.json: the source, edited by hand. Each quotation names its paragraph; `ev` lists the paragraphs that
  support the summary; `ans` holds the sentence that shows whom an article answers.
- scripts/build_scholar_debates.py: checks it and writes docs/data/scholar-debates.js and scholar-debate-links.js (4 KB, the
  only part doctrine and article pages load).
- docs/app-debates.js, docs/styles-debates.css; hooks in app.js, app-doctrines.js and site-menu.js.
- tests/test_scholar_debates.py, tests/debates.cjs.

## Rules the set follows
- Only articles whose full text the site holds under an open license: Constitutional Commentary, CC BY-NC 4.0
  (data/article_licences.tsv). No abstract, title or citation is used as evidence of a position. Nothing was fetched.
- The build stops on a quotation that differs from its paragraph by anything but spacing or curly quotes, an article with no
  license on file, a question with one side, or an unknown article, case or doctrine.
- Case notes are the site's own (supremecourt.gov or Oyez) and name their source. Related articles are listed by title and
  marked as not read.

## The set
| question | articles (concomm-) | quotations |
|---|---|---|
| originalism-and-living-constitutionalism | 10412, 10413, 11157, 11193, 11388 | 8 |
| precedent-and-original-meaning | 11317, 10579, 10941, 10900 | 8 |
| judicial-supremacy | 10338, 10632, 10454, 11245 | 8 |
| brown-and-original-understanding | 11078, 10924 | 4 |
| bush-v-gore-equal-protection | 10928, 10555, 10359, 10715 | 7 |
| race-conscious-admissions | 11124, 10867, 10720, 11016 | 8 |
| second-amendment-before-heller | 10592, 10808, 11160, 10763 | 8 |
| hate-speech-and-legitimacy | 10506, 11105, 11281, 10993, 11490 | 9 |
| corporate-personhood | 11000, 11235, 11361 | 6 |
| rehnquist-court-federalism | 10369, 11313 | 4 |

## Checked
- Four readers read the articles in full and proposed positions and quotations. Every quotation kept was read again in its
  surrounding paragraphs, with the paragraphs cited for each summary.
- Two Balkin articles (10412, 10413) were re-read only in part on that second pass; the page says how much was read.
- 10868 was dropped as off topic. Statements that an article answers another each rest on a sentence in that article.
- One outside fact, on the Second Amendment question: three of the articles cite Michael Bellesiles, whose book lost its prize
  in 2002. Read at UPI (December 17, 2002), linked on the page.
- Seen in WebKit at 1280 and 390 px, light and dark: no script errors, no sideways scroll.

## Unsure
- The text is a scan. A quotation matches the scan, and page images were not compared. Some dashes print as hyphens.
- Short answers ("Yes", "No, but ...") compress long arguments. Those most worth a second look: Kramer on judicial supremacy,
  Shalhope on the Second Amendment, Brown and Post on hate speech.
- Most questions come from one symposium or exchange, so a set shows a real dispute but not the whole field. The page says so.
- Years follow the site's index, which can differ from the issue's cover date.

## Next
- From the same journal: Shiffrin and Weinstein on free speech theory, Barnett and Balkin on Republican constitutionalism,
  Fallon and Wells on federal courts, Van Alstyne and Levinson on the 27th Amendment.
- Other journals need their full text and a clear license first.

## Rebuild
After editing the source: `python scripts/build_scholar_debates.py`, `sh scripts/stamp.sh code`, `python scripts/fix_text.py`.
Nothing is needed on the PC for this set, and nothing goes to R2.
