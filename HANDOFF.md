# Handoff

Where the work stands. Older entries are in this file's git history; what is left to do is in `ops/Storyboard.txt`.
Claude is the coordinator. Who is doing what right now, and each agent's queue, is in the Slack channel: `ops/coordination.md`.

## Dec 23, 2026 · New method for local-model case briefs and method tags (Claude)

Ready, tested on GitHub's machines, not yet run on the PC (offline to Jack since Dec 22, no date). Nothing is live from it.
- Model: Gemma 4 26B (`gemma4:26b` in Ollama; most of it sits in system memory, so expect it to be slow: time it first).
- Briefs: `scripts/local_llm_casebrief.py`. The last version had no clear error in 16 fresh cases (the old briefs: about 12 of 16).
- Method tags: `scripts/local_llm_methods.py --generate2`. 48 of 51 tags right on hand-labelled passages, 48 of 56 found.
- When the PC is back and the article summaries are finished: pull the model, time 10 cases, read about 40 briefs and 60 tags against
  the opinions, then add both jobs to `local_llm_worker.ps1` step 17c in place of the old methods job. Publish only after that check.
- Test bench: `data/lab/` and `.github/workflows/local-model-lab.yml` (runs when `data/lab/run.json` changes on a claude/ branch).
- Found on the way: 62 of 763 opinion files in `docs/data/op` have a separate opinion run on inside the one before it;
  `resplit()` in `local_llm_casebrief.py` finds them.

## Dec 22, 2026 · Garbled text (Claude)

Opinions, headnotes, summaries, Justice Department opinions, library books and abstracts checked and repaired:
`PLANS/opinion-text-cleanup.md`, "Third pass". Run `scripts/text_check.py` on any new text before publishing it. Before rebuilding
opinions on the PC, copy `scotus/op` and `circuit/op` down from R2: the PC's copies are older than what is live.

## Dec 22, 2026 · Journal waves 3 to 8 (Claude)

Waves 3 to 8 are live and finished: 92 journals, 16,419 articles (59,719 in the index). Notes: `PLANS/more-journals.md`.
Done on the PC (Dec 22): the relevance check on the 4,817 waiting articles (2,230 added after Claude read the 1,175 weakest
yes answers and dropped 418), citation counts (679 articles still have none), and the links from opinions to articles.
The local model says yes to any title naming the Supreme Court, so read those answers before merging another wave.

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

The Acts of Congress, state acts and session law pages are live (turned on Dec 21 from the PC): Code rebuilt, data on
`r2:statutes/usc/`, all 21 `main` names in `data/acts/aliases.json` checked against the Popular Name Table
(uscode.house.gov/popularnames/popularnames.pdf). Session laws read history lines in 35 states; a citation with a misprinted year
is skipped. Coverage is thin for West Virginia (12% of sections) and Pennsylvania (33%), which each page says.

The CFR text is current as of Dec 21 (12 changed parts published). The Windows task "Lex Constitutio weekly CFR refresh"
(Sundays 5 AM, `run_scheduled.ps1 cfr`) keeps it and the Federal Register section up to date; log `data/raw/cfr_weekly.log`.

Local model queue (`local_llm_worker.ps1`, step 17c): `local_llm_summaries.py` (5,000 most-cited articles), then
`local_llm_methods.py` (1,500 cases), then the AI briefs, which stay off (`PAUSED` in `data/raw/aibriefs/`,
set Dec 21) until the brief review has a new method; delete that file to start them. Everything stays in review stores; spot-check before using any of it.

Local preview only: acts records load from `docs/data/usc/acts/` when `window.USC_ACTS_LOCAL` is set to that path.

## Dec 21, 2026 · State constitutions: citing decisions (Claude)

The nine constitutions with state court data (IL MA NH VT NJ VA GA SC DE) list the state high court's decisions on each
section: a "State court decisions" tab and a short list under the text, with the citing sentence
(`build_state_const_cites.py`, `site-data/state-const/`, 11,237 decisions, 16,463 section citations). State case pages link
the provisions they name to those sections. Section numbers change meaning over time, so citations of older constitutions
and of articles renumbered since are left out (`FROM`, `CUTS`, `GRACE` in the script).

South Carolina arts. VI and XVII are corrected and live (Dec 21, on the PC): both come from the legislature's own copy
(`data/state-const/sc-1895.json`), and article VI's decisions now appear.

Open, needs the PC:
- Georgia provision tags on case pages: scanned "Par. Ill" had been read as ¶ I. Fixed in `build_state_cases.py` and in the
  published index (368 decisions); `flags.json` on the PC still has the old values until `--flag ga` runs again.

## Dec 22, 2026 · State high courts, all 53

- #/state-courts covers every state's high court (Texas and Oklahoma have two) and DC's: 221,215 constitutional decisions of
  2,396,919 read. Built on GitHub Actions (`state-courts.yml`), not the PC. Steps and rules: PLANS/state-courts-all.md.
- Filter rules 4: jurisdiction recitals don't count; a decision older than the current constitution is tagged with the one in force
  then ("1875 art. 4, § 28"); a state provision cited right after the U.S. Constitution is kept.
- The 45 intermediate appeals courts are built the same way: about 480,000 constitutional decisions in all, of 5.4 million read.
  Not in CourtListener's bulk files or left out on purpose: trial courts and North Dakota's Court of Appeals.
- The constitution pages of all 50 states list the high court's decisions on each section: 79,653 decisions, 122,946 section
  citations, 7,850 sections (`build_state_const_cites.py`; lists in `site-data/state-const/`, on R2). Texas and Oklahoma count
  both high courts. Sections renumbered or rewritten since are cut at that year (`CUTS`, `KEY_CUTS`, `key-since.json`).
- Kansas's Bill of Rights and Maryland's Declaration of Rights were missing from the reader; `cons_rights.py` adds them. Run its
  workflow again whenever the PC rebuilds Kansas's or Maryland's constitution.

## Dec 21, 2026 · Duet PC steps run (Claude, on the PC)

Done and pushed:
- State courts (#50, #61, #64 squash-merged as code): nine state supreme courts built in one pass over the CourtListener
  dumps (`build_state_cases.py --all il,ma,nh,vt,nj,va,ga,sc,de`), 37,483 constitutional decisions. Opinions on
  `r2:opinions/state/op/`, citing lists on `r2:opinions/state/cite/` (`r2_opinions_sync.py state-cite`, gitignored);
  decade indexes in `docs/data/state-court-index/`. Fixed after hand checks: federal "art. I, § 8" read as the state's;
  CourtListener's duplicate records of one decision (about 10,300) merged. Illinois Constitution text re-checked against
  ilga.gov (all pages same).
- #54 U.S. Code search: index on R2, merged, data branch deleted. #44 Federal Register on R2, data branch deleted, eCFR
  status from the real CFR date.
- #58 statute history: the full Code is on R2 since Dec 22, built by the "Statute history" workflow on GitHub Actions.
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

Journals (#42/#60): the wave 2 relevance check finished; 209 articles added with citation counts (43,342 in the index).
Wayne, NYU JLPP and Kansas JLPP gave 0 pages, Federal Courts L. Rev. 0 articles. `merge_new.py` now replaces dead Questia links.

## Dec 15, 2026: the owner is away from the PC for a few weeks (from Dec 16)

- **Working away from the PC (cloud sessions):** everything that used to live only on the PC is now in `ops/` (see
  `ops/README.md`): the owner's to-do list `ops/Storyboard.txt` (now the copy to edit), the standing rules
  `ops/skill/SKILL.md`, Claude's project memory `ops/memory/`, the research-features roadmap. Read `ops/skill/SKILL.md`
  first. `data/raw/` (job caches and review stores) exists only on the PC.
- **The PC stays on and runs by itself** (Windows Task Scheduler, no Claude usage, no permission prompts):
  - Local job watchdog, every 30 min and at sign-in: `scripts/local_llm_worker.ps1`. Local-model chain: article abstracts
    (about 8,400 in the queue on Dec 15), then article subject tags, then AI case briefs (about 19,800 cases left; the old
    5,000-per-run cap is gone). Finished article jobs rerun when `site-data/articles/articles.js` changes, so new journals get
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
- A push to main no longer cancels a publish in progress (publish.yml, Dec 22); still put related changes in one merge. `sh scripts/wait_publish.sh` is safe to run and normally returns at once.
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
