# Cheap workers: who does what, and their record

Rule: a script does everything it can. A small model (Haiku) gets a narrow job whose answer can be checked. The lead
checks every claim before anything changes. A role whose claims mostly fail is dropped.

## The staff

| Worker | What it does | Check before acting |
|---|---|---|
| `scripts/site_sweep.cjs` (no model) | Phone overflow, script errors, failed requests, code-printed junk | Read the list |
| `.claude/agents/text-spotter.md` | Misprints and garbled words in page text | Find the quote in the data; compare with the source |
| `.claude/agents/ui-fixer.md` | Fixes layout faults the sweep located | Read the diff, rerun the sweep |
| `.claude/agents/summary-checker.md`, `ruling-checker.md`, `question-checker.md` | Case summaries, flashcard rulings and questions presented, read against the opinion | Score it on the planted errors, read every finding, check quotations by script |
| `.claude/agents/background-checker.md`, `conclusion-checker.md` | The facts on flashcards, and the "Every case, term by term" cards, read against the opinion | As above |
| `.claude/agents/fix-verifier.md`, `sentence-verifier.md`, `vote-verifier.md` | Second readers: summaries, flashcard sentences, vote records another worker or a script proposed | Read every change it asks for |
| `scripts/vote_fixes.py --scan DIR` (no model) | Opinions whose headings contradict the site's vote or author record | Give the list to a `vote-verifier` |
| `.claude/agents/outline-checker.md` | Outlines and guides, line by line against the opinions | Read every finding |
| `.claude/agents/quiz-key-checker.md`, `currency-checker.md`, `importance-judge.md` | Quiz answers; outline passages a later decision overtook; flashcard "Importance" texts | Read every finding |

## How to run a sweep

1. `node scripts/site_sweep.cjs --text /tmp/pages`
2. Split the text files into folders of about 30 and give each to a `text-spotter` (five at a time is comfortable).
3. Give layout faults to one `ui-fixer`.
4. Clear misprints go in `TYPOS` in `scripts/fix_text.py`; anything from a court's or author's own words needs the source.

## How to run a case-text round

1. `python scripts/worker_batches.py summaries|questions|rulings|backgrounds|terms /tmp/round` writes batches with a few errors planted in each.
2. One worker per batch (about 150 rulings or 350 questions). It looks cases up with `scripts/case_lookup.py`.
3. `python scripts/worker_batches.py --score /tmp/round`. Never apply a "fix" for a planted case. Then a `fix-verifier` or `sentence-verifier` on any new wording.
4. Corrections go in `data/summary_fixes.json` or `data/flashcard_fixes.json`, votes in `data/vote_fixes.json`. Method and full record: PLANS/duet-worker-team.md.

## Scorecard

| Date | Role | Result | Decision |
|---|---|---|---|
| Dec 28, 2026 | site sweep script | 1,919 pages: a broken sentence on district court pages and sideways scrolling on six kinds of page | keep |
| Dec 28 | text-spotter (5 runs, 160 pages) | 4 of 5 reported; about 2 in 3 claims held, and it found misprints no script did. False claims were link labels and counts | keep, claims checked |
| Dec 28 | ui-fixer (1 run) | 6 of 6 pages fixed; one change needed narrowing to phone width | keep |
| Dec 28 | screenshot reviewer (2 runs) | 5 of 13 claims held, nearly all already found by the script; missed two overflows | dropped |
| Dec 28 | search tester (1 run) | 0 of 3 reported misses were real: it did not look at the whole results page | dropped |
| Dec 28 | summary-checker (Opus, 17 runs, 1,777 summaries) | about 400 wrong or garbled; caught 39 of 39 planted errors | keep |
| Dec 28 | ruling-checker (Opus, 4 runs, 560 cards) | 128 bad sentences, all held; 15 of 16 planted | keep |
| Dec 28 | question-checker (Opus, 5 runs, 1,769 questions) | 128 slips, all held; 13 of 14 planted | keep |
| Dec 28 | fix-verifier (Opus, 3 runs, 320 fixes) | 18 of 18 planted, and 8 fixes made better | keep |
| Dec 28 | quiz-key-checker, importance-judge, currency-checker (Opus) | 3, 81 and 6 findings, all held; currency-checker found nothing on short cards | keep; currency-checker for long text only |
| Dec 28 | background-checker, conclusion-checker (Opus, 9 runs, 2,634 cards) | 564 bad sentences, all held on reading; 43 of 45 planted | keep |
| Dec 28 | sentence-verifier (Opus, 3 runs, 328 sentences) | 15 of 15 planted, 1 real slip | keep |
| Dec 28 | outline-checker (Opus, 3 runs, 28,000 words) | 2 real errors; 20 of 21 planted | keep; rerun only after edits |
| Dec 28 | vote scan (script, about 29,000 opinions) | 89 real errors; most other hits are split votes or damaged headings | keep |
| Dec 28 | vote-verifier (Opus, 3 runs, 157 records) | 12 of 12 planted; it marks what it can't settle | keep |
| Dec 28 | game-checker (Opus, 1 run) | every error it found came from the summaries | dropped |

Not tried: cheap models writing or judging legal content. Earlier local-model content had high error rates
(PLANS and HANDOFF, Dec 22), so that stays with stronger models and word-for-word checks.
