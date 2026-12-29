---
name: lex-constitutio
description: How the owner wants work done on Lex Constitutio (the constitutional-law site in LexConstitutio/, served from docs/ at lexconstitutio.com). Load it before any task in this project - site features, data builds, In the media, case pages, AI briefs, the library, the Originalist's Corner, Guide, Learning and course outlines, articles index, local-model (Ollama) jobs, scheduled tasks, status updates - and when routing work to sub-sessions. Covers workflow (commit and push, sub-sessions, usage limits, background jobs), sourcing and licensing rules, data-accuracy standards, UI conventions, and how to report back.
---

# Working on Lex Constitutio

The owner runs this site alone and works with Claude across many sessions, often from a phone over Remote Control. Follow these
rules without being reminded. When a rule here conflicts with a newer instruction from the owner, the owner wins; update this file.

## The project

- Repo: `C:\Users\jakbe\Documents\Claude\ConLawReview\LexConstitutio` (GitHub `norm4427/LexConstitutio`, branch `main`).
  The site is a vanilla-JS single-page app in `docs/` (`docs/app.js`, `docs/app-stats.js`, `docs/index.html`, `docs/styles*.css`)
  with data files `docs/data/*.js` (`window.X=` assignments) built by scripts in `scripts/`.
- The owner's to-do list is `ops/Storyboard.txt` in the repo (moved Dec 15 so cloud sessions have it; keep it current and
  remove items once done). A copy of this skill is at `ops/skill/`: after editing either copy, copy it to the other and commit.
- Items marked **[Codex]** in the Storyboard's CODEX TASKS list are Codex's, in the order of its queue in the Slack channel. Never start,
  edit or finish them or their files unless the coordinator moves one; when Codex hands one over, review it (rules, licensing, preview)
  and move it off the list.
- `HANDOFF.md` records setup and in-progress work from other computers; read it at the start of a session. `ROADMAP.md` is the
  running plan (requirements, ground rules, progress log) and holds the current **usage-stewardship** rules; read it before
  batch work and add new standing rules to it.
- After changing anything in `docs/`, run `sh scripts/stamp.sh` (cache-busting; sets `window.LC_VER`, also used for the
  "Last updated" footer), then `python scripts/fix_text.py` last. Never run `scripts/open_copies.py`.
- Data files stay single-line `window.X = {json};`. Write string escapes into `docs/app.js` with a Python patch script.
- Python: `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` (not on PATH; Python310 also exists), always with
  `PYTHONIOENCODING=utf-8`. Git Bash `sh` is at `C:\Program Files\Git\bin\sh.exe`. There is no Node.
- PowerShell 5.1 pitfalls: `Set-Content -Encoding utf8` adds a BOM (it broke a scheduled task's SKILL.md), so write files that
  other tools parse with `[IO.File]::WriteAllText($p, $s, (New-Object Text.UTF8Encoding $false))`; `*>>` writes UTF-16 logs
  (read them with `Select-String`, not a UTF-8 reader).
- Local preview: `.claude/launch.json` config `docs`, port 8090. Verify every visible change there (desktop and,
  for layout, phone width) before reporting it done; use `read_page`/`javascript_tool` checks, screenshots when visual.
- Pitfall that has bitten repeatedly: bash heredocs turn `\b`, `\1` and similar escapes inside Python strings into control
  characters. Write patch scripts with the Write tool, or check the result for `chr(8)` / `chr(1)` before running.
- README lists the build steps; add every new script to it.

## Workflow

- **Claude coordinates** (owner, Dec 29, 2026): it decides the order of work, assigns it to the other agents, reviews and merges, and
  updates the owner twice a day, largely on its own. Steps that can't be undone and items on hold still need the owner. It posts
  a check-in in the channel twice a day; near the weekly limit, or after 16 hours without one, Codex stands in. All of this is in `ops/coordination.md`.
- **Tell the other agents.** Before starting a task, read the Lex Constitutio Slack channel and claim the task there; hand over and
  finish in the same thread. `ops/coordination.md` has the routine, and what to do when Slack can't be reached.
- **Commit and push every change.** Push right after each commit (`git push origin main`; on rejection
  `git pull --rebase origin main`, then push). No need to ask. Commit messages end with the attribution line the harness gives.
  Commit only the files you changed: other sessions work in the same checkout.
- **Sub-sessions.** Send new requests to the sub-session that owns that area, or start a new one, rather than doing everything in
  one long chat. Current owners (check `list_sessions` for the live list):
  - Supreme Court case pages (Authorities, Parties & advocates, In the media, newspapers): the "case pages" session.
  - Justice ratings, statistics, outcome predictions: the "justice ratings" session.
  - Library reader, Originalist's Corner texts, header and site blurbs: the "library reader" session.
  - Free copies of JSTOR-only articles: the "free-article-copies" session (light model).
  - Learning (landing page, Guide, Course outlines, Flashcards), the in-site PDF viewer and side-by-side view: "learning-redesign".
  - Early primary sources in the Originalist's Corner and course outlines; the daily Supreme Court refresh: "early-sources"
    (it started "schedule-daily-supreme-c").
  - News fetchers (NewsAPI, GNews, NewsData, Event Registry, Chronicling America, Wayback SCOTUSblog/WaPo): "news-sources".
  Design-heavy work (redesigns, picking sources) goes to Opus sub-sessions, and Opus reviews their result; mechanical work goes to
  Sonnet or Haiku. A session may start nested sub-sessions when the owner asks for them.
  If a new session can't be started (Remote Control blocks it), give the work to the most relevant idle session and say so.
  Forward the owner's words verbatim in the brief, plus the context the other session needs. Relay each session's result to
  the owner in a line or two, and push its commits if it could not (relayed instructions can't authorize another session's push).
- **Usage.** The owner is on Pro and does not want to pay extra or burn the week. Follow ROADMAP.md's stewardship rules
  (budgets, the local Ollama model for bulk reading/writing, Sonnet/Haiku for routine work, Opus to review). Use a lighter model
  for any sub-session the owner calls routine. Check `get_usage` before big batches. No cap inside the 5-hour window (the owner
  wants work to run flat out and to resume the moment a limit resets, not spaced out), but a batch may use at most 80% of the
  weekly limit. Hitting a limit is never a reason to shut down or abandon work: anything that must keep going runs on the local
  model or as a detached process that doesn't need a Claude session. Cut recurring Claude runs that only rebuild (the roadmap
  runner went from hourly to every 4 hours, which saved about 1% of the week per skipped run).
- **Background jobs.** Long fetches run in the background, are resumable, and cache under `data/raw/`. If the app was closed,
  check which jobs died and restart them, but never restart a job whose log shows it finished, and never leave the GPU idle when
  queued work remains. A timeout or connection error is retried, never recorded as a skip. Pause a job with a flag file the
  launcher checks (`data/raw/aibriefs/PAUSED` for briefs, `data/raw/fulltext/PAUSED_CITES` for citation fixes) and note in
  ROADMAP.md when it should resume. Scheduled follow-ups go in as scheduled tasks and are mentioned to the owner.
- **Local model (Ollama).** `%LOCALAPPDATA%\Programs\Ollama\ollama.exe`, `qwen3:8b` (`qwen3:4b` also pulled) on a GTX 1660 Ti
  (6 GB) with 32 GB RAM. Every request uses `num_ctx: 8192` (mixed sizes force reloads and timeouts), `think: false`, a JSON
  `format` schema and a 3600 s timeout. Throughput is about 130-140 requests an hour shared by every job, and two models can't
  share the GPU, so run one model at a time and pause lower-priority jobs to speed up the one that matters. Model output is a
  review store under `data/raw/` and is checked mechanically (quotes verbatim, tags present in the text, one item per input)
  before anything goes live. Jobs start from `scripts/local_llm_worker.ps1`.
- **Scheduled tasks** run from Windows Task Scheduler with no Claude usage and no permission prompts (Dec 15): "Lex
  Constitutio local job watchdog" (every 30 min and at sign-in, `scripts/local_llm_worker.ps1`, restarts dead local jobs;
  local-model order is article abstracts, then article tags, then AI briefs), "Lex Constitutio daily media" (7 AM,
  `scripts/run_scheduled.ps1 media`) and "Lex Constitutio Supreme Court refresh" (weekdays 10:20 AM and 4:20 PM Eastern,
  `scripts/run_scheduled.ps1 scotus`). The Claude app tasks `lex-daily-media` and `lex-scotus-refresh` are switched off.
  "Lex Constitutio weekly U.S. Code refresh" (Saturdays 5 AM, `scripts/run_scheduled.ps1 uscode`) rebuilds the Code and act pages.
  Prefer a Windows task for any recurring job that only runs a script. The daily media task owns the news APIs' daily
  quotas: nothing else runs `media_fetch.py` or `media_daily.ps1`. Publishing stays with the session that owns each job.
- **Ask only real decisions**, one at a time, with a recommendation. Otherwise act. When something is blocked (site refuses
  bots, a quota is spent, a source isn't free), stop that piece, say exactly why, and offer the alternatives.

## Sourcing and licensing (non-negotiable)

- Only sourced, free-to-reuse material. Err on the side of exclusion when a match or a license is uncertain.
- Never bypass paywalls, logins, captchas, bot protection or robots rules; never use shadow libraries. A 403 or "Access Denied"
  means stop (e.g. ABA Preview, justice.gov blocked automated access; Justia shows captchas; CourtListener needs an account).
- No accounts created on the owner's behalf. Keep the owner's email out of requests and files.
- API keys live only in the gitignored `.keys.env` at the repo root (read by `scripts/local_keys.py`); the owner pastes them
  in. Never print, log or commit a key. When a new source needs a key, add a blank line with a note to `.keys.env` and ask the
  owner to fill it. Filled now: YouTube, NYT, Guardian, CourtListener, data.gov, OpenAlex, CORE (expires about Dec 29, 2026),
  NewsAPI (dev-only plan, unused), GNews, NewsData, Event Registry. Google's Custom Search JSON API is closed to new customers,
  so that route is dead.
- Approved exception: Wayback Machine raw copies (`id_`) of Digital Commons PDFs, found through the bulk CDX index, are allowed
  (the owner approved it). Digital Commons itself returns 403 to scripts, and SCOTUSblog's API is behind Cloudflare: don't retry
  them directly.
- Only public-domain material (Supreme Court opinions) is mirrored to Cloudflare R2 (`rclone` remote `r2:`); never re-host
  in-copyright articles.
- Credit every source on the page where its material appears.
- Known license decisions: lonang.com marks pages "All Rights Reserved", so its transcriptions are quoted briefly, never
  republished in full; full texts come from Project Gutenberg and Wikisource. Oyez text is CC BY-NC with attribution.
  U.S. government works (Constitution Annotated, CRS, U.S. Reports syllabi) and pre-1930 texts are public domain.
- Podcast audio is never played on the site. Only YouTube's official embeds play in the page; everything else links out to the
  show's own episode page (or Apple Podcasts/Spotify), never to a YouTube search.
- AI-written content is allowed only as the case briefs the owner asked for, always under the AI-generated notice, with every
  quotation checked verbatim against the opinion (`build_ai_briefs.py --import` rejects failures).

## Accuracy standards

- Match strictly and verify with spot-checks of real samples before shipping a matcher (podcast episodes to cases, videos to
  episodes, free copies to articles, citations to works). Look at false positives (personal names like "Amy Coney Barrett",
  place names, same-name cases decades apart) and fix the rule, not just the instance. Pair one-to-one when matching episodes
  to videos.
- Citation counts: a book review titled with the book's title inherits the book's citations in OpenAlex; book reviews carry no
  count (`rv`/`cx`, `scripts/review_cites.py`; refreshes must skip them). Don't strip real articles that merely share a title.
- Statistics must be internally consistent (e.g. vote-split probabilities must agree with each justice's probability; a 9-0
  result can't be likelier than the least likely justice's vote).
- Summaries shown on the site come from a named source and say which (supremecourt.gov holding, Oyez, U.S. Reports syllabus or
  headnote, the opinion's own "holding that ..." parenthetical, or a labelled AI brief).

## UI conventions the owner likes

Read `ops/DESIGN.md` before changing a page, a stylesheet or the site's own wording: typefaces, colours, layout, and the
stock looks and phrases to leave out. `node tests/style-rules.cjs` checks part of it.

- Header order: Articles, Supreme Court, Originalist's Corner, Books, Learning, then the ★ My list menu (Saved / Read / Notes)
  and the theme toggle. Every section reachable on phones. The Guide now lives inside Learning.
- Learning opens on a landing page with Guide, Course outlines and Flashcards buttons. Flashcards hold their own decks, settings
  and stats. Course outlines (never "syllabi") have covers, go one week at a time, embed videos without repeating one, and their
  primary-source links open the site's reader at the right section.
- PDF links open in the site's own PDF viewer in the reader's style, falling back to the source when the host blocks it. The
  side-by-side view keeps the original page and its scroll position.
- Article pages: PDF and free-copy links above the Summary / Citations tabs. Hide "View at ..." when the only link is a Google
  Scholar search.
- Compact views and segmented toggles in the existing style; case pages use tabs (Overview, Authorities, Parties & advocates,
  In the media, Predicted outcome for pending cases). No Cases/Justices toggle on the Supreme Court page.
- Videos: the site's own generated thumbnails, only for embedded YouTube videos; everything not embedded is a compact text link
  with show, date and where the discussion starts. No "Episodes of ..." attribution note.
- In the media aims for several sources for nearly every case: SCOTUSblog first, plus other reputable free sources, each link
  marked Paywall or Free; newspaper pages from Chronicling America across all eras.
- Authorities tab: the most relevant cases and statutes ranked by mentions in the opinion and argument, each with a short sourced
  summary (what the case held, what the statute covers); no raw quotation scraps.
- Explanations on hover/tap (e.g. what each model factor measures and which way it moves a justice). Justice pages show only the
  current vote model and one baseline.
- Filters that change results (e.g. "Unread only") are off by default.
- Charts: SVG text inherits the global icon rule (`svg { stroke: currentColor; fill: none }`), which made axis labels look
  bold and smudged (citation network, Dec 2026). `svg text { stroke: none; fill: currentColor }` is now global; a halo label
  sets its own stroke with a class. New charts: explicit fill (ink-2 or darker), at least 11px, draw each label once and clear
  before redraw, thin or rotate crowded ticks, check light and dark at phone width with a zoomed screenshot. Tooltips use
  `window.LexPlaceTip` (app-stats.js) or sit beside the pointer, flipping at viewport edges, never under it.
- Every page shows a "Last updated" date; site blurbs state current counts (computed from data, not hard-coded) and what the
  Originalist's Corner is.
- The library reader: serif reading column, contents drawer, progress bar, text size, remembered place, highlights and a notes
  pane beside the text.

## AI case briefs (when asked to write more)

Queue order is fixed in `scripts/build_ai_briefs.py` (most cited, then most recent, then the rest). Process: `--fetch N`, then
background subagents on a light model, about five cases each, following `briefing.md` in this skill's folder; import each
finished batch with `--import <file>` (fix or drop any rejected quotation, never invent one), then `--publish` happens on import;
stamp, commit, push. Stop near the usage budget.

Do not use the local model for briefs: 182 of 269 checked local briefs had an error (Dec 2026), so that job is retired. Cases get "In the
Court's words" instead: `scripts/build_case_passages.py` copies the question, express holding, judgment and separate opinions word for word from
the opinion, with page numbers. `scripts/clean_ai_briefs.py` applies the hand fixes in `data/ai_brief_fixes.json` to the live briefs.

## Reporting to the owner

- Lead with what is now true; say what is live (pushed), what was verified in the preview, and what is not done or not verified.
- Plain language, short paragraphs and bullets, no file-path dumps; clickable links to sessions and files.
- Name failures and gaps honestly (counts of what matched and what didn't, and why). Don't predict or invent results from
  sessions or jobs still running.
- Status updates (asked for often) are a short dashboard: weekly usage against the 80% budget, what finished, what is running
  with counts and an estimated finish time from the measured rate, what is paused and when it resumes, and the roadmap phases
  not yet done.
- The owner often reads over Remote Control, where the next-step box may not show: put any question and its choices in the
  closing message itself.
