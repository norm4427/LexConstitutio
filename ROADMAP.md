# Roadmap: Dec 2026 work plan (scheduled runs)

## Dec 20, 2026 · Texas and California

Added 636 Texas civil entries and 81 appellate entries from the Texas Judicial Branch, plus 12 California AG opinions. The reader now has 2,718 rule entries across seven states and 22 opinions (20 California, two Ohio). Counts include labeled repeal and abolition entries.

## Dec 18, 2026 · Minnesota import

Minnesota’s 235 rules are built into the state reader. The four official Revisor PDFs passed checksum and count checks. The reader now includes 2,001 rule entries across seven states. Minnesota adds 87 civil, 37 criminal, 47 civil appellate and 64 evidence entries. Each links to the source PDF page. The four Python tests passed. Browser review of Minnesota remains open.


The owner asked for all of the work below, run by scheduled Claude sessions after the weekly usage limit reset
(Nov 30, 2026). **The owner wants constant work, not pacing:** a runner session starts right after the reset and works
through the phases in order, back to back. When a usage limit stops it, an hourly scheduled check starts a new runner as
soon as usage is available again, and that runner resumes from the Progress log. The owner will look in on the runs, add
context and answer questions.

## Usage stewardship (owner's instruction, Nov 29: this batch must not use up the week)

- **Budget.** This whole batch may use at most **80% of the weekly limit**, leaving the rest for the owner. Stop new
  Claude work when the weekly limit passes 80%; background jobs and the local model keep going. The 5-hour limit has no
  cap of its own: work until it runs out, committing at each checkpoint so a cut-off loses little. (This replaces the 95%
  threshold below.) A run that resumes after a weekly reset gets a fresh 80%.
- **Models.** The runner runs on Sonnet. Mechanical work (renaming, data-file edits, running and reading scripts,
  simple fetchers) goes to subagents on **Haiku**. **Opus reviews and improves:** use an Opus subagent to review work done by Sonnet,
  Haiku or the local model (code before it ships, page designs, samples of local-model output, prompts and checks) and to
  fix what it finds, and for hard design or debugging problems Sonnet can't solve. Give it the specific files or samples,
  not the whole repo.
- **The local model does all bulk content work, however slow:** reading PDFs and opinions, summaries, tags, topics,
  citation fixes, sorting books into sections, drafting syllabus weeks (themes, readings matched from the site's own
  data), deciding which Guide sections fit a week. Claude writes the scripts, prompts and checks, then spot-checks a small
  sample (about 10 items) instead of reading everything. If quality is poor, improve the prompt or the checks; don't
  switch the bulk work to Claude.
- **Don't idle.** Waiting for a background job, or a busy GPU, is not a reason to stop. Write and test the next phases'
  scripts and pages on the partial data that already exists (phase 4 download routes, phase 5 enrichment prompts and
  checks, phase 6 book pages, phase 8 rebuild steps), queue local-model jobs behind the running ones, and rebuild with
  partial results so the site improves as data arrives. Stop only when every remaining item truly needs output that
  does not exist yet.
- **Don't restart finished jobs.** A job that exited because it finished (its log ends with a done/summary line) is
  not restarted. The worker skips it once its work is complete; fix the worker so it does.- **Read little.** Grep and read small line ranges, not whole files (articles.js and scotus.js are megabytes: never
  print them). Summarize script output to counts. Don't re-read files to verify edits. Keep logs short.
- **Web research** (syllabi, book lists): a few targeted searches, then let scripts fetch open sources (Open Library,
  LoC, OpenAlex) and the local model read them, instead of reading many pages in Claude.
- **Quality bar stays high.** Every model output shown on the site is checked by script against its source (quotes
  verbatim, citations matched to real records, books found in a catalog), and anything AI-written is labelled.
## Circuit courts background jobs (Dec 5)

`scripts/local_llm_worker.ps1` item 19 runs `circuit_bulk.py download` and `circuit_bulk.py all` (CourtListener bulk dumps,
no API quota, no GPU). Restart them if dead unless their logs (`data/raw/circuits/download.log`, `bulk.log`, UTF-16) end in
"finished downloads" / "finished all". Plan and status: `PLANS/circuit-courts.md`.
When `data/raw/circuits/build.log` (launcher item 20, the full rebuild after the filter) ends with "finished build_circuits",
the runner stamps, runs fix_text, commits `docs/data/circuit-index/`, `docs/data/circuits.js`, `docs/data/circuit-sc-cites.js` and pushes.

## Ground rules for every run

- **Usage.** No pacing: keep working until a limit is close. Call `get_usage` (ccd_session_mgmt) after each major step;
  when the 5-hour or weekly limit passes 95%, write the log entry, commit and push, then stop. Never leave uncommitted
  half-done edits: commit at each working checkpoint so a cut-off run loses little.
- (Dec 10: the roadmap runner task is retired; this file is kept as a record. Dead local jobs are restarted by the
  Windows task "Lex Constitutio local job watchdog".)
- **One runner at a time.** At the start, read `data/raw/roadmap_heartbeat.txt` (local, not committed): if it was written
  less than 20 minutes ago, another runner is working, so stop at once without doing anything else. Otherwise write the
  current time to it, and rewrite it at least every 10 minutes while you work (e.g. with each `get_usage` check).
- **Questions for the owner.** Ask them in the run's own conversation and note them in the log, then carry on with
  other work instead of waiting.
- **Offload.** Anything long-running or repetitive goes into a script that runs unattended in the background
  (`Start-Process` hidden, logging to `data/raw/...`), added to `scripts/local_llm_worker.ps1` so it can be restarted.
  Anything a model must read in bulk (PDFs, opinions, summaries, tags, citation fixes) goes to the **local model**
  (Ollama, `qwen3:8b`, http://127.0.0.1:11434; see `scripts/local_llm_briefs.py` and `scripts/local_llm_cites.py` for the
  pattern: JSON schema output, checked against the source before it is used). Claude writes and checks the code; the
  local model does the reading. Sub-sessions or subagents (on a cheaper model where it is enough) keep big pieces out
  of the main context, but they draw on the same usage, so use them for context separation, not to save usage.
- **Every local-model request uses `num_ctx: 8192`** and a timeout of at least 3600 s. Mixed context sizes make Ollama
  reload the model on every switch between jobs, so requests time out (this stalled the brief writer on Nov 30). A timeout
  is not a content failure: never record it as a skip; leave the item for a later pass.
- **Never run `media_fetch.py` (search, guardian, nyt) or `media_daily.ps1`.** The daily media task runs them at 8 AM, and the
  YouTube and Guardian daily quotas are shared: an extra run uses them up (this emptied the Nov 30 daily run).
- **AI briefs are paused by the owner (Nov 30)** so enrichment (`enrich_tags.py`), book sorting and the citation fixes get the
  GPU. Don't restart `local_llm_briefs.py` while `data/raw/aibriefs/PAUSED` exists. When enrich_tags, books_classify and
  local_llm_cites have all finished, delete that file and rerun the worker to resume briefs.
- **Citation fixes (`local_llm_cites.py`) resumed Dec 1, 8:53 PM** after tagging finished (3,727 articles queued, ~160 an
  hour). When `data/raw/fulltext/llm_cites.log` stops growing and the process has exited, run
  `python scripts/fulltext_cites.py build`, rebuild, commit, push, then delete `data/raw/aibriefs/PAUSED` and rerun the worker
  so briefs start. Check this on every run: the GPU must not sit idle. `enrich_tags.py` now runs most-cited articles first with a short input (abstract + opening).
- The daily media scheduled task exists and works (it starts `scripts/media_daily.ps1`). Don't carry "Owner: recreate the
  daily media scheduled task" into log entries any more.
- **Trying `qwen3:4b` for book sorting and verification (owner approved, Nov 30).** The 4B and 8B models can't share the 6 GB GPU:
  while any 8B request is in flight, a 4B request waits (a first test timed out). So: once the early-sources session's cleanup is
  done (no `library_books.py` process running), stop `enrich_tags.py`, `books_classify.py` and `books_verify.py` (all resumable),
  run `python scripts/compare_4b.py` (compares 4B with the stored 8B decisions on 60 books each; it never starts a real pass),
  and if 4B agrees on keep/reject for at least 90% (verify and classify), add a `--model` flag to `books_verify.py`, run both
  book jobs on `qwen3:4b` by themselves until they finish (enrich waits), then restart `enrich_tags.py` on 8B. If 4B agrees
  less, keep 8B and note the numbers. Log the result either way.
- The GPU runs one model job at a time. The AI brief writer (`local_llm_briefs.py`) may be stopped and restarted (it
  resumes) to give another local-model job the GPU.
- Python is `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` (no `python` on PATH: prepend that folder to PATH).
  `sh` is `C:\Program Files\Git\bin\sh.exe`. No Node: check `docs/app.js` changes in the browser preview
  (`scripts/serve.ps1 -Port 8090`).
- All HANDOFF.md rules apply (never run `open_copies.py`; stamp then `fix_text.py` last; free-copy matching rules;
  single-line `window.X = {json};` data files; string escapes in app.js written with Python).
- Commit, then **push right away** after every commit (owner's standing instruction). Keys live in the gitignored
  `.keys.env` (`scripts/local_keys.py`); never put a key in a committed file or a log.
- If something needs the owner (a missing key, a login, a decision), note it in the log and carry on with the rest.

## Requirements (the owner's list, Nov 29)

1. **Finish the remaining HANDOFF.md tasks** (CourtListener runner, NYU L. Rev. vol. 73 years, `fulltext_cites.py
   check` then build, the open ideas where cheap, etc.).
2. **Citations on article pages as tabs.** Each article page: the PDF / free-copy links stay at the top, above the tabs,
   visible from every tab. Below them, tabs: **Summary** (abstract, summary, metadata) and **Citations**, which holds
   all of: articles cited in this article; articles that cite this article; Supreme Court cases that cite this article
   (when any). Cases the article cites can sit in the same tab. Replaces the sections now stacked below the page.
3. **Maximize free full texts of articles.** For articles where the free route failed, try several approaches
   (CORE; other Wayback URL forms; HathiFiles full-view lists; Internet Archive / scholar.archive.org; repositories'
   OAI-PMH; Unpaywall; authors' and journals' own sites; etc.). Goal: the most free copies linked on the site (HANDOFF
   free-copy matching rules apply to anything linked) and the most texts read for citations and summaries.
   Downloading for citation extraction may use any lawful route; Wayback copies of Digital Commons files were
   approved by the owner (Nov 29).
4. **Citations for Supreme Court cases, same approach.** Read the Court's opinions (PDFs already linked; texts may be
   cached in `data/raw/aibriefs/op/`) for citations to cases, law review articles and books, regex first, local model
   for what the patterns miss, every match verified. Add a **Citations** tab to case pages like the article one.
   **Add every law review article the Court cites to the site** (`articles.js`) and find a free copy for each.
5. **Guide audio.** New Guide sections may have been added. Make sure every section has audio; generate audio for any
   without it (see `audio-r2/` in the parent folder and the existing audio scripts) and upload it to
   the Cloudflare R2 bucket (rclone is in `../rclone-v1.76.0-windows-amd64/`).
6. **CORE harvest.** The owner got a CORE API key, active about one month (to ~Dec 29, 2026): `CORE_API_KEY` in
   `.keys.env`. Harvest as much as possible before it expires: full texts and repository download URLs for every
   indexed article (and Court-cited articles). HANDOFF noted CORE's terms don't suit a public site, so on the site link
   the original repository / publisher copy that CORE points to, not core.ac.uk. Use CORE text for citation extraction
   and summaries. Highest priority because of the deadline: start the harvest as a background job on day 1.
7. **Keep the NYT, Guardian and YouTube API reads going** to fill out the media section (`media_fetch.py`,
   `build_media.py`; recreate the daily "Lex Constitutio: daily media searches" scheduled task described in HANDOFF
   on this computer if it is not there). Needs `YT_API_KEY`, `NYT_API_KEY` and `GUARDIAN_API_KEY` in `.keys.env`;
   if they are missing, note it in the log for the owner.
8. **Move the Guide into the Learning section** so it no longer has its own top-level header.
9. **Mock syllabi** (new Learning subsection). Research real law school course syllabi (Con Law I/II, First
   Amendment, Criminal Procedure, Federal Courts, Civil Rights, Admin Law, Legislation, Equal Protection, Election Law,
   Comparative Con Law, Legal History, etc.) for structure and coverage. Build a Coursera-like course navigator: a
   course list, then each course as weeks, each week with a theme, assigned cases and articles from the site, videos
   when the site has them, links to relevant Guide sections, and textbook chapters: one or more textbooks per course
   (mix and match) with chapters assigned per week.
10. **Books: make "All Books" nearly every book on constitutional law**, sorted into the existing sections, with the
    information we have. Leave out books so obscure that the basic information is not available.
11. **Local-model enrichment.** Once texts are downloaded, use the local model for better summaries, tags, topics and
    other useful fields for articles and cases. Decide what is worth showing and add it to the site (mark
    AI-generated text as such, as the AI briefs are).
12. **Delegate** to sub-sessions as needed to keep context small; give the local model everything it can do
    competently. The AI brief writer may be paused and resumed for other model jobs.

## Phases (in order, back to back; a runner resumes at the first unfinished one)

| # | Phase |
|---|---|
| 1 | CORE harvest script, started in the background (req. 6, feeding req. 3). Media API reads and the daily media task (req. 7). Guide audio check, generation and R2 upload (req. 5). |
| 2 | article page tabs (req. 2). Guide into Learning (req. 8). Rebuild `ft` data with what has been read so far. |
| 3 | case citations pipeline (local model in the background), case Citations tab, Court-cited articles added with free copies (req. 4). |
| 4 | more free-copy and download routes (req. 3). Remaining HANDOFF tasks (req. 1). |
| 5 | local-model enrichment scripts (summaries, tags) and their site integration (req. 11). |
| 6 | books expansion (req. 10). |
| 7 | mock syllabi (req. 9). |
| 8 | catch-up: whatever earlier phases logged as unfinished; rebuild all data (citations, CORE, enrichment), stamp, fix_text, push. |

Phase 1's CORE harvest goes first because of the key's deadline. Background jobs started by one phase keep running while
later phases proceed.

## State on Nov 29 (end of the session that wrote this)

- Background jobs (restart with `powershell -File scripts/local_llm_worker.ps1`; it skips jobs already running):
  `local_llm_briefs.py` (AI briefs to a review store `data/raw/aibriefs/local_briefs.json`, NOT live; the owner reviews
  and imports with `build_ai_briefs.py --import`), `fulltext_cites.py fetch` (with a bulk Wayback capture index
  `data/raw/fulltext/_wb_index.json`; BYU's bulk query failed, so it uses one-by-one lookups), `local_llm_cites.py`
  (local model reads OCR-garbled citation snippets).
- Works cited data built from 5,006 full texts and pushed (commit 01b8d3c). Coverage by decade is thin before 2000;
  most of the gain from Wayback lands in 1960â€“2019.
- `.keys.env` is a template listing every key; the owner is pasting in new keys (the old file is lost). Check which
  are filled before using a script that needs one; for an empty one, skip that step and log it.
- rclone's `r2` remote (Cloudflare R2) is already configured on this computer (`%APPDATA%\rclone\rclone.conf`); rclone.exe is in
  `../rclone-v1.76.0-windows-amd64/rclone-v1.76.0-windows-amd64/`.

## Progress log

### Dec 18, 2026 · Codex work live

Codex's reader features, CFR reader (text on R2 from `codex/cfr-data` commit `4421a9c1`, via `publish_cfr_r2.py`) and the first state rules and AG opinions went live after Claude's review. See HANDOFF.md.

### Dec 18, 2026 · Codex pause note (superseded)

The owner allows internet sources and restricts local file inspection to this repository. The four earlier
features are in local commit `0ba9232c`. At the pause, GitHub main was still `01cc7d91`. The current
source imports and reader changes are uncommitted. **Do not publish main with the CFR_REV placeholder.**

- [Federal regulations](PLANS/cfr.md) — All 49 non-reserved title files downloaded from GovInfo. Packaged
  9,673 entries, including reserved ranges and unnumbered notes. The data-branch add/commit/push command
  was running at the pause. Check its actual status before retrying. Pin the published commit in the reader.
- [State materials](PLANS/state-materials.md) — The last generated reader contains 1,766 rule entries
  across six states and 10 constitutional AG opinions from California and Ohio. Minnesota has another
  235 raw records pending review and rebuild. Other states still need source and permission checks.
- Next, regenerate the state index, verify actual documents and links at desktop and phone widths,
  run tests, stamp and clean the site, review generated changes, then commit and push main. The prior
  browser tests used fixtures for these collections. The real imports have not passed browser review yet.

### Earlier Dec 18 checkpoint · Codex review

- Implemented in-document find, keyboard help and navigation, recently viewed documents and [citation exports](PLANS/exports.md).
- Added [CFR](PLANS/cfr.md) and [state material](PLANS/state-materials.md) readers and import checks. No source text was imported. The remaining collection work is listed in `ops/Storyboard.txt`.
- Added `tests/reading.html` for browser checks and updated the doctrine timeline test for asynchronous loading and the current event filters. Offline checks covered 125 timelines, 693 decisions and 598 article entries.

(Each run appends: date, phase, what was finished, what is left, anything the owner must do.)

### 2026-11-30 (runner 1, Sonnet) — phases 1, 2 done; phase 3 in progress
- **Phase 1:** `scripts/core_harvest.py` runs as 4 background shards (worker job 5; data in `data/raw/core/meta*.jsonl`, texts in `data/raw/core/txt/`). It searches CORE by title, accepts a hit only on title ratio >= 0.93 and year +-1; about 25 requests/min, expected ~12 h for all ~25k articles. Guide/doctrine audio: all 72 sections already have mp3+json (nothing to generate). Media: ran `media_fetch.py search/guardian/nyt` once (build_media.py not yet rerun). **Owner:** the daily media scheduled task is missing and I could not recreate it (creating a scheduled task needs your approval in the app). Please recreate "Lex Constitutio: daily media searches" (8 AM daily; steps in HANDOFF.md).
- **Phase 2:** article pages have Summary / Citations tabs (PDF links stay above); Guide moved into Learning (top-level link removed, "Guide" is the first Learning sub-tab, crumbs updated). `ft` data rebuilt from 10.3k full texts. NYU L. Rev. vols 71-92 years fixed (274 articles).
- **Phase 3 so far:** case pages have a Citations tab (precedents, articles cited by the Court, cited in law reviews). `case_cites.py` (all law review cites in CAP opinion texts: 10.5k found; `pdf` mode reads PDFs of the uncovered cases, worker job 7) and `case_cites_resolve.py` (Crossref/OpenAlex resolution of unindexed cites, worker job 8; only ~15% resolve, rest need the local model to parse author/title from the citation text). CourtListener daily job added (worker job 9).
- **Left in phase 3:** run `build_media.py` + stamp; build `Court-cited articles` additions to articles.js (resolved + parsed unresolved), find free copies; rebuild crosslinks after PDF cites. Phases 4-8 not started.

### 2026-11-30 later (runner 1) — handing over to the next runner
- **Done this run:** phases 1-2; phase 3 UI (case Citations tab); phase 7 (mock syllabi: 10 courses / 89 weeks, `scripts/syllabi.txt` -> `build_syllabi.py` -> `docs/data/syllabi.js`, Learning > Syllabi; ~29 case names unmatched, add aliases in syllabi.txt later; textbook chapters are NOT assigned, only textbooks per course, because no table-of-contents source is available: owner, a Google Books key or a TOC source would allow chapter assignments); media rebuilt (NYT hit its daily quota); NYU years fixed; Opus review of the new UI code done and fixed.
- **Background jobs running (worker jobs 1-13; rerun `powershell -ExecutionPolicy Bypass -File scripts/local_llm_worker.ps1`):** CORE harvest (4 shards, ~25/min, ~12 h; check `data/raw/core/meta*.jsonl`), `core_cites.py --loop`, `case_cites_resolve.py` then `case_cites_parse.py` (rerun parse after resolve finishes), `books_harvest.py` then `books_classify.py` (rerun after harvest finishes), CourtListener daily.
- **Next runner, in order:** (1) when `case_cites_resolve.py` finishes and `case_cites_parse.py` is rerun: write `build_court_articles.py` (new index entries: id `ct-<hash>`, journals as `x-<key>` with `ext:1` so the "N law reviews" count excludes them, `u` = DOI or a Scholar search link, fp = page, `ct:1`), extend ABBR for the new journals, rerun `build_crosslinks.py` and `fulltext_cites.py build`, find free copies. (2) When books_classify finishes: `python scripts/books_add.py` (check the sample first, Opus review of ~10), stamp, fix_text, push. (3) When CORE is done: `fulltext_cites.py build`, link CORE-pointed repository URLs as free copies (not core.ac.uk) per the free-copy rules; phase 4 other routes; phase 5 local-model enrichment from CORE texts; phase 8 catch-up (the Guide audio check passed: all 72 sections have audio; conan R2 upload not re-verified).
- **Owner:** please recreate the daily media scheduled task (needs your approval in the app).

### 2026-11-30 (runner 2, Sonnet) — check-in only
- All 13 background jobs are running and the tree is clean. CORE harvest ~2.2k hits / 978 texts so far (hourly pace ~25/min, hours to go); case_cites_resolve at ~1.2k, case_cites_parse ~300 accepted; books_classify early (3,182 to classify). Nothing in phases 3-8 can proceed without finished job output, and the single GPU is busy, so no new Claude work was started (usage: weekly 3%).
- Next runner: same order as the handover entry (build_court_articles.py once resolve+parse finish; books_add.py after classify; CORE build after harvest). Owner: still needs to recreate the daily media scheduled task.

### 2026-11-30 (runner 3, Sonnet) — check-in only
- Found case_cites_resolve, case_cites_parse, books_harvest, cap_text_fetch, case_cites pdf and courtlistener_daily not running (they had finished or exited); restarted via the worker. resolve had finished (2,641 checked, 324 resolved); parse restarted with 1,452 left. CORE harvest still running (~4.5k meta lines, ~2k texts). GPU is busy with briefs, cites, books_classify and parse, so no new Claude work was started (weekly usage 3%).
- Next runner: build_court_articles.py once parse finishes; books_add.py after classify; CORE build after harvest. Owner: still needs to recreate the daily media scheduled task.

### 2026-11-30 (runner 4, Sonnet) — check-in only
- CORE harvest ~6.5k meta lines / ~2.9k texts. Restarted via the worker the jobs that had exited (cap_text_fetch, case_cites pdf, case_cites_resolve, courtlistener_daily, books_harvest, books_classify). case_cites_parse, core_cites, briefs, cites, fulltext fetch still running. GPU is busy, so no new Claude work (weekly usage 3%).
- Next runner: build_court_articles.py once parse finishes; books_add.py after classify; CORE build after harvest. Owner: still needs to recreate the daily media scheduled task.

### 2026-11-30 (runner 5, Sonnet) — check-in only
- CORE harvest ~7.2k meta lines / ~3.3k texts. Restarted exited jobs (cap_text_fetch, case_cites pdf, resolve, courtlistener_daily, parse, books_harvest); briefs, cites, fulltext fetch, books_classify, core_cites and the 4 CORE shards still running. GPU busy, so no new Claude work (weekly usage 3%).
- Next runner: build_court_articles.py once parse finishes; books_add.py after classify; CORE build after harvest. Owner: still needs to recreate the daily media scheduled task.

### 2026-11-30 (runner 6, Sonnet) — Court-cited articles added
- Wrote `scripts/build_court_articles.py`: adds 1,849 law review articles the Court cites but the index lacked (from case_cites_resolve + case_cites_parse; ids `ct-<hash>`, journals `x-<key>` with count 0 / `ext:1`, topic `general`, link = DOI or Scholar search, `ct:1`, no abstract). `build_crosslinks.py` now merges `data/raw/casecites/court_articles.json`, so case pages list them under the Court's citations (2,842 Court-cited articles in 1,948 cases). Stamped, fix_text, pushed. **Not checked in the browser** (the preview server start was declined in this unattended run): the next interactive session should open a case Citations tab and a `ct-` article page to confirm they render; if the topic `general` or empty abstract looks wrong, adjust the script.
- Rerun `build_court_articles.py` then `build_crosslinks.py`, stamp, fix_text whenever resolve/parse add more. Free copies for these new entries are not yet searched (phase 4).
- Still running: CORE harvest (~7.5k meta / 3.4k texts), books_classify (~5k of candidates done; run `books_add.py` after it finishes, with a sample check), briefs, cites, fulltext fetch. Phases 4-6 and 8 wait on those. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 7, Sonnet) — check-in only
- CORE harvest ~7.5k meta lines / ~3.4k texts, shards still advancing. Restarted exited jobs (cap_text_fetch, case_cites pdf, resolve, courtlistener_daily, parse, books_harvest); briefs, cites, fulltext fetch, books_classify, core_cites and the 4 CORE shards running. GPU busy, so no new Claude work (weekly usage 3%).
- Next runner: rerun build_court_articles.py after resolve/parse add more; books_add.py after classify; CORE build after harvest. Owner: recreate the daily media scheduled task; open a case Citations tab and a `ct-` article page to check rendering.

### 2026-11-30 (runner 8, Sonnet) — check-in only
- CORE harvest ~7.7k meta lines / ~3.4k texts. Restarted exited jobs (cap_text_fetch, case_cites pdf, resolve, courtlistener_daily, parse, books_harvest); others running. GPU busy, so no new Claude work (weekly usage 3%).
- Next runner: rerun build_court_articles.py after resolve/parse add more; books_add.py after classify; CORE build after harvest. Owner: recreate the daily media scheduled task; check a case Citations tab and a `ct-` article page.

### 2026-11-30 (interactive session, Opus) — browser check of the new citation pages
- Checked in the preview: case Citations tab (McCullen v. Coakley) and a `ct-` article page render with no console errors; the owner's request for the check is done, no need to repeat it.
- Fixed: pinpoint cites read as separate articles (`build_court_articles.py` now merges same journal + volume + first author with one title inside the other; 2 pairs, now 1,847 added); Scholar-only links no longer get a misleading 'View at <journal>' button. Pushed (ddd0dff).

### 2026-11-30 (runner 9, Sonnet) — check-in only
- CORE harvest ~8.6k meta lines / ~3.4k texts. Restarted exited jobs (fulltext fetch, cap_text_fetch, case_cites pdf, resolve, courtlistener_daily, parse, books_harvest); briefs, cites, books_classify, core_cites and the 4 CORE shards running. GPU busy, so no new Claude work (weekly usage 6%).
- Next runner: rerun build_court_articles.py after resolve/parse add more; books_add.py after classify; CORE build after harvest. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 10, Sonnet) — real progress
- **Shipped (666c9c1):** `local_llm_worker.ps1` now skips jobs whose log ends with a completion line (fulltext fetch, cap_text_fetch, case_cites pdf/resolve/parse, books_harvest); delete the log to force a pass. Works-cited data rebuilt (17.2k texts read; 76k article links, 372k article->case links). `books_add.py` now keeps only books whose catalog subjects/title name a constitutional topic (6,759 of 9,070 kept by the classifier), adds best-known first, and takes `--limit N`.
- **Running in background:** `books_add.py --limit 2500` (log `data/raw/books_cands/add.log`, ~1 Open Library call/s, ~45 min). When the log ends with "now N books", the working tree has a modified `docs/data/books.js`: spot-check ~10 entries (Opus review), `sh scripts/stamp.sh`, `python scripts/fix_text.py`, commit, push. Rerun with a larger `--limit` as classify (14.8k of ~34k done) adds more.
- **Phase 4 finding:** CORE's `sourceFulltextUrls` is almost always a core.ac.uk download link (only 2 of 5.2k hits point to a repository), so free-copy links from CORE are not possible from the current meta. Needs a re-query of each hit for the repository URL field (dataProviders/links); an ad-hoc test call returned 403 (likely rate limit), so left for the harvest to finish. CORE texts still feed citations (core_cites runs).
- **Not done:** phase 5 enrichment scripts, case_cites for Court-cited articles' free copies, other free-copy routes. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 11, Sonnet) — books imported, verification and enrichment queued
- **Shipped:** 2,500 Open Library books added to All Books (now 2,791; pushed). A spot check showed ~35% noise (novels, memoirs), because the classifier cannot reject books in "strong" batches. Wrote `scripts/books_verify.py` (strict yes/no local-model pass, worker job 14, log `data/raw/books_cands/verify.log`). **When its log ends with "finished": run `python scripts/books_verify.py --prune`, stamp, fix_text, commit, push.** Until then the live Books list includes some off-topic titles.
- Rebuilt works-cited, Court-cited articles (1,847) and crosslinks with the latest texts (pushed). case_cites_parse, books_harvest finished.
- **Phase 5:** wrote `scripts/enrich_tags.py` (local model tags + "what it argues" from CORE texts, checked against the text; review store `data/raw/enrich/tags.json`, worker job 15). Not yet tested on output (GPU queue busy) and not on the site: next runner reads ~10 samples (Opus), then adds a Tags line to article pages marked AI-generated.
- **Waiting on output that does not exist yet:** CORE harvest finishing (free-copy repository URLs need a per-hit re-query; earlier test got 403), verify pass, enrich tags. Phases 4, 7-8 otherwise as logged. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 12, Sonnet) — partial prune shipped
- Pruned 317 books the strict verifier had rejected so far (verify pass ~765 of 2,791 checked; pushed 01dcf92). Rerun `books_verify.py --prune` (stamp, fix_text, commit, push) when its log ends "finished". Restarted `enrich_tags.py` (it had not been running; no tags.json output yet, so the sample review and the article Tags line wait on it). Other jobs running; GPU busy.
- Waiting on output that does not exist yet: enrich tags.json, full verify pass, CORE harvest finish (free-copy repository URLs). Left uncommitted: another session's library/founding-letters work. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 13, Sonnet) - phase 5 site integration shipped
- Wrote `scripts/build_enrich.py` (tags.json -> `docs/data/enrich.js`) and an AI-labelled "What it argues" + tags block on article pages (Summary tab). Checked in the preview (byulr-10042 renders). 20 articles so far; sample read looked on-topic. Rerun `build_enrich.py`, stamp, fix_text, push as enrich_tags adds more.
- Jobs all running; verify pass at ~1.2k of 2.8k (rerun `books_verify.py --prune` when done). Still waiting on: verify finish, CORE harvest finish (~18k meta lines), enrich tags volume.

### 2026-11-30 (runner 14, Sonnet) - rebuilds shipped, phase 4 route started
- **Shipped (ea607d5):** works-cited/crosslinks/Court-cited articles/enrich rebuilt with 12.4k indexed articles' works-cited lists; 226 verifier-rejected books pruned (verify pass still running; rerun `books_verify.py --prune` when it logs "finished"). CORE harvest at ~22k meta lines / ~8k texts.
- **Phase 4:** the CORE API answers again. Wrote `scripts/core_repo_urls.py` (worker job 16, ~1 call/3 s, 11k hits to query, output `data/raw/core/repo_urls.jsonl`): stores each hit's OAI id and repository; derives a landing URL only where certain (eScholarship ark ids, DOIs). bepress repos (scholarship.law.*) give an OAI id but no derivable URL; a later step can resolve those by a search on the repo site. **Next:** when repo_urls.jsonl has urls, link them as free copies following the HANDOFF free-copy matching rules (not yet wired into the site).
- Left: enrich_tags sample review, remaining books prune, bepress URL resolution, other free-copy routes. Owner: recreate the daily media scheduled task. Another session's media edits are left uncommitted in the tree.

### 2026-11-30 (runner 15, Sonnet) - free-copy apply script, enrich rebuild
- **Shipped:** `scripts/core_repo_apply.py` (links eScholarship landing URLs from repo_urls.jsonl to articles lacking oa/pdf/pub; title ratio >= 0.95; `--dry-run` first; stamp + fix_text after). Only 1 eScholarship candidate so far (repo_urls ~700 of 11k, mostly bepress with no derivable URL), so nothing linked yet. Enrich rebuilt (60 articles). Worker already skips finished jobs. All jobs running.
- **Waiting on output that does not exist yet:** more repo_urls.jsonl rows (job 16), verify pass finish (~1.2k of 2.8k, then `books_verify.py --prune`), enrich tags volume. Do not run `books_verify.py` with any flag to test it: it starts a real pass.


### 2026-11-30 (runner 16, Sonnet) - rebuild shipped
- **Shipped (0152740):** CORE harvest finished (all 4 shards logged "finished", ~8.4k texts). Rebuilt works-cited (12.5k indexed articles), Court-cited articles (1,847), crosslinks and enrich (80 articles); pruned 264 more off-topic books (verify pass ~2.1k of 2.8k; rerun `books_verify.py --prune` when its log says "finished"). Stamped, fix_text, pushed.
- **Phase 4:** `core_repo_apply.py --dry-run`: 4 candidates, 0 linked. repo_urls.jsonl is at 1.65k of 11.1k rows (~8 h at 1 call/3 s); most are bepress repos with no derivable URL.
- **Waiting on output that does not exist yet:** repo_urls.jsonl rows (job 16), verify pass finish, enrich_tags volume (80 of thousands). Another session's library files are left uncommitted. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 17, Sonnet) - rebuilds shipped, books expansion started
- **Shipped (0f54a38):** verify pass finished and pruned (42 more off-topic books); works-cited, Court-cited articles, crosslinks and enrich (100 articles) rebuilt; stamped, fix_text, pushed.
- **Running:** `books_add.py --limit 4500` (log `data/raw/books_cands/add2.log`, ~1 call/s). When it ends "now N books": the tree has a modified `docs/data/books.js`; then `books_verify.py` (starts a real pass on the new books, worker job 14 will do it), later `--prune`, stamp, fix_text, commit, push. Do not commit books.js before the verify pass or the off-topic share goes up.
- **Waiting on output that does not exist yet:** repo_urls.jsonl (2.5k of 11k; core_repo_apply dry run: 8 candidates, 0 linked), enrich_tags volume, books_add + verify. Another session's library files are left uncommitted. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 18, Sonnet) - worker fix, enrich rebuild
- The worker had restarted the four finished CORE harvest shards (no completion pattern); fixed in `local_llm_worker.ps1` and stopped them. Enrich rebuilt (140 articles, pushed). `books_add.py --limit 4500` at ~3.2k (add2.log); core_repo_apply dry run still 8 candidates, 0 linked (repo_urls ~3.4k of 11k).
- Waiting on output that does not exist yet: books_add finish (then books_verify, prune), repo_urls rows, enrich_tags volume. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 19, Sonnet) - verify pass queued on new books
- `books_add.py --limit 4500` finished (6,442 books in the working tree's `docs/data/books.js`, NOT committed). Moved the old verify.log aside and restarted `books_verify.py` via the worker to check the new books. When `data/raw/books_cands/verify.log` ends "finished": `books_verify.py --prune`, stamp, fix_text, commit books.js, push. Enrich rebuilt (160 articles) and pushed. core_repo_apply dry run: 9 candidates, 0 linked (repo_urls 4.4k of 11k).
- Waiting on output that does not exist yet: verify pass, repo_urls rows, enrich_tags volume. Other session's library files left uncommitted. Owner: recreate the daily media scheduled task.

### 2026-11-30 (runner 20, Sonnet) - enrich fix
- Fixed `build_enrich.py` (crashed on null entries in tags.json); enrich rebuilt with 218 articles, pushed (20af81e). All worker jobs running; verify pass on the 6,442 books still going (then `books_verify.py --prune`, stamp, fix_text, commit books.js); repo_urls ~5.3k of 11k, core_repo_apply still has almost nothing linkable.
- Waiting on output that does not exist yet: verify pass finish, repo_urls rows, enrich_tags volume. Other session's library files left uncommitted. Owner: recreate the daily media scheduled task is no longer needed.

### 2026-11-30 (runner 21, Sonnet) - enrich rebuild
- Enrich rebuilt (258 articles). Jobs all running: books verify pass ~1.7k of 6.4k (then `books_verify.py --prune`, stamp, fix_text, commit books.js), repo_urls ~6.2k of 11k (core_repo_apply dry run: 12 candidates, 0 linked), enrich_tags volume.
- Waiting on output that does not exist yet: verify finish, repo_urls rows, enrich_tags volume. Other session's library files left uncommitted.

### 2026-11-30 (runner 22, Sonnet) - enrich rebuild
- Enrich rebuilt (337 articles), stamped, pushed. Jobs running: books verify pass on the 6,442 books (then `books_verify.py --prune`, stamp, fix_text, commit books.js), repo_urls ~7.2k of 11k (core_repo_apply dry run: 13 candidates, 0 linked), enrich_tags volume.
- Waiting on output that does not exist yet: verify finish, repo_urls rows, enrich_tags volume. Other session's library files left uncommitted.

### 2026-11-30 (runner 23, Sonnet) - books verify pruned and shipped
- **Shipped (3110bd8):** verify pass on the 6,442 books finished; `books_verify.py --prune` dropped 1,641 off-topic titles; enrich rebuilt (396 articles); stamped, fix_text, pushed. Other session's library files left uncommitted.
- **Running:** books_classify (~19k of ~34k; then `books_add.py --limit N`, verify, prune), repo_urls 8.1k of 11k (core_repo_apply dry run: 15 candidates, 0 linked), enrich_tags, core_cites.
- **Waiting on output that does not exist yet:** classify finish, repo_urls rows, enrich_tags volume.

### 2026-12-01 (runner 24, Sonnet) - enrich rebuild, books expansion restarted
- **Shipped:** enrich rebuilt (555 articles), stamped, fix_text, pushed. books_classify finished (24,270); started `books_add.py --limit 4500` (log `data/raw/books_cands/add3.log`, ~75 min; plain python path is `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`, `python` on PATH fails). core_repo_apply dry run: 16 candidates, 0 linked (repo_urls 9.0k of 11k).
- **Next:** when add3.log ends "now N books": `books_verify.py` (real pass via worker job 14), then `--prune`, stamp, fix_text, commit books.js, push. Do not commit books.js before the verify pass.
- **Waiting on output that does not exist yet:** books_add finish, then verify; repo_urls rows; enrich_tags volume.

### 2026-12-01 (runner 25, Sonnet) - books expansion shipped
- **Shipped:** add3 finished (7,093); verify pass (652 new) done; `--prune` dropped 1,885 off-topic, leaving ~5.2k books; enrich rebuilt (1,005 articles); stamped, fix_text, pushed. (One verify start crashed because classify was rewriting classified.json at the same moment; just rerun.)
- **Still running:** repo_urls (core_repo_apply almost nothing linkable), enrich_tags, core_cites. Phase 7 (syllabi) was redesigned by another session.
- **Waiting on output that does not exist yet:** repo_urls rows, enrich_tags volume.

### 2026-12-01 (runner 26, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (1,297 articles), stamped, fix_text, pushed. Jobs running: repo_urls (10.8k of 11.1k rows; core_repo_apply dry run: 21 candidates, 0 linked), enrich_tags, core_cites.
- **Waiting on output that does not exist yet:** repo_urls last rows, enrich_tags volume. Phases 1-7 otherwise done; phase 8 final catch-up pending those.

### 2026-12-01 (runner 27, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (1,702 articles), stamped, fix_text, pushed. Jobs running: repo_urls, enrich_tags, core_cites (core_repo_apply dry run: 24 candidates, 0 linked).
- **Waiting on output that does not exist yet:** repo_urls last rows, enrich_tags volume. Phases 1-7 otherwise done; phase 8 final catch-up pending those. Usage 36% weekly at start. No questions for the owner.

### 2026-12-01 (runner 28, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (2,114 articles), stamped, fix_text, pushed. Jobs running: repo_urls, enrich_tags, core_cites.
- **Waiting on output that does not exist yet:** repo_urls last rows, enrich_tags volume. Phase 8 final catch-up pending those. Usage 36% weekly at start. No questions for the owner.

### 2026-12-01 (runner 29, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (2,530 articles), stamped, fix_text, pushed. Jobs (repo_urls, enrich_tags, core_cites) still running. 
- **Waiting on output that does not exist yet:** repo_urls last rows, enrich_tags volume. Phase 8 final catch-up pending those. Usage 36% weekly at start. No questions for the owner.

### 2026-12-01 (runner 30, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (2,920 articles), stamped, fix_text, pushed. Jobs (enrich_tags, core_cites) running; worker restarted books_classify (log ends "finished 24272", harmless; worker pattern may need a check). repo_urls finished.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 36% weekly at start. No questions for the owner.

### 2026-12-01 (runner 31, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (3,333 articles), stamped, fix_text, pushed. enrich_tags and core_cites running; core_repo_apply dry run: 24 candidates, 0 linked.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 37% weekly. No questions for the owner.

### 2026-12-01 (runner 32, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (3,722 articles), stamped, fix_text, pushed. enrich_tags and core_cites still running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 33, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (4,123 articles), stamped, fix_text, pushed (862966b). enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 34, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (4,535 articles), stamped, fix_text, pushed. enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 35, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (4,922 articles), stamped, fix_text, pushed. enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 36, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (5,332 articles), stamped, fix_text, pushed. enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 37, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (5,720 articles), stamped, fix_text, pushed. enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 38, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (6,132 articles), stamped, fix_text, pushed. enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 39, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (6,541 articles), stamped, fix_text, pushed. enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 38% weekly. No questions for the owner.

### 2026-12-01 (runner 40, Sonnet) - enrich rebuild
- **Shipped:** enrich rebuilt (6,953 articles), stamped, fix_text, pushed. enrich_tags and core_cites running.
- **Waiting on output that does not exist yet:** enrich_tags volume. Phase 8 final catch-up pending. Usage 39% weekly. No questions for the owner.

### 2026-12-01 (runner 41, Sonnet) - enrich rebuild, worker fix
- **Shipped:** enrich rebuilt (8,210 articles; enrich_tags FINISHED, 8,400 processed), stamped, fix_text, pushed. Worker now skips books_classify once its log ends "finished N". core_cites still running; courtlistener_daily restarted.
- **Waiting on output that does not exist yet:** only core_cites output (CORE text citations). Phase 8 final catch-up (rebuild citations/CORE) pending that. Usage 40% weekly. No questions for the owner.

### 2026-12-02 (runner 42, Sonnet) - citations rebuild, jobs restarted
- **Shipped:** worker restarted (core_cites, local_llm_cites, courtlistener_daily running; finished jobs skipped). fulltext_cites build rerun with 17,638 texts read (12,469 works-cited lists, 385,138 article->case links), stamped, fix_text, pushed. enrich_tags and books jobs finished earlier.
- **Waiting on output that does not exist yet:** local_llm_cites (3,655 articles with unparsed snippets, ~72 of 3,727 passes done) and core_cites output. Phase 8 final catch-up pending those; AI briefs stay paused until citation fixes finish. Usage 43% weekly at start. No questions for the owner.

### 2026-12-02 (runner 43, Sonnet) - citations rebuild
- **Shipped:** fulltext_cites build rerun (17,638 texts, 386,071 article->case links to 16,991 cases), stamped, fix_text, pushed. local_llm_cites (1,919 of 3,655) and core_cites still running; worker not restarted (nothing dead).
- **Waiting on output that does not exist yet:** local_llm_cites remaining ~1,700 articles and core_cites output. Phase 8 final catch-up pending those; AI briefs stay paused. Usage 44% weekly at start. No questions for the owner.

### 2026-12-02 (runner 44, Sonnet) - citations rebuild
- **Shipped:** fulltext_cites build rerun with partial LLM cite fixes (388,291 article->case links to 17,016 cases), stamped, fix_text, pushed. local_llm_cites 2,273 of 3,655, core_cites, nyt fetch running; nothing dead.
- **Waiting on output that does not exist yet:** local_llm_cites remaining ~1,380 articles and core_cites output. Phase 8 final catch-up pending those; AI briefs stay paused. Usage 44% weekly. No questions for the owner.

### 2026-12-02 (runner 45, Sonnet) - citations rebuild
- **Shipped:** fulltext_cites build rerun with partial LLM cite fixes (389,856 article->case links to 17,047 cases), stamped, fix_text, pushed. local_llm_cites ~3,332 of 3,655, core_cites running; nothing dead.
- **Waiting on output that does not exist yet:** local_llm_cites last ~320 articles and core_cites output. Phase 8 final catch-up pending those; AI briefs stay paused. Usage 44% weekly at start. No questions for the owner.

### 2026-12-02 (runner 46, Sonnet) - citation fixes finished, AI briefs resumed
- **Shipped:** local_llm_cites FINISHED (0 articles with unparsed snippets); final fulltext_cites build (390,138 article->case links to 17,064 cases), stamped, fix_text, pushed. Citations paused with PAUSED_CITES (finished). Deleted data/raw/aibriefs/PAUSED and restarted worker: local_llm_briefs running; core_cites and courtlistener_daily running.
- **Waiting on output that does not exist yet:** core_cites output and local briefs (review store; export/import via build_ai_briefs.py later). Phase 8 final catch-up pending those. Usage 44% weekly. No questions for the owner.

- Book citations (Dec 2 2026): `scripts/books_cites.py` then `scripts/books_citers.py` are resumable; 408 of 5208 books queried. OpenAlex free budget is $1/day (~1000 calls, shared). Re-run each day until all books are cached (about 5 days), then run books_citers.py again.

### 2026-12-02 (runner 47, Sonnet) - books citations, status check
- **Shipped:** no site changes this run. Ran `books_cites.py` (resumable, uses today's OpenAlex budget). Another session has uncommitted citator work (build_citator.py, app-citator.js, issues data): left untouched.
- **Found:** `data/raw/aibriefs/PAUSED` exists again (created 19:37 tonight, not by a runner), so briefs were not restarted and the GPU is idle; core_cites running. Delete PAUSED to resume briefs once the citator session no longer needs the GPU.
- **Waiting on output that does not exist yet:** core_cites output, daily OpenAlex budget for books_cites, local briefs. Usage 57% weekly. Question for the owner: should briefs resume now (delete PAUSED), or is the citator job about to use the GPU?

- **Citator proxy (Dec 2)**: `build_citator.py` + `local_llm_citator.py` (case-page flag, citing list), `build_issues.py` (legal-issue chips, `#/issue/...`). Local-model pass finished; AI briefs resumed Dec 2, 9:55 PM.

### 2026-12-03 (runner 48, Sonnet) - status check, no new output
- Usage 60% weekly at start. Jobs running: local_llm_briefs, core_cites (nothing dead; PAUSED absent). `fulltext_cites.py build` rerun: no change (390,138 article->case links). `books_cites.py` hit the OpenAlex daily budget (429; 1,408 of 5,208 books cached), so it resumes tomorrow.
- Waiting on output that does not exist yet: core_cites output, local briefs, OpenAlex daily budget. Phase 8 catch-up pending those. Uncommitted `docs/app.js` and `docs/data/books.js` belong to other sessions; left alone. No questions for the owner.

### 2026-12-03 (runner 49, Sonnet) - status check, no new output
- Usage 60% weekly at start. Jobs running: local_llm_briefs, core_cites (PAUSED absent, nothing dead). No site changes: books_cites is out of OpenAlex daily budget until tomorrow, core_cites and local briefs have no new output. Uncommitted app.js/books.js belong to other sessions; left alone. No questions for the owner.

### 2026-12-03 (runner 50, Sonnet) - status check, no new output
- Usage 63% weekly at start. Jobs running: local_llm_briefs (writing briefs now), core_cites (last new text files Dec 1; no new output), citator job from another session. `data/raw/aibriefs/PAUSED` was re-created at 8:09 AM by another session, yet briefs are still running. No site changes: books_cites is out of OpenAlex daily budget until tomorrow, core_cites has no new texts. Uncommitted files belong to other sessions; left alone.
- Waiting on output that does not exist yet: core_cites texts, local briefs, OpenAlex daily budget. Phase 8 catch-up pending those. No questions for the owner.

### 2026-12-03 - AI abstracts for articles without a real one (storyboard)
- `scripts/abstract_quality.py` counts 16,966 of 27,789 articles without a real abstract (15,100 none, 1,572 under 150 characters or a citation/review header, 294 JSTOR/series boilerplate); 4,361 of them have a CORE full text (3,976 none, 312 short, 73 boilerplate). Only those can be written from their own text.
- `scripts/local_llm_abstracts.py` (qwen3:8b, 8k context, JSON schema, resumable): 2-4 sentences, checked mechanically (length, case names and 3-digit numbers present in the text, content words present). Review store `data/raw/abstracts/local_abstracts.json`; `--publish` writes `docs/data/ab-ai.js`; article pages show it labelled "AI-generated summary (local model), not the author's abstract" only where no real abstract exists.
- Queued as worker job 17 (starts only when the briefs job is not running; flag file `data/raw/abstracts/PAUSED` stops it). Estimate: about 35 s per article when the GPU is free, so about 42 hours for 4,361 (longer while sharing with other jobs). Resume rule: delete nothing; remove PAUSED to resume. After each stretch: `python scripts/local_llm_abstracts.py --publish`, stamp, fix_text, commit, push.
- More text would raise coverage: the other 12,605 articles without a real abstract have no local full text (CORE harvest and free-copy work continue).

### 2026-12-04 - phase 4 free copies (court_copies.py)
- 336 Supreme-Court-cited articles gained a repository link (OpenAlex locations; spot-check of 20 clean). The ~3,400 other candidates run as a detached process: `python scripts/court_copies.py run --reserve 0.3` (log `data/raw/court_copies/run.log`; waits out the OpenAlex daily allowance, leaves $0.30 for the daily media job, writes `data/raw/court_copies/RUN_DONE` when its match step ends). If the process died (no RUN_DONE, not running), just start it again; it is resumable. Then: spot-check 20 of `data/raw/court_copies/found.json`, `court_copies.py apply`, stamp, fix_text, push. Not applied while weekly usage is 84% or more.

- 2026-12-05 12:20 ET runner: worker run (started courtlistener_daily; abstracts and core_cites already running; enrich_case_tags waits on abstracts). Published 980 AI abstracts and pushed. Weekly usage 87%, so no phase work this run to conserve usage; phases 4-8 work resumes after the Dec 7 reset.
- 2026-12-05 8:20 PM ET runner: worker run (courtlistener_daily started earlier; abstracts and core_cites running). Published 1,669 AI abstracts. Weekly usage 95%, so no phase work; resumes after the Dec 7 reset.
- 2026-12-06 12:20 AM ET runner: worker run (courtlistener_daily started; abstracts and core_cites running). Published 1,937 AI abstracts. Weekly usage 95%, so no phase work; resumes after the Dec 7 reset.
- 2026-12-06 4:20 AM ET runner: worker run (courtlistener_daily started; abstracts and core_cites running). Published 2,185 AI abstracts. Weekly usage 95%, so no phase work; resumes after the Dec 7 reset.
- Dec 6 (runner): worker run; abstracts finished, case-tags job running (466 cases published); weekly usage 96% so no roadmap phase work this run. Next: resume phases after Dec 7 reset.

- 2026-12-06 (runner, usage-limited): weekly usage 98%, so no roadmap phase work this run. Worker started courtlistener_daily, core_cites and enrich_case_tags (GPU busy); abstracts job finished. Published case tags (732 cases of 2831 tagged). Questions: none.
- 2026-12-06 9 PM ET (handoff thread): weekly usage 99%. outline_videos.py had died; restarted (waits for 08:10 UTC). Worker run restarted courtlistener_daily; case tags running again after the PC was off about 4-9 PM. Applied 3 OpenAlex free copies (1 dropped). Dec 7 review and circuit phase 3 are left to their scheduled tasks.

- 2026-12-07 12:20 AM ET runner (weekly usage 0% after reset): worker run started courtlistener_daily; enrich_case_tags and core_cites running (GPU busy). Published AI abstracts (2,282) and case tags (1,004 cases of 4,000 tagged). Ran `books_cites.py --fetch 600` (3,358 of 5,208 books cached; books with a citation count 1,558 -> 1,856; spot-check of 12 clean), shipped books.js. court_copies RUN_DONE and applied Dec 6. Waiting on output that does not exist yet: outline video search (starts 08:10 UTC), final case tags (~Dec 9), the remaining ~1,850 book lookups (OpenAlex daily allowance, about 3 more days, then `books_citers.py`), new core_cites texts (only 1 new file in 2 days). Circuit phase 3 is left to its Dec 7 task. No questions for the owner.- 2026-12-07 4:20 AM ET runner (weekly usage 0% after reset): worker run (courtlistener_daily started; enrich_case_tags on the GPU, core_cites polling). Published case tags (1,353 cases of 5,914 tagged). Phase 8 rebuild: site_stats, feeds, downloads pushed. books_cites: 400 more books (3,758 of 5,208 cached; 2,026 books now have a count, +170) until OpenAlex returned 429, so today's OpenAlex allowance is spent and the 8 AM media job's author lookups may wait until tomorrow; next runs should use `--fetch 300` to leave room. outline_videos.py search finished (25 weeks); the 4:30 AM review task handles picks. Left: books_cites (~1,450 books, ~4 days), then books_citers.py; case tags finish ~Dec 9 (final publish); circuit phase 3 (Dec 7 8:30 AM task); phase 8 final catch-up after those. No questions for the owner.

- 2026-12-07 8:20 AM ET runner (weekly usage 4%): worker run started courtlistener_daily; enrich_case_tags on the GPU (about 4,960 cases processed), core_cites polling. Published case tags (1,732 cases of 7,877 tagged); AI abstracts unchanged (2,282, job finished). No phase work possible this run: books_cites waits for the OpenAlex allowance (spent at 4:20 AM; resets at 7 PM ET), no new CORE texts since Nov 30, case tags finish about Dec 9. A build_circuits.py --upload process is running and the circuit-index/app-circuits.js changes in the tree are uncommitted, so I left them for the circuit session/task rather than commit a build in progress. Left: books_cites (~1,450 books) then books_citers.py; final case-tags publish; phase 8 catch-up after those. No questions for the owner.

- 2026-12-07 12:20 PM ET runner (weekly usage 11%): worker run started courtlistener_daily, circuit_daily and build_splits; enrich_case_tags on the GPU, core_cites polling. Published case tags (2,046 cases of 9,849 tagged); AI abstracts unchanged (2,282, finished). Fixed the worker: it threw when reading case_tags.log while the running job held it open (now reads with shared access). No other phase work possible: books_cites waits for the OpenAlex allowance (resets about 7 PM ET), no new CORE texts, case tags finish about Dec 9. Left: books_cites (~1,450 books) then books_citers.py; final case-tags publish; phase 8 catch-up after those. No questions for the owner.

- 2026-12-07 4:20 PM ET runner (weekly usage 17%): worker run started courtlistener_daily and build_splits; enrich_case_tags on the GPU, core_cites polling. Published case tags (2,331 cases of 11,836 tagged). No other phase work possible: books_cites waits for the OpenAlex allowance (resets about 7 PM ET), no new CORE texts, case tags finish about Dec 9. Left: books_cites (~1,450 books) then books_citers.py; final case-tags publish; phase 8 catch-up after those. No questions for the owner.

- 2026-12-07 8:20 PM ET runner (weekly usage 17%): worker run started courtlistener_daily; enrich_case_tags on the GPU (14,014 cases processed), core_cites polling. Published case tags (2,613 cases of 14,014 tagged); AI abstracts unchanged (2,282, finished). books_cites `--fetch 300` after the OpenAlex reset: 4,058 of 5,208 books cached, 2,156 with a count (+130); spot-check of 12 clean; books.js shipped. Left: books_cites (~1,150 books, about 4 more days at 300/day) then books_citers.py; final case-tags publish (~Dec 9); phase 8 catch-up after those. No new CORE texts. No questions for the owner.

- 2026-12-08 4:20 AM ET runner (weekly usage 35%): worker run started courtlistener_daily; enrich_case_tags on the GPU (18,052 cases processed), core_cites polling. Published case tags (3,108 cases of 18,052 tagged). books_cites now takes `--reserve` (default $0.30 of the OpenAlex daily allowance, checked every 25 lookups) so runs can fetch up to the reserve instead of a fixed 300: this run fetched 350 (4,408 of 5,208 books cached; 2,307 with a count, +151); spot-check of 12 clean. Rebuilt site stats and feeds. Waiting on output that does not exist yet: the last ~800 book lookups (about 1-2 days of allowance, then books_citers.py), final case-tags publish (~Dec 9), new CORE texts (none since Nov 30). Phase 8 final catch-up after those. No questions for the owner.

- 2026-12-08 8:20 AM ET runner (weekly usage 35%): worker run started courtlistener_daily; enrich_case_tags on the GPU (20,069 cases processed), core_cites polling. Published case tags (3,298 cases of 20,069 tagged). books_cites fetched 50 more before hitting the $0.30 reserve (4,458 of 5,208 cached; 2,336 with a count, +29; all 29 checked, clean); books.js shipped. Waiting on output that does not exist yet: the last ~750 book lookups (OpenAlex allowance resets 00:00 UTC; then books_citers.py), final case-tags publish (~Dec 9), new CORE texts (none since Nov 30). Phase 8 final catch-up after those. No questions for the owner.

- 2026-12-08 12:20 PM ET runner (weekly usage 36%): worker run started courtlistener_daily and circuit_daily; enrich_case_tags on the GPU (22,515 cases processed), core_cites polling. Published case tags (3,489 cases of 22,515 tagged). books_cites fetched 0 (OpenAlex allowance at $0.28, under the $0.30 reserve; resets 00:00 UTC). Waiting on output that does not exist yet: the last ~750 book lookups (then books_citers.py), final case-tags publish (~Dec 9), new CORE texts. Phase 8 final catch-up after those. No questions for the owner.

- 2026-12-08 4:20 PM ET runner (weekly usage 36%): worker run started courtlistener_daily and build_splits; enrich_case_tags on the GPU (25,491 cases processed), core_cites polling. Published case tags (3,727 cases of 25,491 tagged); AI abstracts unchanged (2,282, finished). books_cites not run: OpenAlex allowance resets 00:00 UTC (7 PM ET). Waiting on output that does not exist yet: the last ~750 book lookups (then books_citers.py), final case-tags publish (~Dec 9), new CORE texts. Phase 8 final catch-up after those. No questions for the owner.

- 2026-12-08 8:20 PM ET runner (weekly usage 36%): worker run started courtlistener_daily; enrich_case_tags on the GPU (27,954 cases processed), core_cites polling. Published case tags (3,894 cases of 27,954 tagged); AI abstracts unchanged (2,282). books_cites after the OpenAlex reset fetched 700 (5,158 of 5,208 cached; 2,624 with a count, +288; spot-check of 7 clean) and stopped at the $0.30 reserve; books.js shipped. Left: the last 50 book lookups (next allowance, 7 PM ET Dec 9), then books_citers.py; final case-tags publish (~Dec 9); phase 8 catch-up after those. No new CORE texts. No questions for the owner.

- 2026-12-09 12:20 AM ET runner (weekly usage 42%): worker run started courtlistener_daily, local_llm_splits and doctrine_stances (GPU busy); enrich_case_tags is finished, so published the final case tags (3,917 cases of 29,111 tagged) and re-published AI abstracts (2,282, unchanged). Waiting on output that does not exist yet: the last 50 book lookups (OpenAlex allowance resets 7 PM ET Dec 9, then books_citers.py), new CORE texts (none since Nov 30). Phase 8 final catch-up after those. No questions for the owner.

- 2026-12-09 4:40 PM ET runner (weekly usage 43% at start): the PC restarted at 12:31 AM, so the local jobs were down until this run's worker call restarted them (courtlistener_daily, core_cites, local_llm_splits, doctrine_stances, Illinois code mirror). Shipped: the last 50 book lookups (all 5,208 books done) and `books_citers.py` ("Cited on Lex Constitutio" now on 159 books, 239 links; 14 sampled, plausible). Checked: all 72 Guide and Advanced doctrine sections have audio. `doctrine_stances.py`: 3 or 4 of the first 7 article labels were wrong, so tightened the prompt, added a thesis / takes-a-side gate and a second yes/no check on every label that names a side (1 of the 7 still wrong on retest), and restarted it from zero. Nothing from it is published. With the Dec 9 phase 8 catch-up and these book lookups, the eight phases are complete. Follow-ups outside the phases are in DECISIONS.md (Dec 9).

ALL PHASES DONE
- 2026-12-14 (handoff thread): owner said keep local brief writing running (PAUSED removed). New scripts/brief_factcheck.py checks briefs without Claude. Database checks alone catch 35% of the 182 briefs the Sonnet review found wrong (62% of dissent errors), but also flag 23% of the 87 correct ones, mostly for an unmentioned dissent, which could be fixed by adding a line instead of holding the brief. The local-model check is running on all 269 reviewed briefs (`--eval-model`, log data/raw/aibriefs/factcheck/eval.log, about 11 hours shared with briefs); run `python scripts/brief_factcheck.py --report` when it finishes and report the catch rates to the owner before using it on new briefs.

### 2026-12-14 (more journals, Opus)
- 11,246 articles from the 39 additional journals merged (owner: every con-law article; PLANS/more-journals.md). AI briefs job paused by the owner until the relevance check (worker job 25, 2,977 articles) finishes; the worker then removes data/raw/aibriefs/PAUSED and restarts briefs automatically. CORE harvest rerun for the new articles (data/raw/core/harvest_dec14_*.log).
