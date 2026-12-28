# Cheap workers: who does what, and their record

Rule: a script does everything it can. A small model (Haiku) gets a narrow job whose answer can be checked. The lead
checks every claim before anything changes. A role whose claims mostly fail is dropped.

## The staff

| Worker | What it does | Check before acting |
|---|---|---|
| `scripts/site_sweep.cjs` (no model) | Phone overflow, script errors, failed requests, code-printed junk | Read the list |
| `.claude/agents/text-spotter.md` | Misprints and garbled words in page text | Find the quote in the data; compare with the source |
| `.claude/agents/ui-fixer.md` | Fixes layout faults the sweep located | Read the diff, rerun the sweep |

## How to run a sweep

1. `node scripts/site_sweep.cjs --text /tmp/pages`
2. Split the text files into folders of about 30 and give each to a `text-spotter` (five at a time is comfortable).
3. Give layout faults to one `ui-fixer`.
4. Clear misprints go in `TYPOS` in `scripts/fix_text.py`; anything from a court's or author's own words needs the source.

## Scorecard

| Date | Role | Result | Decision |
|---|---|---|---|
| Dec 28, 2026 | site sweep script | 1,919 pages: a broken sentence on district court pages and sideways scrolling on six kinds of page | keep |
| Dec 28 | text-spotter (5 runs, 160 pages) | 4 of 5 reported; about 2 in 3 claims held, and it found misprints no script did. False claims were link labels and counts | keep, claims checked |
| Dec 28 | ui-fixer (1 run) | 6 of 6 pages fixed; one change needed narrowing to phone width | keep |
| Dec 28 | screenshot reviewer (2 runs) | 5 of 13 claims held, nearly all already found by the script; missed two overflows | dropped |
| Dec 28 | search tester (1 run) | 0 of 3 reported misses were real: it did not look at the whole results page | dropped |

Not tried: cheap models writing or judging legal content. Earlier local-model content had high error rates
(PLANS and HANDOFF, Dec 22), so that stays with stronger models and word-for-word checks.
