# Where scholars disagree (#/debates)

Storyboard: NEW FEATURE IDEAS 4. First set (branch duet/scholars-disagree, Dec 28): 10 questions, 37 articles, 70 quotations.
Second set (branch duet/scholars-disagree-2, Dec 30): 5 more questions, 17 more articles, 35 quotations, and four first-set answers
corrected after a second look. Now 15 questions, 54 articles, 106 quotations.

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
| hate-speech-and-legitimacy | 10506, 11105, 11281, 10993, 11490 | 10 |
| corporate-personhood | 11000, 11235, 11361 | 6 |
| rehnquist-court-federalism | 10369, 11313 | 4 |
| twenty-seventh-amendment | 11390, 10723, 11040 | 6 |
| free-speech-thinkers-or-democracy | 10972, 10630, 10389, 10877 | 8 |
| what-makes-the-constitution-republican | 11249, 10489, 11136 | 6 |
| courts-and-economic-laws | 11249, 10731, 11020, 11282 | 8 |
| federal-courts-principle-or-politics | 10597, 10634, 10654, 10855 | 7 |

## Checked
- Four readers read the articles in full and proposed positions and quotations. Every quotation kept was read again in its
  surrounding paragraphs, with the paragraphs cited for each summary.
- Two Balkin articles (10412, 10413) were re-read only in part on that second pass; the page says how much was read.
- 10868 was dropped as off topic. Statements that an article answers another each rest on a sentence in that article.
- One outside fact, on the Second Amendment question: three of the articles cite Michael Bellesiles, whose book lost its prize
  in 2002. Read at UPI (December 17, 2002), linked on the page.
- Seen in WebKit at 1280 and 390 px, light and dark: no script errors, no sideways scroll.

### Second set, Dec 30
- One reader read all the articles in full, and read each quotation again in its paragraph before writing the summary.
- Only one reader, so a second pair of eyes on the short answers is worth more here than on the first set.
- The four exchanges listed under Next all hold up. The one on Republican constitutionalism is two disputes, so it is two
  questions: what the word means (Barnett, Balkin, Solum), and how hard courts should look at economic laws (Barnett, Barrett,
  Mazzone, Campbell). Barnett's one reply (11249) is used in both.
- Left out: Friedman's 1995 review (10347), which says the federal courts debate is dated but does not take a side in it.
- Seen in WebKit at 1280 and 390 px, light and dark: the list, the five new questions and the three corrected ones. No script
  errors, no sideways scroll. Chromium could not be run here; CI runs the tests that need it.
- Page code: two-word surnames now show whole (Van Alstyne), and "small first set" became "small set".

### Second look at four answers, Dec 30
- Kramer (11245): "History doesn't settle it for the Court" was too soft. The article says Marbury gave the idea up (par. 148)
  and that popular constitutionalism won in 1832, 1857 and 1937 (par. 151). Now "The history runs against it, and the question is
  still open".
- Shalhope (10808): "under broad state control" overstated it. Shalhope denies that arms were held "in trust for the state"
  (par. 50). Now "open to state regulation", with that denial under what the article grants.
- Brown (10993) and Post (11490) shared "It depends on the kind of legitimacy, and on the country", which fits only Post. They
  are now two answers. Brown says narrow bans can be what political legitimacy requires (par. 11, 23, 25). Post says that a ban
  always does some damage and that allowing hate speech may do some too (par. 12, 13, 15); the old summary said only "can".

## Unsure
- The text is a scan. A quotation matches the scan, and page images were not compared. Some dashes print as hyphens.
- Short answers ("Yes", "No, but ...") compress long arguments. Those most worth a second look now: Denning and Vile on the
  Twenty-Seventh Amendment (their article is about the Equal Rights Amendment), Solum on republicanism (a sketch, by its own
  account), Mazzone on economic laws, and "Mostly politics" for all three articles by Wells.
- Nobody in the Twenty-Seventh Amendment set argues in full that the amendment is valid. The page says so.
- Shiffrin's main article is not held as text, so that answer rests on the reply. The site's index also seems to have mixed up
  three authors in that 2011 issue: 10841 (A Thinker-Based Approach) is listed under Baker, 11061 (Autonomy and Free Speech)
  under Carpenter and 11340 under Shiffrin. The articles here cite the first as Shiffrin's and the second as Baker's. Not
  changed; none of the three is used or linked.
- Most questions come from one symposium or exchange, so a set shows a real dispute but not the whole field. The page says so.
- Years follow the site's index, which can differ from the issue's cover date.

## Next
- Correct the three index entries above, wherever the index is built.
- From the same journal: the other half of the 2011 free speech symposium, on Baker's theory (11264, 10687, 11284, 11457).
- Other journals need their full text and a clear license first.

## Rebuild
After editing the source: `python scripts/build_scholar_debates.py`, `sh scripts/stamp.sh code`, `python scripts/fix_text.py`.
Nothing is needed on the PC for this set, and nothing goes to R2.

## Review, Dec 30 (Claude Code)
- Every new summary, short answer and "grants" line was read beside the paragraphs it rests on, and so were the four corrected answers. All hold.
- Changed: "Mostly politics" is now "More politics than the Court admits", which fits all three articles by Wells; the free speech
  intro says that three of several commentators are read; Denning and Vile's word "irregular" is in their summary.
- The 2011 index mix-up is one of titles, not authors: other articles in that issue cite Baker at 27:251 and Shiffrin at 27:283. On the Storyboard.
