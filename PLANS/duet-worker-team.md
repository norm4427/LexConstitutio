# Worker team: checking the site's case summaries, flashcards and outlines (Dec 28, 2026)

A team of narrow workers, each with one job, tried on a small sample with planted errors, then kept, rewritten or dropped. Nothing
a worker said went on the site until the lead had read it and a script had found every quotation in the opinion.

## What was wrong, and what changed

| Where | Read | Corrected |
|---|---|---|
| One-line summaries from Oyez, top of a case page | all 1,777 | 408 that misstated the ruling, were garbled or never said what was decided, and 15 misprints |
| Questions presented (Oyez) | all 1,769 with a summary or holding | 99 misprints, 36 that asked about the wrong law, court or issue |
| Flashcards: Ruling | all 560 cards | 138 sentences on 127 cards: leftovers such as "Unanswered.", wrong law or vote, misquotations |
| Flashcards: vote and author | all, by script against votes.js | 28 |
| Flashcards: Background (the facts) | all 556 | 132 sentences on 119 cards |
| Flashcards: "Every case, term by term", which show the start of Oyez's account | all 2,078 | 438 sentences on 391 cards; also a stray "Yes." or "No and yes." at the start of about 1,570 and endings cut off at "v." |
| The same sentences where the site repeats them | by script | case summaries (casesum, 16 decades), 178 files of research passages, the brief authorities |
| "How the test changed" pages | the copies of those summaries | 33 |
| Votes and authors (votes.js) | the headings of about 29,000 opinions, by script: every case with opinion text | 93 cases: 31 wrong authors, 62 with a justice on the wrong side or counted though absent |
| Flashcards: Importance | all 342 | 84 cut off, about another case, or with stray footnote numbers |
| Quizzes | all 184 questions | 3 (Humphrey's Executor after Trump v. Slaughter; 303 Creative; a wrong quotation in the McDonald one) |
| Advanced outline | all, twice: for later decisions, then for accuracy | 14 places brought up to the 2025 Term; 2 wrong tests (*Mitchell v. Helms*, *Salerno*) |
| Beginner's Guide | all text for accuracy (nothing wrong), case lists | Trump v. Slaughter added beside Humphrey's Executor; ten "U.S. ___" cites filled |
| Amicus and overruled lists | by script | 3,885 citations brought up to the U.S. Reports page (47 were wrong volumes or "___") |

How a summary is corrected (`data/summary_fixes.json`, `scripts/summary_fixes.py`):
- 71 cases have an official holding from supremecourt.gov: Oyez's line is dropped and the page shows the holding.
- 320 get a short lead-in written by AI and the Court's own words, and say so at the end of the line.
- 17 keep Oyez's sentence with the wrong part put right, and say so. 15 more only had a misprint.
Every copy changed too: case pages, hover cards, the research assistant's passages, briefs' authorities, flashcards, statute pages,
timelines. The ruling game shows no sources, so the 105 rounds about corrected cases were taken out (399 are left).

Votes (`data/vote_fixes.json`, `scripts/vote_fixes.py`): the Supreme Court Database's record contradicted the headings of the opinions themselves. Gertz is 5-4,
not 7-2; US Airways v. Barnett 5-4, not 7-2; Lonchar v. Thomas and Wilson v. Seiter 9-0, not 5-4; Justice Ginsburg wrote El Al v. Tseng, Black & Decker v. Nord and
Florida v. Nixon. Each correction keeps the headings that show it. `build_votes.py` runs the script at its end. The case pages, justice pages, advocates,
amici, case list and flashcards follow. The Statistics tab and the vote models still use the Database's own coding.

## Checks

- 328 rewritten flashcard sentences went to a second reader with 15 bad ones planted: all 15 caught, 1 real one improved.
- 122 proposed vote records went to a second reader, 12 of them planted: all 12 caught. For most of the corrected votes the site's own text already gave the right count.

- All 320 quotations are word for word in the opinion of the Court or lead opinion: `python scripts/summary_fixes.py --quotes`.
- A second reader tested all 320 against the opinions, with 18 bad ones planted. It caught all 18 and improved 8 real ones.
- `tests/test_summary_fixes.py`: no old line left in any copy, AI words labelled, quotations present in the opinions the repo holds.

## Scorecard (model: Opus, the smallest one this environment offered; try a cheaper one on a planted sample first)

| Worker | Trial | Then | Planted errors caught | Decision |
|---|---|---|---|---|
| summary-checker | 45 cases, as game-checker | 17 runs, 1,777 cases, about 400 findings; a few were borderline, none false | 39 of 39 | keep |
| fix-verifier | | 3 runs, 320 fixes, 8 improved | 18 of 18 | keep; always run on another worker's text |
| ruling-checker | 140 cards | 3 more runs, 128 findings, all used | 15 of 16 | keep |
| question-checker | 354 cases | 4 more runs, 128 findings, all used | 13 of 14 | keep |
| importance-judge | a sample | 81 findings, all used | none planted | keep |
| quiz-key-checker | a sample | 184 questions, 3 findings | 9 of 9 | keep; run after big decisions |
| currency-checker | a sample | whole outline, 6 findings; nothing at all on 208 short cards | none planted | keep for long text only |
| background-checker | | 2 runs, 556 cards, 153 findings | 10 of 10 | keep |
| conclusion-checker | | 7 runs, 2,078 cards, 411 findings after the planted ones | 33 of 35 | keep |
| outline-checker | | 3 runs, 28,000 words, 2 real findings | 20 of 21 | keep; those texts are now clean, so rerun only after edits |
| sentence-verifier | | 3 runs, 328 sentences | 15 of 15 | keep |
| vote-verifier | | 3 runs, 157 records | 12 of 12 | keep |
| game-checker | 45 rounds | its errors all came from the summaries | 4 of 4 | dropped, folded into summary-checker |
| scripts (no model) | | votes, authors, citations, quotation marks | | first choice whenever a rule can be written |

The two misses were an extra negation in a sentence that still read as true, and a swapped word in a question.

To run a round: `python scripts/worker_batches.py questions /tmp/round` writes the batches with errors planted in them; give each
file to a worker from `.claude/agents/`; `python scripts/worker_batches.py --score /tmp/round`; read the findings; never apply one for
a planted case. About 150 rulings or 350 questions fit one worker.

## Rebuild and publish

1. After a merge conflict in a data file, take main's copy of `docs/data` and `site-data` and run, in this order:
   `python scripts/guide_cases.py`, `python scripts/vote_fixes.py`, `python scripts/summary_fixes.py`, `python scripts/flashcard_fixes.py`, `perl scripts/build_quizzes.pl`,
   `python scripts/sync_case_cites.py`, `python scripts/build_case_extras.py`, `python scripts/build_page_picks.py`, `python scripts/build_timelines.py`, `python scripts/build_scholar_debates.py`, `python scripts/fix_text.py`. For `advanced.js` keep this branch's copy.
2. `sh scripts/stamp.sh` (not run here: the page versions in index.html are left to the merge).
3. The brief authorities (`site-data/auth/`) go to R2 through the site-data workflow.
4. On the PC, `build_extras.pl` brings Oyez's old lines back from the raw files: run `summary_fixes.py` after it, and `flashcard_fixes.py`
   after `build_flashcards.pl`. `build_research_index.py` refreshes the word index of the research assistant (its passages are already right).

5. On the PC, `python scripts/build_justice_profiles.py` (needs the opinion cache). Here only its table of positions by doctrine was refreshed, for the justices whose votes changed.
   Consider rebuilding the vote models and the Statistics tab from the corrected votes; they were left alone.

## Not settled

- **Votes that look wrong but can't be proved from the opinion files here** (a joiner's name is missing from the heading; check the U.S. Reports): Mireles v. Waco (shown 7-1),
  Penn-Olin (7-2), Zatko (8-0), Seven-Up Bottling (8-1), Mitchell v. Forsyth (4-3), Humphrey v. Moore (5-4), Halbert v. Michigan, Collector v. Day, Lone Wolf v. Hitchcock.
- **Votes that depend on how a partial dissent is counted, left as the Database has them:** Reese, New Jersey v. Delaware (2008), Ford v. Wainwright, Time v. Hill, Woodard, Lucas,
  Davis v. Bandemer, Fulminante, Curtis v. Butts, Carter Coal, Mincey, Texas v. White, Lockheed v. Spink, Wolens, Bray, Green Tree v. Randolph.
- **Opinion files that hold another case from the same page:** Hall v. United States (scdb/1875-125, holds United States v. Norton), United States v. Schofield (1889-048, Bachrack v. Norton),
  Ruggles v. Manistee (1886-310, Hitz v. Jenks), Washburn & Moen v. Norwood (1891-116, Michigan Insurance Bank v. Eldred). New Jersey Steam Navigation (1848-026) lacks the opinion of the Court.
- **Wong Kim Ark:** the stored text runs the dissent on as part of the opinion of the Court, from "I cannot concur in the opinion and judgment".

- **No opinion text or holding to check against, so the line stays:** Gloucester County v. G.G., Carnahan v. Maloney, MHN v. Zaborowski,
  Duncan v. Owens, Pivotal v. Tran, DHS v. New York, Department of Education v. Career Colleges, AMA v. Cochran, Ivy v. Morath,
  Mayorkas v. Innovation Law Lab, Servotronics v. Rolls-Royce, Cochran v. Gresham, Trump v. Sierra Club, DOJ v. House Judiciary Committee,
  Arizona v. Mayorkas, Cox v. United States (2018). Most still say the Court "will decide" a case that was dismissed or vacated.
- **Votes where sources differ, left alone:** Marbury (card 4-0, site 6-0), Gibbons, Barron, Cooper v. Harris (5-3 or 8-0),
  Vuitch, Birchfield, Sheehan.
- **Wrong opinion text stored:** Montanile (2015/14-723) and Chiafalo (2019/19-465, holds the short Baca order).
- **Case names:** 1900-1940/255us22 is Berger v. United States, not v. New York.
- Quotations in flashcard rulings that come from the syllabus rather than the opinion: Bond (2011), Nevada Commission on Ethics v. Carrigan,
  Borough of Duryea v. Guarnieri.

## Claude Code's review (Dec 28)

- Read: all 423 summaries, all 36 reworded questions, all 89 vote records, the flashcard ruling and background edits, and 130 of the
  375 "term by term" edits. Every quotation found again in its opinion.
- Changed: the Gideon card's "Importance" ("Two years later ...", left over from another case) taken off; "an unconstitutional abortion
  law" in the United States v. Texas (2021) line made neutral; 14 rewritten sentences that did not say "corrected by AI" now do.
- Four more votes: Wong Kim Ark 6-2 and Intel v. AMD 7-1 (a justice who took no part was counted), FPC v. Hope 5-3, Armour Packing 5-3.
  `--scan` reads headings only. A search for "took no part" in the 763 opinions the repo holds found the last two; the other
  28,000 opinions, on R2, have not been searched for it.
- About 20 term cards state a vote that differs from votes.js. Those looked at turn on how a partial dissent is counted.

## Why it stopped here

Five rounds. The first four each found hundreds of errors. The fifth found 2 in 28,000 words of outlines and guide, and 31 vote records in 19,000 older opinions.
Every Oyez text the site stores has now been read once, so what is left needs a source that isn't in the repo (the lists above) or belongs to another stream.
