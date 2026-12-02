# Handoff notes (Nov 25–27, 2026; updated Dec 2, 2026)

Context for picking this work up on another computer. README.md covers how the site and build work; this file covers
what changed in this round of work, what is still running, and what does not travel with the repo. `ROADMAP.md` has
the Nov 29 requirements list, the usage-stewardship rules and a run-by-run progress log; the
`.claude/skills/lex-constitutio/SKILL.md` skill in the parent folder holds the owner's standing instructions.

## State on Dec 2, 2026 (end of the session that ran the Nov 29 roadmap)

**Done:** ROADMAP phases 1–7, except as listed below:
- CORE harvest: 25,103 articles looked up, 8,396 texts.
- Full texts read for citations: about 17,600, about 13,300 of them from Wayback copies of Digital Commons PDFs.
- Local-model fixes for OCR-garbled citations: all 3,727 articles. Final build `a4f7dfe` has 390k article→case links.
- Article and case Citations tabs; 1,847 Court-cited articles added.
- Tags and "what it argues" for 8,224 of 8,400 CORE texts.
- Books: about 24k candidates sorted, verified and pruned.
- Course outlines; Learning redesign; Guide moved into Learning.
- In-site PDF viewer; side-by-side scroll fix; R2 mirror of 424 opinions.
- Early primary sources in the Corner and outlines.
- New news fetchers; daily media and Supreme Court tasks.
- NYU vol. 73 dates fixed.

**Still running in the background on the owner's PC** (restarted by `scripts/local_llm_worker.ps1`, which skips
finished jobs and anything paused by a flag file):
- `local_llm_briefs.py --generate 5000`: AI case briefs on the local model into the review store
  `data/raw/aibriefs/local_briefs.json`. 649 of 5,000 done at 5:40 PM Dec 2. It ran about 55 an hour in the first
  hour after resuming, but its last 150 briefs averaged 112 s each (about 32 an hour). **Projected finish: between Dec 6
  (current pace holds) and Dec 8 (longer modern opinions slow it).** When it finishes, run
  `local_llm_briefs.py --export <file>`, then `build_ai_briefs.py --import <file>`. The import checks every quotation
  verbatim; fix or drop any it rejects. Then stamp, fix_text, commit and push. Nothing from the local store is live
  until it is imported.
- `courtlistener_daily.py`: 1,339 cases left to look up. The token allows about 125 requests a day, so it hits HTTP 429
  and the next worker run restarts it from cache. About 11 more days, to mid-December.
- `core_cites.py --loop`: idle. It polls for new CORE texts and has found none since the harvest finished.

**Scheduled tasks on the owner's PC** (Claude app, `~/.claude/scheduled-tasks/`):
- `lex-roadmap-runner`: Sonnet, every 4 hours at :10. It checks usage and jobs, restarts dead ones, rebuilds and
  pushes, and writes "ALL PHASES DONE" in ROADMAP when phase 8 is complete.
- `lex-daily-media`: Sonnet, 8 AM. It only starts `scripts/media_daily.ps1`, which runs detached.
- `lex-scotus-refresh`: Haiku, weekdays 10:20 AM and 4:20 PM ET.
- The daily media task owns the news APIs' daily quotas. Nothing else may run `media_fetch.py` or `media_daily.ps1`.
- Disable these on this PC before running the same jobs from another computer.

**Not done (pick up from here):**
- Phase 8 final catch-up once briefs finish: rebuild everything, stamp, fix_text, push, update this file.
- Phase 4: more free copies, especially for the Court-cited articles. The CORE repository-URL route gave 24
  candidates and 0 linked, because repositories rarely expose a usable URL.
- Phase 5 for cases: only articles have local-model tags and summaries so far.
- Open ideas below. The owner chose not to start them yet on Dec 2.
- WSJ news coverage. Google's Custom Search JSON API is closed to new customers, WSJ's Wayback listing times out, and
  SCOTUSblog's API is behind Cloudflare. Only 5 SCOTUSblog links came from Wayback.
- Bingham's speech among the early sources is the roughest transcription. Jefferson's 29 questions were not found free.

**Local model setup** (owner's PC):
- Ollama (`%LOCALAPPDATA%\Programs\Ollama`) with `qwen3:8b`; `qwen3:4b` is also pulled. The GPU is a GTX 1660 Ti
  (6 GB), with 32 GB RAM.
- Every request uses `num_ctx` 8192 and a 3600 s timeout, and a timeout is never recorded as a skip.
- One model at a time: jobs share about 130–140 requests an hour.
- Pause a job with its flag file: `data/raw/aibriefs/PAUSED` or `data/raw/fulltext/PAUSED_CITES`.
- Python is 3.12 at `%LOCALAPPDATA%\Programs\Python\Python312`; it is not on PATH.

## Set up on a new computer

1. `git pull`. Everything finished is on `main`.
2. **Recreate `.keys.env`** in the repo root. It is gitignored, so it is not in the repo. Each line is `NAME=value`,
   with no quotes. `scripts/local_keys.py` loads it, and every script that needs a key imports that module. Keys in use:
   `YT_API_KEY`, `NYT_API_KEY`, `GUARDIAN_API_KEY`, `COURTLISTENER_TOKEN`, `DATA_GOV_KEY` (GovInfo + Congress.gov) and
   `OPENALEX_KEY`. Optional and still blank: `S2_API_KEY`, `PODCASTINDEX_KEY`/`PODCASTINDEX_SECRET`,
   `GOOGLE_BOOKS_KEY` and `ANTHROPIC_API_KEY` (AI case briefs). Added Nov 29–30:
   - `CORE_API_KEY`, which expires about Dec 29, 2026. CORE text is used only for extraction; the site links repository
     copies, never core.ac.uk.
   - `NEWSAPI_KEY` (dev-only plan, unused), `GNEWS_KEY`, `NEWSDATA_KEY` and `EVENTREGISTRY_KEY`.
   - `GOOGLE_CSE_ID`. The CSE key doesn't work because the API is closed to new customers.

   The file on the owner's PC has notes for each key.
3. **`data/raw/` is gitignored** (hundreds of MB of caches), so a new machine starts without them. The scripts refetch
   what they need, but some rebuilds expect caches:
   - `data/raw/cap/scotus_compact.json` (CAP citation graph): needed by `build_case_impact.py`, `build_precedents.py`
     and `build_crosslinks.py`. Refetch with `cap_fetch.py`.
   - `data/raw/corner`: needed by `build_corner.pl`. Don't rerun that script without it, or the Corner empties. After
     any rerun, run `corner_curated.py`.
   - Media caches (`data/raw/media/`): `build_media.py` now merges the previous build's entries, so a missing cache
     loses nothing.
   - Copy `data/raw/` across if you can.
4. Python: `build_models.py` needs scikit-learn < 1.8 (1.7.2) to reproduce the model numbers.
5. Local preview: `powershell -File scripts/serve.ps1 -Port 8090`.

## Rules that still apply

- **Never run `open_copies.py`.** It wipes and rebuilds every free-copy (`oa`) link.
- After rebuilding data, run `sh scripts/stamp.sh`, then **`python scripts/fix_text.py` last**.
- Free-copy matches must agree on journal, volume and first page and/or title, with year ±1, on an institutional or
  official host. No SSRN. Only link Internet Archive items that are openly readable (not borrow-only).
- Data files are single-line `window.X = {json};`. Write them so they round-trip byte-identical.
- In `docs/app.js`, write string escapes with Python, not an editor. A literal newline inside `split('\n')` once broke
  the whole site. There is no Node on this machine to syntax-check, so check in the browser.

## What changed

**Free copies of articles** (`articles.js` `oa`/`oav`)
- Open copies went from 1,247 to 4,561. 3,774 of 25,203 non-review articles still have no free route.
- Scripts: `archive_copies.py`, `repo_copies.py` (84 OAI repositories), `modern_copies.py`, `pd_copies.py`,
  `more_copies.py` (journal-site PDFs, Unpaywall, Internet Archive `sim_` scans, Wayback, HathiFiles + Extracted Features).
- Remaining gaps: mostly Harvard, Columbia and Virginia from 1931–89, which are in copyright and only on HeinOnline or
  JSTOR. HathiTrust has no full-view volumes for Columbia, Virginia, Yale, California or Penn from 1923 on, nor any of
  these journals for 1931–63. The HathiTrust Data API is retired; use HathiFiles and Extracted Features 2.0 instead.

**Article metadata**
- Citation counts: 13.5k → 19.8k (OpenAlex).
- Abstracts: 3,215 cut-off abstracts replaced with the full text, plus more from Crossref (`abstracts_fetch.py`, `fill_meta.py`).
- Volumes: 1,473 added. Topics: 537 reclassified out of "general".
- Authors: almost none findable, because the articles missing one are unsigned student notes.

**Cases**
- Summaries: cases with no summary went from 2,191 to about 309 (`case_summaries.py`: CAP headnotes, LOC syllabi,
  Wikipedia leads, CourtListener, GovInfo syllabi).
- Opinion PDFs: every decided case has one. Transcripts: 10 missing.
- Impact scores: 28,055 of 29,115 cases (`build_case_impact.py`; CAP PageRank, plus CourtListener counts after 2019).
- Precedents panel (`build_precedents.py`, `docs/data/prec*`): from the citation graph, ranked by relevance to the case.
  It shows precedents relied on, later citing decisions, related decisions (citation coupling) and overruled flags.
- Article ↔ case links (`build_crosslinks.py`, `docs/data/xl/`): two-way, including 987 articles cited by the Court.
- Authorities tab: 1,697 cases (`build_authorities.py`, `osg_briefs_fetch.py`).
- In the media: news from the Guardian and NYT (strict matching) and more YouTube videos (`media_fetch.py`, `build_media.py`).
- Cornell LII links: by docket from 2000 on, by U.S. Reports cite before that.

**Vote prediction** (`build_models.py`, `build_arguments.py`, `model_directions.py`)
- A boosted trees + random forest average per justice.
- New predictors: oral-argument interruptions and first/last question by side, and Martin-Quinn scores.
- 2022–25 holdout: winning side 73.0% (always reverse 66.4%), votes 72.0%.
- Each case page shows the chance of the winning side and the likeliest split separately. The justices' probabilities
  are the margins of the joint split distribution (`check_splits()`).
- Research notes are in `model-research.md` in the old machine's session notes folder; not in the repo.

**Other sections**
- Annotated Constitution: panels for all 134 units, plus more cases, founding material and statutes per clause
  (`clauses.py`, `build_constitution.py`, `clause_extras.py`).
- Statutes: GovInfo text links, and legislative histories from Congress.gov for 125+ of 140 (`build_statutes.py`).
- Library: Farrand I–II, Elliot, Kent, Annals, 14 Gutenberg works, and Wilson's *Lectures on Law* (1804 ed.)
  (`library_books.py`).
- Originalist's Corner: curated passages for the thin topics (`corner_curated.py` + `.json`).
- Dictionaries: six sources, plus the word inspector (`build_dictionaries.py`).
- Guide: more lectures, landmark cases and books per topic (`guide_cases.py`, `guide_extra_lectures.json`).
- Books: publisher, note, reviews and citations (`books_enrich.py`, `books_notes.tsv`).
- Justices: FJC education, career and confirmation facts (`justices_facts.py`).
- Justice charts: fixed outlined labels and the collapsed hover box (`styles-stats.css`).

## In progress / not committed when this was written (Nov 27; both items below were finished or picked up by Dec 2, see the top)

- **"Works cited" lists from article footnotes.** The code is committed: `scripts/fulltext_cites.py` and the
  `docs/app.js` sections. Article pages get "Works cited", "Cases cited" and "Cited by"; case pages get "Cited in law
  reviews". The sections stay hidden until the data files exist (`docs/data/ft-index.js`, `docs/data/ft/`), and none
  are committed yet.
  - Pilot (565 articles): about 55 of 55 hand-checked matches were correct. The citation pattern parses 95% of visible
    citations; the misses are OCR digit errors like "9o HARV. L. REV.".
  - Coverage limit: only about 5,100 of the 21,452 linked full texts can be downloaded by script. Digital Commons and
    HathiTrust answer scripts with a bot check, which is not bypassed.
  - The old machine's download cache was deleted on purpose, so the fetch starts from scratch. Run from the repo root;
    it needs `pdftotext` (poppler) and `curl`. Run `python scripts/fulltext_cites.py fetch` (resumable; caches in
    `data/raw/fulltext/`), then `python scripts/fulltext_cites.py check 20` (random results to hand-check), then
    `python scripts/fulltext_cites.py build`, then `sh scripts/stamp.sh` and `python scripts/fix_text.py`.
  - Known data bug: NYU Law Review vol. 73 articles are dated 2018 instead of 1998 in `articles.js`, so year-checked
    matching skips them. Fix the years.
- **CourtListener daily runner** (old machine, background). The token allows about 125 requests a day. It is filling
  citation counts after 2019, then summaries for the last ~309 cases. Resume with `python scripts/courtlistener.py`.
  It picks up from its cache.

## Machine-local things that don't move with the repo

- **Scheduled task "Lex Constitutio: daily media searches"** (Claude app, 8:00 AM daily). Since Dec 1 it starts
  `scripts/media_daily.ps1` detached; the script runs every `media_fetch.py` source, `build_media.py`, stamp and
  fix_text, commits only the media files and pushes. It logs to `data/raw/media/daily.log`. Run it on only one machine.
- **Roadmap runner** (`lex-roadmap-runner`) and the local-model jobs: see "State on Dec 2" at the top.
- **Scheduled task "Lex Constitutio: Supreme Court refresh"** (Claude app, Haiku, weekdays 10:20 AM and 4:20 PM ET,
  after 10 a.m. opinion releases and after the Court posts same-day argument audio). It runs only
  `python scripts/scotus_daily.py`, which refreshes the docket (docket.sh + build_docket.pl), marks a case argued once
  its mp3 is on the Court's argument-audio list (the case page plays it), adds newly decided cases and slip-opinion
  PDFs to `scotus.js` without rebuilding it, then stamps, runs fix_text, and commits and pushes only the files it changed.
- Claude sub-sessions and their notes (gap audit, model research, free-copy reports) are in the old machine's
  `%APPDATA%\Claude\side-session-notes\`.

## Open ideas

- Restyle the line charts' year tooltips (they still use the browser's native tooltip).
- Show the official U.S. Reports syllabus alongside the Oyez summary on the 267 cases that have both.
- Add the other works printed in Wilson's vol. III (1774 Considerations, the 1787 speech, the 1791 grand-jury charge).
- ~~An Anthropic key would allow AI briefs~~: the local model now writes them (see the top).
- Ask Columbia, Virginia and Stanford to post back-issue PDFs. That is the main remaining route to free copies from 1964–2009.
