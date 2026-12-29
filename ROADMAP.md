# Standing working rules (from the Dec 2026 roadmap)

The Dec 2026 roadmap is finished (Dec 9) and its scheduled runner is retired. What is left here is what still applies: how to
spend usage and the ground rules. The old run log is in this file's git history. Open work is in
`ops/Storyboard.txt`.

The coordinator hands over to Codex at about 80% of the week's usage: `ops/coordination.md`.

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
