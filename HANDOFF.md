# Handoff

Where the work stands. Older entries are in this file's git history; what is left to do is in `ops/Storyboard.txt`.

## Dec 21, 2026, evening · Codex, Antigravity and Duet work merged (Claude, second PC)

On main now:
- #140 Antigravity's 337 free copies, and the garbled-text repairs. New library excerpts from Cooley, Pomeroy and the
  Reconstruction debates (parts 7-13) were left out: their scans' text is too garbled to publish.
- Antigravity items 11, 15, 20, 23 and 25-28: Reconstruction drafting history, proposed amendments and the ratification record,
  clauses Congress cites, outside commentary links, state counterparts in 1791 and 1868, topic search, appeals decisions
  on doctrine pages, doctrines on statute pages. Changed in review: stricter state-counterpart rules, nickname
  searches matched by citation, one row per appeals opinion, phone widths.
- Codex: Wyoming evidence rules, 31 California AG opinions, 29 recent OLC postings, more decisions below, and the
  marijuana survey review (not published: it waits for the PC quote check).
- Duet #141-#145: acts of Congress, state session laws (35 state codes), the 29 U.S.C. 701-718 outline fix and the shorter storyboard.

**The Acts of Congress pages are hidden on the live site** until their data is on the statutes mirror. On the main PC:
1. `python scripts/build_uscode.py`, then its usual upload; check `#/code/29/701`.
2. `python scripts/build_acts.py --strict`, then `--upload`.
3. `python scripts/build_state_acts.py --check`, then `--upload`.
4. `python scripts/state_session_laws.py --check`, then `--upload`, then `python scripts/r2_statutes_sync.py data`.
5. In `docs/app.js` set `window.LEX_ACTS_OFF = false`, stamp, fix_text, push, and look at `#/acts`, `#/act/pl-92-318/title-ix`, `#/acts/states`, `#/state-laws/tx`.
The federal pages were checked at 1280 and 375 px with data built from the site's own Code text. The state acts and
session law pages were checked with Iowa only.

Local preview only: acts records load from `docs/data/usc/acts/` when `window.USC_ACTS_LOCAL` is set to that path.

## Dec 21, 2026 · State constitutions: citing decisions (Claude)

The nine constitutions with state court data (IL MA NH VT NJ VA GA SC DE) list the state high court's decisions on each
section: a "State court decisions" tab and a short list under the text, with the citing sentence
(`build_state_const_cites.py`, `docs/data/state-const/`, 11,237 decisions, 16,463 section citations). State case pages link
the provisions they name to those sections. Section numbers change meaning over time, so citations of older constitutions
and of articles renumbered since are left out (`FROM`, `CUTS`, `GRACE` in the script).

Open, needs the PC:
- South Carolina arts. VI and XVII in the reader (`sccons`) are wrong: the Tocqueville dataset files most of article VI under
  article XVII and gives several sections the text of local amendments. `tocqueville_adapter.py` now takes both articles
  from the legislature's own copy (`data/state-const/sc-1895.json`). To publish: `build_state_codes.py sc`, then
  `build_uscode.py --refresh-headings`, `build_usc_cites.py --add-states sc`, `check_code_release.py`,
  `r2_statutes_sync.py`; check `#/code/sccons/XVII-3` ("Divorces") and `VI-3` ("Dual office holding"). Then
  `build_state_const_cites.py --keys --build sc`, so article VI's decisions appear, and commit. The rebuild also drops
  "| PDF | Word" from article headings.
- Georgia provision tags on case pages: scanned "Par. Ill" had been read as ¶ I. Fixed in `build_state_cases.py` and in the
  published index (368 decisions); `flags.json` on the PC still has the old values until `--flag ga` runs again.

## Dec 21, 2026 · Duet PC steps run (Claude, on the PC)

Done and pushed:
- State courts (#50, #61, #64 squash-merged as code): nine state supreme courts built in one pass over the CourtListener
  dumps (`build_state_cases.py --all il,ma,nh,vt,nj,va,ga,sc,de`), 37,483 constitutional decisions. Opinions on
  `r2:opinions/state/op/`, citing lists on `r2:opinions/state/cite/` (`r2_opinions_sync.py state-cite`, gitignored);
  decade indexes in `docs/data/state-court-index/`. Fixed after hand checks: federal "art. I, § 8" read as the state's;
  CourtListener's duplicate records of one decision (about 10,300) merged. Illinois Constitution text re-checked against
  ilga.gov (all pages same).
- #54 U.S. Code search: index on R2, merged, data branch deleted. #44 Federal Register on R2, data branch deleted, eCFR
  status from the real CFR date (11 parts pending: `ecfr_refresh.py --update --publish` not run).
- #58 statute history pilot on R2 (data branch deleted); the full Code run is not started.
- #45 slip opinions rebuilt (409) and uploaded; coverage 14,001 of 29,116; opinion search index rebuilt and uploaded.
- #38 circuit citator rescanned (106,238 opinions) and rebuilt; #40 split signals with shards. Rule fixes: "X, disapproved
  of ..." is not subsequent history; a hypothetical ("one could argue") is never a side's test. Backtest AUC 0.51: the
  split likelihood score did not predict which splits the Court takes, so it was removed Dec 21.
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

## Files to know

- `README.md`: how the site and build work, and every script.
- `ops/Storyboard.txt`: the owner's to-do list. Remove an item once it is done or dropped. Major projects wait for the owner's go.
- `ROADMAP.md`: usage and ground rules. `DECISIONS.md`: the owner's answers. `PLANS/*.md`: one note per larger piece of work.
- `ops/skill/SKILL.md`: the owner's standing instructions.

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
