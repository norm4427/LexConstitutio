# Lex Constitutio storyboard: review and integration

Dec 18, 2026. Written by Claude in Claude Duet for Jack and the Lex Constitutio Claude Code project.

## How this works

Every storyboard stream was built on its own duet/\<stream> branch with one pull request against main. Nothing is merged. Each PR has notes in PLANS/duet-\<stream>.md. No stream edited ops/Storyboard.txt or HANDOFF.md.

For each PR, Claude Code should: review it, merge it, re-run `sh scripts/stamp.sh` and then `python scripts/fix_text.py` last, update HANDOFF.md, and remove finished items from the storyboard.

No PR has been checked in a real browser. Every one needs a look at desktop and phone width, in light and dark mode, before merge. Threads tested in jsdom or a headless browser only.

The repo is about 0.93 GB of GitHub’s 1 GB limit. Large data was kept on separate duet/\*-data branches or left for the PC to build. Those branches can be deleted after their data is on R2.

## Pull requests

| PR | Stream | What it adds | PC steps at integration |
| --- | --- | --- | --- |
| #36 | Research projects | “+ Project” in the library and PDF readers, tags, a Tags view, tags in backups | None |
| #37 | Follow and alerts | Follow doctrines, statutes and splits; a per-visit notice; Following page; 328 feeds; build\_follow.py | Wire the split-page follow call; have scotus\_daily.py commit the follow data |
| #38 | Citator audit | Two circuit citator fixes (about 120 decisions turn red); Lochner as repudiated (new gray mark), Collector v. Hubbard as overruled in part (striped); colour key | Rescan the citator |
| #39 | Fast case pages | 256 small shards so the case top shows in about 4.7 s instead of 12.5 s on a slow link; adds about 7 MB | None |
| #40 | Circuit splits phase 4 | Review score checklist, unpublished and en banc labels, quoted tests | Run the new phase 4 script |
| #41 | GoatCounter | Cookie-free visitor counts in docs/app-count.js, off by default | Jack opens a free GoatCounter account and sets GOATCOUNTER\_CODE |
| #42 | Journal gap | List of 215 missing journals; 1,544 articles from 16 top journals (site goes to 41,716); fixes a citation-count bug | Run journal\_gap.py for the 4 journals whose sites refused the cloud (GWU, Temple, Wayne, Alabama) and the relevance check on 901 waiting articles |
| #43 | Oral argument | Transcript tab with search, first questions, hypotheticals, cases named; Term page with distinctive words; OT2004 to 2026 | Rebuild the data and upload 101 MB of transcript text to R2; later, the vote models use the old extraction and need a separate fix |
| #44 | Administrative law | Federal Register tab (1994 to now, 1,555 executive orders); flags 23 CFR parts amended since our text | Upload the data on duet/admin-law-data to R2; re-run the eCFR check with the real CFR text date (Dec 15 was assumed) |
| #45 | Opinion coverage | Fixes the fetch bug behind about 14,600 missing opinions; 52 more 2014 to 2017 cases; three parser fixes for 2020s opinions | Run build\_opinions\_slip.py --fetch, then --build --force, then build\_opinions\_r2.py --upload. Do not run the CAP download (build\_opinions\_r2.py --all or --fetch): Jack chose to skip it, so 14,626 opinions stay without text for now |
| #46 | Clause drafting history | 87 Article clauses, 611 checked steps; 86 with floor debate and votes | None |
| #47 | Legal analytics | “Length and citations” page: Term charts from 1791 and justice measures | None |
| #48 | Doctrine evolution | How the test changed for the Second Amendment, Establishment Clause and Free Exercise; 31 quotes verified | Run build\_doctrine\_evolution.py to verify the other 18 quotes |
| #49 | Article citations | Cites and Cited by lists from OpenAlex, 3,884 links, 84 KB | Take main’s docs/index.html (only the stamp differs), then stamp and fix\_text |
| #50 | State appellate pilot | Illinois Supreme Court constitutional decisions under a State courts tab, built from CourtListener bulk files (including after 2011); code only, tested on sample files | Delete the old duet/state-cases-data branch; run build\_state\_cases.py --all il, check with --sample il 60, upload with r2\_opinions\_sync.py state, commit the data; squash-merge (the first commit held the old data) |

## Decisions made today

- **Opinion coverage (#45):** decided: skip the download of the 338 Caselaw Access Project volumes, since static.case.law’s robots.txt asks scripts to stay off. The rest of #45 merges.
- **Illinois pilot (#50):** decided: rebuild from CourtListener’s bulk files. The static.case.law data is out of the PR, and the PC builds the real data.
- **GoatCounter (#41):** stays off until Jack opens an account.

## Jack’s decisions already made

Journals high-impact first; admin law started with files for R2; oral argument transcripts may be used; research assistant phase 3 stays off; cert-stage watch idea dropped; GoatCounter implemented but off; circuit phase 4 continues; Lochner and Collector v. Hubbard added to the overruled list, colour-coded by kind.

## Sourcing rules followed

Only sourced, free-to-reuse material. No paywall, login, captcha or bot-protection bypass, no accounts, no API keys in commits. AI-written text is labelled and quotes were checked word for word. The one lapse, the first Illinois download from static.case.law, was removed and replaced with CourtListener.
