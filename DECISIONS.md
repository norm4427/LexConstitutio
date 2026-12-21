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

## Owner's answers (Dec 4 morning)
- AI briefs: leave the local-model briefs unreviewed for now (still paused).
- Course outlines: YouTube additions for weeks with no video go on the storyboard; nothing done now.

## Owner's answers (Dec 5)
- Weekly limit: ignore it until the Dec 7 reset.
- Roadmap runner: always keep the local model running something (runner now restarts local jobs first, whatever the usage).
- AI abstracts: put them all on the site (711 published Dec 5; the runner republishes as more pass); owner reviews on the site.
- Case tags: option (a), cases with 2+ tags, put on the site now; owner reviews on the site.
- Research assistant: approved; phases 1-2 in Claude sub-sessions.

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

## Course outlines
- **Course outline classic readings (Dec 10): done.** Owner said yes. 69 classic articles in 42 of 106 weeks, shown as their own section (scripts/syllabi_kw.txt `classic` lines). Picked from the standard canon where the index has the work; not checked against any one school's syllabus. Bickel, Gunther, Bell, Black, Brest, Cover, Fiss, Friendly, Bator and Michelman pieces are not in the index, so those weeks have none.

## Dec 11 2026 (owner)
- Prediction model text features (PLANS/prediction-text-features.md): go now; bulk work on the local model.
- Research assistant phase 3: start after the weekly reset on Dec 14.
- Review of the ~600 unreviewed local AI briefs with Sonnet (about 4-6% of a week): start after the Dec 14 reset. AI brief writing itself stays paused.
- Readers' data-error reports: left for now.
