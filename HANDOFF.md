# Handoff

## Dec 21, 2026 · Duet PC steps run (Claude, on the PC)

Done and pushed:
- State courts (#50, #61, #64 squash-merged as code): nine state supreme courts built in one pass over the CourtListener
  dumps (`build_state_cases.py --all il,ma,nh,vt,nj,va,ga,sc,de`), 37,483 constitutional decisions. Opinions on
  `r2:opinions/state/op/`, citing lists on `r2:opinions/state/cite/` (`r2_opinions_sync.py state-cite`, gitignored);
  decade indexes in `docs/data/state-court-index/`. Fixed after hand checks: federal "art. I, § 8" read as the state's;
  CourtListener's duplicate records of one decision (about 10,300) merged. Illinois Constitution text re-checked against
  ilga.gov (all pages same); `il-cites.js` built.
- #54 U.S. Code search: index on R2, merged, data branch deleted. #44 Federal Register on R2, data branch deleted, eCFR
  status from the real CFR date (11 parts pending: `ecfr_refresh.py --update --publish` not run).
- #58 statute history pilot on R2 (data branch deleted); the full Code run is not started.
- #45 slip opinions rebuilt (409) and uploaded; coverage 14,001 of 29,116; opinion search index rebuilt and uploaded.
- #38 circuit citator rescanned (106,238 opinions) and rebuilt; #40 split signals with shards. Rule fixes: "X, disapproved
  of ..." is not subsequent history; a hypothetical ("one could argue") is never a side's test. Backtest AUC 0.51: the
  likelihood score does not predict which splits the Court takes.
- #43 oral argument: 1,516 transcripts fetched, turn texts on `r2:opinions/argtext/`, TEXT_BASE set; counts rebuilt from
  the layout text (word counts moved 1-2%).
- #62 CFR links with the circuits: citing lists (9.3 MB) moved to `r2:opinions/cfr/cites/` (`build_cfr_links.py
  --upload`; the statutes bucket has no CORS rule, so fetch() can't read it). #63 `build_revisions.py --all` added to
  `run_scheduled.ps1 scotus`.
- Found and fixed: a rebase left half-done on Dec 19 had the checkout on a detached HEAD, so the daily circuit and media
  jobs committed there and nothing was pushed for two days. Its autostash is kept as a stash entry.

Journals (#42/#60): harvested the 16 own-site journals; Wayne, NYU JLPP and Kansas JLPP gave 0 pages, Federal Courts
L. Rev. 0 articles. `merge_new.py` added what is checked so far; 345 articles wait for the local-model relevance check
(`local_llm_relevance.py`, log `data/raw/lrc/relevance_wave2.log`); when it finishes, run `merge_new.py`,
`build_crosslinks.py`, `fulltext_cites.py build`, `site_stats.py`, `build_seo.py`, stamp, fix_text, commit, and delete
`duet/journals-wave2-data`. 671 new articles have no citation count yet (`cite_lookup.py`).

## Dec 21, 2026 · Duet round 3 merged (Claude)

Merged: #71 docket calendar-name fix, #72 50-state administrative code inventory, #73 argument maps (Heller, Lopez,
Jones, Grutter), #75 clause crosswalk, #77 splits tied to clauses and doctrines, #79 statutory splits on U.S. Code pages,
#81 clause hubs, #76 doctrines on case pages, #78 oral argument figures on justice pages, #80 learning pages linked to
doctrine pages, #82 historical laws on doctrine and case pages, #84 circuit Supreme Court likelihood score and watchlist
(#/circuits/watchlist; also adds a --score step to the circuit refresh workflow). One conflict fixed in
styles-circuits.css. Tests pass except `test_revisions.py::test_edits` (needs a PC-only cache). Checked in Chromium at
1280 and 390 px, light and dark: no script errors; `?c=am4` opens the Fourth Amendment.

Held: #74 GAO agency decisions (upload duet/agency-decisions-data to R2 first) and #83 CFR annual editions 1996-2016
(upload the 501 MB duet/cfr-annual-editions-data to R2 first). Open for the owner: the 20 clause-mapping judgment calls
listed in PR #75 (PLANS/duet-clause-xwalk.md). Optional PC step for #84: unpack text.jsonl.gz from
duet/circuit-cert-score-data for future refits.

## Dec 20, 2026 · Texas and California

Added 636 Texas civil entries and 81 appellate entries from the Texas Judicial Branch, plus 12 California AG opinions. The reader now has 2,718 rule entries across seven states and 22 opinions (20 California, two Ohio). Counts include labeled repeal and abolition entries.

Headless Chrome at 1280 px in light mode and 390 px in dark mode displayed Texas civil rules 195a and 510.6, Texas appellate rules 20 and 68, California opinion 99-1103 and Minnesota Civil Rule 1. Checked source and find controls, a case link and horizontal fit. Six targeted Python tests passed. Individual California code destinations still need verification.

Next Codex work is additional states with confirmed reuse. See PLANS/rules-a.md, PLANS/rules-z.md and PLANS/ag.md. Texas criminal procedure is a separate code.

## Dec 19, 2026 · Duet round 2 merged (Claude)

Merged: #53 historical analogues (#/analogues), #55 How the test changed for nine more doctrines (all 122 quotes checked,
which also clears #48's 18), #56 scholarship map (#/scholarship), #58 statute and legislative history (code only: the
tabs appear for a section once its data is on R2), #59 justice profiles, #60 journals wave 2 (code plus the 768
articles from `duet/journals-wave2-data`; site_stats rerun: 42,484 articles, 91 journals), #62 CFR history, versions and
links, #63 slip-opinion vs print revisions (99 cases). Conflicts fixed in app.js (nav keys) and styles-code.css.
Tests pass, except `test_revisions.py::test_edits`, which needs `data/raw/op_vocab.json` (PC only). Checked in Chromium
at 1280 and 390 px, light and dark: no script errors.

Held: #54 U.S. Code text search (merge only after its 38 MB index is on R2); #61 eight more state courts and #64
Illinois Constitution (both stacked on #50).

Left for the PC:
- #54 `git archive origin/duet/usc-search-data data/raw/usctext | tar -x`, `build_usc_search.py --upload`, check,
  merge, delete the data branch.
- #58 copy `duet/statute-history-data`'s data/ and docs/ (gitignored), `build_usc_history.py --upload`,
  `build_leg_history.py --upload`, then the statutes sync; the full Code run later.
- #60 relevance check of 160 articles, harvest of 12 own-site journals, then `build_crosslinks.py`,
  `fulltext_cites.py build`, `build_seo.py`, stamp, fix_text; delete `duet/journals-wave2-data`.
- #62 optional `build_cfr_links.py --cases --circuits`.
- #63 add `build_revisions.py --all` to the daily jobs after `scotus_daily.py`.
- #61 and #64 after #50: each PR lists its state builds and the ilga.gov re-check.

## Dec 19, 2026 · Duet storyboard PRs merged (Claude)

Fourteen of Claude Duet's storyboard PRs (#36–#49) and the review doc (#51, `PLANS/duet-storyboard-review.md`) are merged
into main. Each stream's notes are in `PLANS/duet-<stream>.md`. All their node and pytest tests pass. Checked in Chromium
at 1280 px and 390 px, light and dark: My list (Projects tab), Following, Length and citations, Oral argument Term page,
Federal Register, Second Amendment (How the test changed), Overruled, a split page (review signals, quoted tests, follow
box), the Annotated Constitution's Drafting history, an article's Cites / Cited by, Lochner (gray Repudiated flag) and
Dobbs. No script errors; the only 404s were R2-served files and the argument text not uploaded yet.

Fixes made while merging: the Following page's empty state and notes now sit in the page column (they ran edge to edge);
`scotus_daily.py` commits `docs/data/follow` with the feeds; two README conflicts.

Not merged: **#50** (Illinois state-court pilot). Its first commit holds the old static.case.law data, so it must be
squash-merged after the PC builds the real data from CourtListener bulk files.

Left for the PC (details in the review doc):
- #38 rescan the circuit citator; #40 run `build_split_signals.py` with the shards; #48 run
  `build_doctrine_evolution.py` to check the other 18 quotes.
- #42 `journal_gap.py` for GWU, Temple, Wayne and Alabama, and the relevance check on 901 waiting articles.
- #43 build the argument turn texts and upload about 101 MB to R2, then set `TEXT_BASE` in `docs/app-argument.js`
  (until then the Transcript tab shows counts only).
- #44 upload the Federal Register files (`duet/admin-law-data` or `build_fedreg.py`) to r2:statutes/fedreg/, then delete
  that branch; re-run `ecfr_refresh.py` with the real CFR text date.
- #45 `build_opinions_slip.py --fetch`, `--build --force`, `build_opinions_r2.py --upload`. Never `--all`/`--fetch` on
  build_opinions_r2.py (Caselaw Access Project download skipped: robots.txt).
- #50 delete `duet/state-cases-data`, `build_state_cases.py --all il`, `--sample il 60`, `r2_opinions_sync.py state`,
  commit, squash-merge.
- #41 GoatCounter stays off until the owner sets GOATCOUNTER_CODE.

## Dec 18, 2026 · Minnesota import

Minnesota’s 235 rules are built into the state reader. The four official Revisor PDFs passed checksum and count checks. The reader now includes 2,001 rule entries across seven states. Minnesota adds 87 civil, 37 criminal, 47 civil appellate and 64 evidence entries. Each links to the source PDF page. The four Python tests passed. Browser review of Minnesota remains open.


## Dec 18, 2026 · Codex work reviewed and live (Claude)

Codex's two commits reached main at 11:23 PM ET. Claude reviewed and finished them the same night:
- CFR reader text moved to R2 (PC session, Dec 18): `scripts/publish_cfr_r2.py` turns the `codex/cfr-data` parts
  (commit `4421a9c1`) into r2:statutes/cfr/ script files (no CORS needed): eCFR chapter and part headings, a section list
  per part, pages of about 120 KB split between sections, so 26 CFR Part 1 loads one page (339 in all), not 11.7 MB.
  The reader (`docs/app-cfr.js`, still at #/code/cfr) adds "go to a citation" (40 CFR 52.21), section links (?s=52.21),
  and links from authority notes to the U.S. Code and other CFR parts. Checked 1 CFR 304, 26 CFR 1 § 1.1001-1, 40 CFR 52.21,
  48 CFR 1 (FAR headings carry no §) at desktop and phone width. tests/cfr.cjs tested the old GitHub loader and was removed.
- State rules and AG opinions reader checked at both widths with the real imports (6 states of rules, CA and OH opinions).
  Rule and opinion pages now count as documents in My list → Recently viewed.
- Fetcher scripts added to README. Still open (Codex): more states.

## Dec 18, 2026 · Codex pause note (superseded by the entry above)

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

## Earlier Dec 18 checkpoint · Codex assignments before online sourcing

Four items are ready for review. Try F in a library chapter, opinion or statute, ? for keyboard shortcuts,
My list → Recently viewed, and [CSL-JSON and bulk exports](PLANS/exports.md). Recent documents share the
trail’s pause setting and retention limit. Clearing them leaves other trail entries intact.

Three items need sources. The [CFR reader](PLANS/cfr.md) lists titles and links to eCFR. No bulk XML was
available locally. The [state rules and AG opinion reader](PLANS/state-materials.md) stays hidden until
reviewed batches exist. State-specific acquisition, source and reuse review, real-data checks and publication
remain open. The owner limited this pass to files in this repository.

Headless Chrome tested a local book, the history controls and CFR title navigation, plus fixture-based reader
and keyboard checks at 1200 and 360 px. Export checks used sample records. Review the files in a citation
manager before treating compatibility as verified.

## Dec 15, 2026: the owner is away from the PC for a few weeks (from Dec 16)

- **Working away from the PC (cloud sessions):** everything that used to live only on the PC is now in `ops/` (see
  `ops/README.md`): the owner's to-do list `ops/Storyboard.txt` (now the copy to edit), the standing rules
  `ops/skill/SKILL.md`, Claude's project memory `ops/memory/`, the research-features roadmap. Read `ops/skill/SKILL.md`
  first. `data/raw/` (job caches and review stores) exists only on the PC.
- **The PC stays on and runs by itself** (Windows Task Scheduler, no Claude usage, no permission prompts):
  - Local job watchdog, every 30 min and at sign-in: `scripts/local_llm_worker.ps1`. Local-model chain: article abstracts
    (about 8,400 in the queue on Dec 15), then article subject tags, then AI case briefs (about 19,800 cases left; the old
    5,000-per-run cap is gone). Finished article jobs rerun when `docs/data/articles.js` changes, so new journals get
    abstracts and tags before more briefs. Briefs go to the review store only: nothing is published unreviewed.
  - Daily media 7:00 AM and the Supreme Court refresh weekdays 10:20 AM / 4:20 PM: `scripts/run_scheduled.ps1`. The Claude
    app tasks `lex-daily-media` and `lex-scotus-refresh` were switched off (they stalled on permission prompts).
  - Still paused on purpose: doctrine stance sorting (quality too low), local-model citation parsing (low yield).
  - Windows Update restarts: "sign in after update" is on, so the tasks resume. A power cut or freeze needs a manual sign-in.
- Publishing AI abstracts (`local_llm_abstracts.py --publish`) and tags still needs a session's spot-check; the jobs only fill
  the review stores.

## Dec 16, 2026: good-law status for circuit decisions

- Court of appeals case pages show a KeyCite-style status (red reversed/vacated/overruled/abrogated, striped red in part or on
  other grounds, orange superseded/disapproved, green affirmed, gray no negative history) with the later decision's own words,
  a "Cited by" tab, and flags beside circuit links in lists. Built by `scripts/build_circuit_citator.py` from every circuit
  opinion on the R2 mirror; data in `docs/data/ccit/` and `ccit-flags.js`. Sources: Supreme Court review records, subsequent-history
  notes written into later citations, and the same court saying it overrules a decision. Sentence-level "questioned/limited"
  signals are withheld until the local model confirms them (`scripts/local_llm_ccit.py`, launcher item 29).
- PC: launcher item 28 does the first full read (no GPU), then `circuit_daily.ps1` refreshes it on Mondays.

## Earlier handoff (Dec 7, 2026)

This is where to pick the work up in a new chat. Read it first. Other files to know about:

- `README.md`: how the site and build work, and every script.
- `ROADMAP.md`: requirements, the usage-stewardship rules and the run log.
- `DECISIONS.md`: the owner's answers so far.
- `PLANS/*.md`: one plan per major project.
- The skill `../.claude/skills/lex-constitutio/SKILL.md`: the owner's standing instructions. The workspace `CLAUDE.md` loads it.
- `ops/Storyboard.txt`: the owner's to-do list (moved into the repo Dec 15; `../Storyboard.txt` points to it).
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
- Finished Dec 9: 29,111 cases read, 3,917 with 2+ verified tags are live (final publish Dec 9).

**Free copies**
- 336 Court-cited articles gained a free link on Dec 4.
- 3 more OpenAlex matches were applied on Dec 6; a 4th was a different review of the same book and was dropped. The rest have no known free route.

**Research assistant** (`#/ask`)
- Phases 1–2 are done: grounded search over the site's sources, quoted answers, overruled warnings and matching by meaning.
- 45 of 50 test questions find a relevant source.
- Phase 3 is on hold by the owner's choice (`PLANS/research-assistant.md`).

**Circuit courts** (phases 1–2 of `PLANS/circuit-courts.md`)
- All 101,829 published circuit decisions since 2010 (Dec 7), with a "Constitutional only" filter. The constitutional flag is about 95% precise.
- Opinions are mirrored on R2. Argument audio is on 3,101 decisions.
- There are per-court pages and linked judges.
- A daily refresh pulls from 9 circuits' RSS feeds.
- Supreme Court case pages list the circuit decisions that cite them.
- Supreme Court case pages show the "Decision below" (the circuit decision the Court reviewed, with the disposition), from `scotus_lower.py` (`PLANS/scotus-lower-courts.md`). 535 were live at 8:40 AM Dec 7; the import of the missing decisions was still running then and adds the rest of the ~5,000 built links when it publishes.

**Course outlines**
- Dec 7: hand-picked YouTube videos for 23 of the 25 weeks that had none (`scripts/syllabi_videos.txt`). Still empty: fedcourts week 2 (the search found nothing) and eqprot week 8 (nothing fit). See `PLANS/outline-review.md`.

**Circuit splits (phase 3, in progress)**
- PR 1 (merged Dec 7) added the phrase scan (`build_splits.py`) and the local-model check (`local_llm_splits.py`). Nothing on the site changes yet.
- The worker reruns the scan whenever the circuit index changes. The model check is queued behind the case tags (about Dec 9) and so far has only been tested with mock answers. The Splits page comes after that check.

**Smaller fixes**
- The citator labels a "followed" flag on a repudiated case as "Later treatment".
- Stats banners stack on phones.
- "No. None" is hidden.
- There is a chart rule in the skill.

## Running in the background on the owner's PC

`scripts/local_llm_worker.ps1` (re)starts the jobs. It skips finished jobs and anything paused by a flag file. The runner calls it every 4 hours.

| Job | State on Dec 9, 4:45 PM | ETA |
|---|---|---|
| `enrich_case_tags.py` (local model) | finished: 29,111 read, 3,917 published | done |
| `local_llm_splits.py` (local model, shares the GPU with `doctrine_stances.py`) | 70 of 5,661 flagged decisions read (restarted 4:38 PM; about 200/hour in the first minutes, rough) | about Thu Dec 10 to Fri Dec 11 |
| `core_cites.py --loop` | idle; polls for new CORE texts | — |
| `courtlistener_daily.py` (started by the worker each runner pass; stops at the rate limit) | about 1,300 cases left, about 125/day (429s are normal) | mid-December |
| Daily media backlog (`media_daily.ps1`, 8 AM) | NYT about 8,000 left at 450/day; Chronicling America about 2,200 left; 1,862 OpenAlex author records left | NYT about Dec 22, Chronicling America about Dec 8–9, authors in a few days |
| Article abstracts | finished: 4,361 processed, 2,282 passed | done |

**Paused flags**
- `data/raw/aibriefs/PAUSED`: the AI briefs.
  - Owner, Dec 14: keep brief writing running (flag removed). New briefs go only to the review store, not the site. The Claude review stopped at 269 of 601 (usage); the 332 unreviewed briefs are off the site.
  - About 1 in 10 may state the wrong holding.
  - Option when the owner wants it: a Sonnet review, about 4–6% of a week.
- `data/raw/abstracts/PAUSED` and `data/raw/enrich/CASE_TAGS_PAUSED`: these exist only when a job is paused. Check before assuming either one is running.

## Scheduled tasks (Claude app, `~/.claude/scheduled-tasks/`)

**Recurring**
- `lex-roadmap-runner`: retired Dec 10 (owner): the roadmap is finished. Its one remaining job, restarting dead local jobs,
  moved to the Windows Task Scheduler task "Lex Constitutio local job watchdog": every 2 hours it runs
  `scripts/local_llm_worker.ps1` (no Claude usage; log in `data/raw/local_jobs_watchdog.log`). Publishing results stays with
  the session that owns each job.
- `lex-daily-media`: 8 AM. It starts `media_daily.ps1` detached. This task owns the news APIs' daily quotas.
- `lex-scotus-refresh`: weekdays 10:20 AM and 4:20 PM ET.

**One-time**
- None pending. `lex-outline-videos-review` (Dec 7, 4:30 AM) stopped before finishing, and the course-outline session did the review by hand instead. `lex-circuit-courts-resume` ran at 8:30 AM Dec 7.
- One-time tasks get no saved permission mode, so they can stall at a permission prompt. Give any new one a mode.

## Usage

- **Weekly usage:** the week reset on Dec 7, 05:00 UTC (2% used at 7:30 AM). The next reset is Dec 14, 05:00 UTC.
- **Budget:** the standing rule is 80% a week; the owner allowed 85% for storyboard work.
- **YouTube API:** 10,000 units a day, 100 per search.
  - The daily media job uses about 95 searches a day, so there is very little room for anything else.
  - `outline_videos.py` runs in the gap between the quota reset (3 AM Eastern) and 8 AM.

## Next steps, in order

1. **Circuit courts phase 3:** the split scripts are merged (PR 1); next comes the model check after the tags, then the Splits page. A separate thread owns this. Phase 4 is a likelihood score, a watchlist and older years. The handoff is in `PLANS/circuit-courts.md`.
   - Delete the 55 GB bulk dump only after the final rebuild is confirmed.
   - Dec 7: the Supreme Court decision-below import (`PLANS/scotus-lower-courts.md`) is finished and no longer needs the dump; check the circuit splits work before deleting it.
2. **Done Dec 9: case tags finished** (3,917 cases live); final publish, stamp, fix_text, pushed.
   - The worker moved on to the splits check (running). Brief writing resumed Dec 14 at the owner's word (review store only).
3. **Free copies:** done Dec 6 (3 applied, 1 dropped). Never run `open_copies.py`.
4. **Done Dec 9: phase 8 catch-up.** Rebuilt case tags, AI abstracts (2,282), enrichment (8,210 articles), full-text citations (390,138 article->case links, unchanged) and site stats; stamped, fix_text, pushed. Still to come from outside data: the last 50 book lookups (then `books_citers.py`) and any new CORE texts.
5. **On hold until the owner says go:**
   - research assistant phase 3;
   - prediction-model text features (`PLANS/prediction-text-features.md`);
   - the Sonnet review of the briefs.

## Decisions the owner still has to make

- Which AI abstracts and case tags to review on the site: spot-check as reported in chat. Nothing is blocked on this.
- Whether to review the AI briefs (the Sonnet option above) or leave them.
- The go-ahead for circuit phase 4 (likelihood score, watchlist, older years) once phase 3 is live.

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

## Dec 14 2026: AI brief review stopped; research assistant phase 3 on a branch
- **AI briefs:** Sonnet reviewed 269 of the 601 live local-model briefs against the opinions (`scripts/review_ai_briefs.py`, batches and verdicts in `data/raw/aibriefs/review/`): 87 fine, 172 corrected (fixes re-checked for verbatim quotes and the SCDB outcome), 10 held off the site for a wrong holding. Reviewed briefs say so in their AI notice. The owner stopped the review (too much usage: about 10% of the week). The 332 unreviewed ones were taken off the site the same day (owner); they are marked `hold` in the store. Brief writing had restarted Dec 11 because `data/raw/aibriefs/PAUSED` was missing; the flag is back and the job was stopped.
- **Research assistant:** Codex's passage checks are live; quote lines no longer print "No exact match" under summaries. Phase 3 (optional in-browser AI summary, WebLLM + Qwen2.5 1.5B, checker drops unsupported sentences, hidden on phones) is on branch `ask-summary`, not merged. Owner allowed the test download; a real run on 4 questions was not good enough to ship: the 1.5B model repeats itself and some summaries that pass the checker are wrong (it said a warrant isn't needed for a phone search; it said the Judiciary Act authorized Marbury's mandamus). A lexical checker can't catch a wrong claim built from the source's own words. Waiting for the owner's call (keep off, try a larger model, or a hosted model).
- **Checkout note:** the main checkout's `main` had diverged from origin (an unpushed local commit "Circuit courts: daily refresh from the courts' opinion feeds", and uncommitted work Codex has since pushed). Left untouched; my commits went through a worktree at `../lc-wt`.
