# Decisions waiting for the owner

Sessions working overnight add questions here instead of stopping to ask. One bullet each: the question, the options,
the recommendation, and what was done in the meantime (if anything). The owner reviews this file in the morning.

## Owner's answers (Dec 7)
- Supreme Court cases heard on appeal: link each to the court of appeals decision it reviewed and import the missing ones ("go", both recommendations: older years included, non-constitutional decisions included and labelled). Plan: PLANS/scotus-lower-courts.md.
- Circuit courts scope: "as many circuit cases as possible, conlaw or not". The constitutional filter now only labels decisions; every published decision since 2010 is built.

## Circuit courts daily refresh (Dec 5)
- **CourtListener API top-up for circuit opinions.** The plan allowed 20-30 CourtListener API calls a day for fresh circuit opinions, but the key's ~125/day is shared and the daily CourtListener runner uses all of it, so any call would come out of its budget. Done meanwhile: the daily refresh uses only the courts' own RSS feeds and opinion PDFs (no API calls; the Fourth Circuit, whose robots.txt blocks Claude crawlers, waits for the quarterly bulk dump). Options: (a) keep it that way; (b) reserve 25 calls a day for circuits by capping the runner at 100. Recommendation: (a): the RSS feeds cover 12 of 13 circuits within a day, and the quarterly dump replaces those entries with CourtListener's cleaner text.

## Research assistant (Dec 5)
- **Answered Dec 5: (a), "Yes, allow it".** Built and live the same day (see PLANS/research-assistant.md).
- **Semantic ("meaning") matching for the research assistant.** Live now: keyword matching with a lay-to-legal word table (45 of 50 test questions get a relevant source in the top five). The plan's embedding layer needs a one-time offline build, and installing the Python pieces for it (`pip install onnxruntime tokenizers numpy`, about 60 MB from PyPI, plus the 34 MB bge-small-en-v1.5 model file) was refused by this session's permission check, so it is not built. Options: (a) allow that install once (run the pip command yourself or approve it), then a session builds about 67,000 passage vectors on the CPU (about 20-40 minutes; the GPU jobs are untouched) and adds a "smarter matching" switch that loads the model in the browser (about 34 MB once, cached; off by default on phones); (b) leave keyword matching only. Recommendation: (a), because it catches questions worded differently from the sources ("can the government listen to my calls" → wiretapping), which keywords miss.

## Owner's answers (Dec 4 morning)
- AI briefs: leave the local-model briefs unreviewed for now (still paused).
- Course outlines: YouTube additions for weeks with no video go on the storyboard; nothing done now.

## Owner's answers (Dec 5)
- Weekly limit: ignore it until the Dec 7 reset.
- Roadmap runner: always keep the local model running something (runner now restarts local jobs first, whatever the usage).
- AI abstracts: put them all on the site (711 published Dec 5; the runner republishes as more pass); owner reviews on the site.
- Case tags: option (a), cases with 2+ tags, put on the site now; owner reviews on the site.
- Research assistant: approved; phases 1-2 in Claude sub-sessions.

## Dec 4 (overnight run, started Dec 3 ~8:40 PM ET)

- **Local-model tags for cases (queued, not live):** `enrich_case_tags.py` tags Supreme Court cases from a fixed 69-tag doctrine list using only the sourced syllabus/headnotes/holding text; each tag must have a quoted supporting phrase from that text. Hand-checked sample of 25 most-cited cases: about 90% of tags right (27 of 30), 3 wrong, and 6 of 25 cases got no tag (so it misses more than it gets wrong). Queued in the worker after the abstracts job; about 30 local hours alone on the GPU (55 shared) for the 27,172 cases with enough text; results go to `data/raw/enrich/case_tags.json`. Proposal for the site: on each case page a small "Subjects (AI-picked, local model)" chip row under the existing site topics, same notice style as the article tags, each chip hover showing the quoted phrase it came from; chips also filterable on the Supreme Court list. Options: (a) show only tags for cases with 2+ tags, (b) show all, (c) keep it off. Recommendation: (a) after you spot-check about 30 chips; stop the job any time with `data/raw/enrich/CASE_TAGS_PAUSED`.

- **Local-model AI briefs (about 600 live):** still paused at your request. Options: a Sonnet review of all of them
  (about 4-6% of a week), take them offline until reviewed, or leave them live. Recommendation: Sonnet review after the
  weekly reset on Dec 7.
- **Course outlines, next pass (Dec 3 night):** the selection rule is fixed and all 12 outlines rebuilt; conlaw1 and conlaw2
  were read item by item, the other 10 only spot-checked (`PLANS/outline-review.md`). Open choices: (a) about 20 weeks now have
  no video because nothing on the site matches; filling them means new videos through the YouTube API key (uses the daily media
  job's quota) — recommend yes, a few per day inside that job; (b) add a hand-picked "canonical readings" list per week (Thayer,
  Bickel, Wechsler, Ely, etc.) where those are in the index, checked against public law-school syllabi — recommend yes, about 1-2%
  of a week on Sonnet after the weekly reset.
- **Stopped Claude work at 76% weekly (Dec 3, ~10:20 PM)** to keep a margin under the 80% cap for the overnight check and your
  morning review; the local model keeps writing abstracts all night.
- **Three plans** (prediction text features, circuit courts, research assistant) in `PLANS/` wait for your go-ahead.
- **Skill note blocked (charts) — done by the lead session, no action needed:** my session may not edit `.claude/skills/lex-constitutio/SKILL.md`. Please add under "UI conventions": *Charts: SVG text inherits the global icon rule (`svg { stroke: currentColor; fill: none }`), which made axis labels bold/smudged (citation network, Dec 2026). `svg text { stroke: none; fill: currentColor }` is now global; a halo label sets its own stroke via a class. New charts: explicit fill (ink-2 or darker), at least 11px, draw each label once and clear before redraw, thin/rotate crowded ticks, check light and dark at phone width with a zoomed screenshot. Tooltips use `window.LexPlaceTip` (app-stats.js) or sit beside the pointer, flipping at viewport edges.*
- **AI notices on article pages (Dec 3).** The notice only appears on text the model wrote: `ab-ai.js` summaries (articles with no real abstract) and the "What it argues" sentence in `enrich.js`. Where an article has its own abstract (about 3,700 of the 8,200 enriched articles), the "What it argues" sentence is no longer shown, only the model-picked tags under "Suggested tags (AI-picked)". The real abstract never carries an AI label. Recommendation: keep it this way; revisit if you want the one-line "argues" shown again. The check lives in `viewArticle` (`real` in docs/app.js); `local_llm_abstracts.py --publish` is unchanged because it only ever publishes model-written text for articles lacking a real abstract.
- **Feed link (Dec 3).** "Follow ... by feed" now opens a small panel (what a feed is, address to copy, Feedly/Inoreader/NewsBlur links, raw file link) instead of the raw XML.
- **Overnight check (Dec 4).** Weekly usage 76% (below the 79% cutoff). The three fix sessions (fix-nav-learning, fix-charts, fix-content) had all finished and pushed, so I left them alone. The abstracts job had died without finishing, so I reran local_llm_worker.ps1 and it is running again. AI briefs stay paused (PAUSED file kept).

## Free copies phase 4 (Dec 4 2026)
- HathiTrust is not used again: full-view volumes exist only for pre-1931 pieces, already linked (1,449 volumes); the reader sits behind a Cloudflare check. Recommendation: leave as is.
- Accepted matches on script-blocking repositories (294 of 336) rest on OpenAlex's title + author surname + year agreeing, plus the `.edu`/repository host rule; the landing page could not be confirmed. Recommendation: keep.

## Oral-argument transcripts: supremecourt.gov licence check (Dec 4 2026)
**Verdict: not clearly free to reuse. Nothing fetched; no code, no R2 mirror.**
- Checked 2026-12-04: [Website Policies and Notices](https://www.supremecourt.gov/policies/web_policies_and_notices.aspx) has no copyright or reuse statement for the Court's own content. Its only copyright sentence concerns *linked* sites: "The Supreme Court cannot authorize the use of copyrighted materials contained in linked websites."
- The [Argument Transcripts page](https://www.supremecourt.gov/oral_arguments/argument_transcript/2024) says: "Heritage Reporting Corporation provides the oral argument transcripts that are posted on this website ... Same-day transcripts are considered official but subject to final review." It also says bound copies "are available for purchase through Heritage Reporting Corporation", and that pre-2017 copies are sold by the reporting company named on the title page. No public-domain or free-reuse wording anywhere.
- Contractor-prepared and commercially sold text is not clearly a federal government work (17 U.S.C. 105 covers works of government employees, not contractor products), so under the "err on exclusion" rule this fails. Robots.txt is permissive (Crawl-delay 1) but that is not a licence.
- Other free sources considered: the Library of Congress / GovInfo / U.S. Reports carry opinions, not argument transcripts. The National Archives holds pre-1968 argument audio/records only in part. Oyez (CC BY-NC) remains the only full-text source; note that Oyez's own transcripts derive from the same court-reporter output.
- **Options:** (a) keep Oyez transcripts as now (CC BY-NC, credited) and add a "Transcript at supremecourt.gov" link-out to the official PDF for each argued case (no copying, no licence issue; recommended, small job). (b) Email the Court's Public Information Office and Heritage Reporting asking for a written reuse statement; proceed only if they confirm in writing. (c) Use a short quoted excerpt only, as with lonang.
- **Recommendation:** (a) now, (b) in parallel if you want full republication. Link-outs were not built in this session (usage was already 80% of the week).
- **Option (a) done (Dec 4 2026).** `scripts/argument_transcript_links.py` read the Court's per-term listing pages (1968-2003; 2004-2025 were already linked by `fix_citations.py`) and added the PDF URL to 4,308 more cases by term + docket. Case pages now show "Transcript at supremecourt.gov ↗" beside Opinion PDF / Oyez. Links only: no transcript text is copied or mirrored. About 136 listing entries had no matching case (consolidated or not in the case data).
- **Follow-up (Dec 18 2026, Duet):** more research in `PLANS/duet-oral-argument.md`. Transcript text is probably free to reuse (a verbatim transcript likely has no copyright owner; the justices' words are government works) but nothing official says so, so it stays excluded. Built on branch `duet/oral-argument`: counts-only argument analysis (case tab "Oral argument" and `#/arguments`), every turn linked to its page in the official PDF. **Decision (Dec 18 2026, owner):** "you can definitely use the oral argument transcripts, proceed with that". The tab and `#/arguments` now show the transcript text turn by turn, with search, credited to the Court and its official reporters, each turn linked to its PDF page.

- **Outline video review still pending (Dec 6 2026).** `scripts/outline_videos.py` (python PID 38156) is sleeping until 2026-12-07T08:10Z, then runs the YouTube search for empty outline weeks. The course-outline session has not yet been told to review candidates; do that once `data/raw/outline_videos.log` shows the search finished.

## Dec 9 2026 (roadmap runner): roadmap finished, two things need you
- **Who finishes the two running local-model jobs?** The roadmap is marked ALL PHASES DONE, so later runner firings only restart jobs and publish abstracts and case tags. Still to do when the jobs finish (about Dec 11): spot-check the doctrine stance labels (about 10 cases and 10 articles per few doctrines) before `build_doctrines.py` publishes them, and review the circuit splits results before building the Splits page. Recommendation: one Claude session on or after Dec 11 for both (ask for it, or have a one-time scheduled task made).
- **Restart local jobs after a PC reboot?** On Dec 9 the PC restarted at 12:31 AM and the model sat idle about 16 hours. A Windows scheduled task that runs `scripts/local_llm_worker.ps1` at logon would fix that and uses no Claude usage. Recommendation: yes. It changes Windows settings, so it was not set up without your go-ahead.

- **Course outline classic readings (Dec 10): done.** Owner said yes. 69 classic articles in 42 of 106 weeks, shown as their own section (scripts/syllabi_kw.txt `classic` lines). Picked from the standard canon where the index has the work; not checked against any one school's syllabus. Bickel, Gunther, Bell, Black, Brest, Cover, Fiss, Friendly, Bator and Michelman pieces are not in the index, so those weeks have none.

## Dec 11 2026 (owner)
- Prediction model text features (PLANS/prediction-text-features.md): go now; bulk work on the local model.
- Research assistant phase 3: start after the weekly reset on Dec 14.
- Review of the ~600 unreviewed local AI briefs with Sonnet (about 4-6% of a week): start after the Dec 14 reset. AI brief writing itself stays paused.
- Readers' data-error reports: left for now.
