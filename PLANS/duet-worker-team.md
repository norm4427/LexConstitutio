# Worker team: checking the site's case summaries, flashcards and outlines (Dec 28, 2026)

A team of narrow workers, each with one job, tried on a small sample with planted errors, then kept, rewritten or dropped. Nothing
a worker said went on the site until the lead had read it and a script had found every quotation in the opinion.

## What was wrong, and what changed

| Where | Read | Corrected |
|---|---|---|
| One-line summaries from Oyez, top of a case page | all 1,777 | 408 that misstated the ruling, were garbled or never said what was decided, and 15 misprints |
| Questions presented (Oyez) | all 1,769 with a summary or holding | 99 misprints, 36 that asked about the wrong law, court or issue |
| Flashcards: Ruling | all 560 cards | 138 sentences on 127 cards: leftovers such as "Unanswered.", wrong law or vote, misquotations |
| Flashcards: vote and author | all, by script against votes.js | 27 |
| Flashcards: Importance | all 342 | 84 cut off, about another case, or with stray footnote numbers |
| Quizzes | all 184 questions | 3 (Humphrey's Executor after Trump v. Slaughter; 303 Creative; a wrong quotation in the McDonald one) |
| Advanced outline | all | 14 places brought up to the 2025 Term |
| Beginner's Guide | case lists | Trump v. Slaughter added beside Humphrey's Executor; ten "U.S. ___" cites filled |
| Amicus and overruled lists | by script | 3,885 citations brought up to the U.S. Reports page (47 were wrong volumes or "___") |

How a summary is corrected (`data/summary_fixes.json`, `scripts/summary_fixes.py`):
- 71 cases have an official holding from supremecourt.gov: Oyez's line is dropped and the page shows the holding.
- 320 get a short lead-in written by AI and the Court's own words, and say so at the end of the line.
- 17 keep Oyez's sentence with the wrong part put right, and say so. 15 more only had a misprint.
Every copy changed too: case pages, hover cards, the research assistant's passages, briefs' authorities, flashcards, statute pages,
timelines. The ruling game shows no sources, so the 105 rounds about corrected cases were taken out (399 are left).

## Checks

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
| game-checker | 45 rounds | its errors all came from the summaries | 4 of 4 | dropped, folded into summary-checker |
| scripts (no model) | | votes, authors, citations, quotation marks | | first choice whenever a rule can be written |

The two misses were an extra negation in a sentence that still read as true, and a swapped word in a question.

To run a round: `python scripts/worker_batches.py questions /tmp/round` writes the batches with errors planted in them; give each
file to a worker from `.claude/agents/`; `python scripts/worker_batches.py --score /tmp/round`; read the findings; never apply one for
a planted case. About 150 rulings or 350 questions fit one worker.

## Rebuild and publish

1. After a merge conflict in a data file, take main's copy of `docs/data` and `site-data` and run, in this order:
   `python scripts/guide_cases.py`, `python scripts/summary_fixes.py`, `python scripts/flashcard_fixes.py`, `perl scripts/build_quizzes.pl`,
   `python scripts/sync_case_cites.py`, `python scripts/build_page_picks.py`, `python scripts/build_timelines.py`. For `advanced.js` keep this branch's copy.
2. `sh scripts/stamp.sh` (not run here: the page versions in index.html are left to the merge).
3. The brief authorities (`site-data/auth/`) go to R2 through the site-data workflow.
4. On the PC, `build_extras.pl` brings Oyez's old lines back from the raw files: run `summary_fixes.py` after it, and `flashcard_fixes.py`
   after `build_flashcards.pl`. `build_research_index.py` refreshes the word index of the research assistant (its passages are already right).

## Not settled

- **No opinion text or holding to check against, so the line stays:** Gloucester County v. G.G., Carnahan v. Maloney, MHN v. Zaborowski,
  Duncan v. Owens, Pivotal v. Tran, DHS v. New York, Department of Education v. Career Colleges, AMA v. Cochran, Ivy v. Morath,
  Mayorkas v. Innovation Law Lab, Servotronics v. Rolls-Royce, Cochran v. Gresham, Trump v. Sierra Club, DOJ v. House Judiciary Committee,
  Arizona v. Mayorkas, Cox v. United States (2018). Most still say the Court "will decide" a case that was dismissed or vacated.
- **Votes where sources differ, left alone:** Marbury (card 4-0, site 6-0), Gibbons, Barron, Hamdi (6-3 or 8-1), Cooper v. Harris (5-3 or 8-0),
  Vuitch, Birchfield, Sheehan.
- **"How the test changed" pages** still carry about 25 of the old lines (`docs/data/doctrine-evolution.js`, left to its own branch).
- **Wrong opinion text stored:** Montanile (2015/14-723) and Chiafalo (2019/19-465, holds the short Baca order).
- **Case names:** 1900-1940/255us22 is Berger v. United States, not v. New York; Wisconsin Bell has "cv." for "v."
- Quotations in flashcard rulings that come from the syllabus rather than the opinion: Bond (2011), Nevada Commission on Ethics v. Carrigan,
  Borough of Duryea v. Guarnieri.
