# Handoff (Dec 6, 2026)

This is where to pick the work up in a new chat. Read it first. Other files to know about:

- `README.md`: how the site and build work, and every script.
- `ROADMAP.md`: requirements, the usage-stewardship rules and the run log.
- `DECISIONS.md`: the owner's answers so far.
- `PLANS/*.md`: one plan per major project.
- The skill `../.claude/skills/lex-constitutio/SKILL.md`: the owner's standing instructions. The workspace `CLAUDE.md` loads it.
- `../Storyboard.txt`: the owner's to-do list.
  - Remove an item from it once it is done or dropped.
  - Each Major Project waits for the owner's go-ahead.

## Live on the site now (all pushed to `main`)

**Header and pages**
- The header reads: Articles, Cases (Supreme Court plus Circuit courts), Originalist's Corner, Books, Learning, then ★ My list and the theme toggle.
- Dropdown menus now close after a click. They reopen on hover or focus.
- The About & sources page was removed on Dec 6. `#/about` redirects home. Each page still credits its own sources.

**Article abstracts (AI)**
- About 2,280 of the 4,361 articles with text passed the mechanical check and are live with an AI label.
- On article pages, the "What it argues" line is hidden when an AI abstract exists.

**Case topic tags (local model)**
- Cases get these when the model gives them 2 or more tags.
- 466 cases were published as of the last runner pass. The runner republishes as the job fills in.

**Free copies**
- 336 Court-cited articles gained a free link on Dec 4.
- 3 more OpenAlex matches were applied on Dec 6; a 4th was a different review of the same book and was dropped. The rest have no known free route.

**Research assistant** (`#/ask`)
- Phases 1–2 are done: grounded search over the site's sources, quoted answers, overruled warnings and matching by meaning.
- 45 of 50 test questions find a relevant source.
- Phase 3 is on hold by the owner's choice (`PLANS/research-assistant.md`).

**Circuit courts** (phases 1–2 of `PLANS/circuit-courts.md`)
- 11,928 constitutional decisions from 2010 on. The filter is about 95% precise.
- Opinions are mirrored on R2. Argument audio is on 3,101 decisions.
- There are per-court pages and linked judges.
- A daily refresh pulls from 9 circuits' RSS feeds.
- Supreme Court case pages list the circuit decisions that cite them.

**Smaller fixes**
- The citator labels a "followed" flag on a repudiated case as "Later treatment".
- Stats banners stack on phones.
- "No. None" is hidden.
- There is a chart rule in the skill.

## Running in the background on the owner's PC

`scripts/local_llm_worker.ps1` (re)starts the jobs. It skips finished jobs and anything paused by a flag file. The runner calls it every 4 hours.

| Job | State on Dec 6, 1 PM | ETA |
|---|---|---|
| `enrich_case_tags.py` (local model) | 2,058 of about 27,200 cases, about 420/hour | about 1 AM Wed Dec 9 |
| `outline_videos.py --budget 30 --wait-until-reset` (not in the worker; restarted by hand Dec 6, 9 PM, after it died) | waiting for the YouTube quota reset; searches the 25 outline weeks with no video | starts 2026-12-07 08:10 UTC |
| `core_cites.py --loop` | idle; polls for new CORE texts | — |
| `courtlistener_daily.py` | about 1,300 cases left, about 125/day (429s are normal) | mid-December |
| Daily media backlog (`media_daily.ps1`, 8 AM) | NYT about 8,000 left at 450/day; Chronicling America about 2,200 left; 1,862 OpenAlex author records left | NYT about Dec 22, Chronicling America about Dec 8–9, authors in a few days |
| Article abstracts | finished: 4,361 processed, 2,282 passed | done |

**Paused flags**
- `data/raw/aibriefs/PAUSED`: the AI briefs.
  - Keep this flag. The briefs stay paused, and the roughly 600 live local briefs stay unreviewed (owner, Dec 4).
  - About 1 in 10 may state the wrong holding.
  - Option when the owner wants it: a Sonnet review, about 4–6% of a week.
- `data/raw/abstracts/PAUSED` and `data/raw/enrich/CASE_TAGS_PAUSED`: these exist only when a job is paused. Check before assuming either one is running.

## Scheduled tasks (Claude app, `~/.claude/scheduled-tasks/`)

**Recurring**
- `lex-roadmap-runner`: Sonnet, every 4 hours. Each run:
  1. Step 0 runs the worker and makes sure some local-model job is running.
  2. It publishes with `local_llm_abstracts.py --publish` and `enrich_case_tags.py --publish`.
  3. Then it checks usage and the jobs, rebuilds, and commits and pushes.
- `lex-daily-media`: 8 AM. It starts `media_daily.ps1` detached. This task owns the news APIs' daily quotas.
- `lex-scotus-refresh`: weekdays 10:20 AM and 4:20 PM ET.

**One-time**
- `lex-outline-videos-review`: Dec 7, 4:30 AM. It reviews the candidates and writes picks to `scripts/syllabi_videos.txt`.
- `lex-circuit-courts-resume`: Dec 7, 8:30 AM. It resumes circuit phase 3 only if weekly usage is 20% or less.
- These one-time tasks have no saved permission mode, so they may stall at a permission prompt. **The owner should set a mode.**

## Usage

- **Weekly usage:** about 95% at the last check. The owner said to ignore the limit until the reset on Dec 7, 05:00 UTC.
- **Budget after the reset:** the ROADMAP budget applies again. The standing rule is 80%; the owner allowed 85% for storyboard work.
- **YouTube API:** 10,000 units a day, 100 per search.
  - The daily media job uses about 95 searches a day, so there is very little room for anything else.
  - `outline_videos.py` runs in the gap between the quota reset (3 AM Eastern) and 8 AM.

## Next steps, in order

1. **Dec 7, outline videos.**
   - Check that `outline_videos.py` searched (log: `data/raw/outline_videos.log`; cache: `data/raw/media/outline_yt/`).
   - Check that the review task ran.
   - Review the picks by hand with `--report`, add them to `scripts/syllabi_videos.txt`, rebuild the syllabi, stamp, run fix_text and push.
2. **Circuit courts phase 3:** the circuit-split detector and a Splits page. Phase 4 is a likelihood score, a watchlist and older years. The handoff is in `PLANS/circuit-courts.md`.
   - Delete the 55 GB bulk dump only after the final rebuild is confirmed.
3. **Dec 9, case tags finish.** Run a final `enrich_case_tags.py --publish`, then stamp, fix_text and push.
   - The worker should then move to the next queued local job.
   - If none is queued, the owner allowed resuming the briefs only as a last resort.
4. **Free copies:** done Dec 6 (3 applied, 1 dropped). Never run `open_copies.py`.
5. **Phase 8 final catch-up:** rebuild everything, stamp, fix_text, push, and update this file.
6. **On hold until the owner says go:**
   - research assistant phase 3;
   - prediction-model text features (`PLANS/prediction-text-features.md`);
   - the Sonnet review of the briefs.

## Decisions the owner still has to make

- Which AI abstracts and case tags to review on the site: spot-check as reported in chat. Nothing is blocked on this.
- Whether to review the AI briefs (the Sonnet option above) or leave them.
- The go-ahead for circuit phase 3 and later, after the reset. The Dec 7 task assumes yes if usage allows.

## Workspace folder (parent of the repo)

**Kept**
- `audio-r2/`: Constitution Annotated narration for R2, written by `narrate_all.py`.
- `pdf-mirror/`: `mirror_pdfs.py`.
- `rclone-v1.76.0-windows-amd64/`: used by the R2 scripts.
- `.claude/`: the skill and launch.json.
- `CLAUDE.md`, `Storyboard.txt` and `conlaw-saved.ris`.

**Moved to the Recycle Bin on Dec 6** (recoverable; nothing in the repo referenced them)
- the Nov 13 prototype: `site/`, `scripts/`, `data/`, its `README.md` and `data_harvest.log`;
- the voice demos in `audio-samples/`.

## Set up on a new computer

1. Run `git pull`.
2. Recreate the gitignored `.keys.env` in the repo root, as `NAME=value` lines.
   - `scripts/local_keys.py` loads it.
   - Keys: YouTube, NYT, Guardian, CourtListener, data.gov, OpenAlex, CORE (expires about Dec 29), NewsAPI, GNews, NewsData and Event Registry.
   - Never print, log or commit a key.
3. `data/raw/` is gitignored, so copy it across if you can.
   - Rebuilds need `data/raw/cap/scotus_compact.json` and `data/raw/corner`.
   - The local-model review stores live there too.
4. Python 3.12 is at `%LOCALAPPDATA%\Programs\Python\Python312`; run it with `PYTHONIOENCODING=utf-8`.
   - `build_models.py` needs scikit-learn 1.7.2.
   - Ollama runs `qwen3:8b` with `num_ctx` 8192, one model at a time.
5. Preview: launch config `lexconstitutio`, port 8090 (`scripts/serve.ps1`).
6. Disable the scheduled tasks on the old PC before running the same jobs elsewhere.

## Rules that still apply

- Commit and push every change, committing only your own files. Other sessions share this checkout.
- After any change in `docs/`, run `sh scripts/stamp.sh`, then `python scripts/fix_text.py` last.
- Data files stay single-line `window.X = {json};`. Write escapes into `docs/app.js` with Python.
- Sources must be free to reuse.
  - Never bypass a 403, a captcha or a login.
  - Create no accounts.
  - Keep the owner's email out of requests and files.
  - Only public-domain material goes to R2.
- Never run `scripts/open_copies.py`.
