# Plan: Cases section with Circuit courts, and a circuit-splits page

## Status (keep current)
- Approved by the owner Dec 5. **Decision taken** (the plan's one open question): published opinions **2010 onward**,
  constitutional-relevance filtered, as recommended; 1993+ stays a later phase.
- **Done (Dec 5):** Phase 0 checks (below). Header "Supreme Court" renamed **Cases**, with a Supreme Court | Circuit courts
  switch above the Supreme Court sub-tabs; `#/scotus` unchanged; `#/circuits`, `#/circuit/<court>` (year picker, search,
  clause filter) and `#/circuit/<court>/<year>/<id>` (Overview, Opinion via the SC reader, Supreme Court cases cited) in
  `docs/app-circuits.js` + `docs/styles-circuits.css`. Pages show a "being built" state until data exists.
- **Running (detached, restarted by `scripts/local_llm_worker.ps1` item 19):** `circuit_bulk.py download` (logs
  `data/raw/circuits/download.log`) and `circuit_bulk.py all` (dockets -> clusters -> opinions filter, `bulk.log`).
- **Live (Dec 5, second pass):** the first partial build. The bulk opinions filter was part-way through the dump, so
  every court-year is partial; the cases flagged so far have reader shards on R2 (`r2:lex-audio/circuit/op/`), and
  `docs/data/circuit-index/` (210 court-year files), `circuits.js` and `circuit-sc-cites.js` are committed. Pages verified
  end to end in the preview (court list, court page with years and clause filter, case page, Opinion tab loading from R2).
- `build_circuits.py` rule after the sample check (RULES 4): score >= 2.0, or >= 2 site SC constitutional cases cited with
  score >= 1.5, or >= 4 with score >= 1.0; texts marked as non-precedential (Ninth Circuit "MEMORANDUM", "Unpublished
  opinions are not binding precedent", "NOT PRECEDENTIAL") are excluded even if CourtListener files them as Published.
  SC citations match U.S. and S. Ct. cites (RULES 5). SC case pages show "Cited by the federal courts of appeals" on the
  Citations tab (app-circuits.js mountCited, loaded only when the tab opens).
  Caption lines at the top of an opinion are joined into one paragraph (compact_caption; takes effect on the next --force).
  Panel and author come from the caption when CourtListener leaves them blank (found for about 77% / 56% of a sample).
- **Running:** `circuit_bulk.py all` (opinions stage; `data/raw/circuits/bulk.log`). When it writes `op/DONE`, launcher item 20
  runs `build_circuits.py --sample 200 --all --force` (rebuilds every shard so cases whose concurrences/dissents came later in
  the dump are complete, reindexes, uploads). Nothing commits the new index automatically.

- **Phase 2 (Dec 5, live):** oral-argument audio for 3,101 constitutional decisions (CourtListener's `oral-arguments` dump;
  the recording plays from CourtListener's mirror, a public-domain court recording, with links to CourtListener and the
  court's file); panel and author linked to CourtListener person pages (`docs/data/circuit-judges.js`; FJC URLs are wired
  behind `FJC_URLS = False` in circuit_people_audio.py because the FJC page pattern could not be confirmed); author/panel ids
  from CourtListener's author ids and seat-date name matching (`scripts/circuit_people_audio.py`, run by `build_circuits.py --all`).
  Daily refresh: `scripts/circuit_daily.py` reads RSS feeds of ca1, ca5, ca7, ca8, ca9, ca10, ca11, cadc, cafc (ca2 has a stub
  feed, ca3 and ca6 none; ca4 never fetched), downloads the PDF, applies the same filter, writes shards and
  `data/raw/circuits/daily/entries.json`; `do_index` merges them (dropped when the bulk dump has the same docket number).
  `scripts/circuit_daily.ps1` (launcher item 21, once a day after noon) runs it, reindexes, uploads, commits docs/data/circuit*.
  No CourtListener API calls (see DECISIONS.md).

- **Phase 3, circuit splits (Dec 7-10; owner approved Dec 7, statutory and procedural splits included):**
  `scripts/build_splits.py --all` (phrase scan of every shard -> `data/raw/splits/hits.jsonl`; Supreme Court answer key from
  opinions that say they resolved a split -> `sc_key.json`; backtest -> `report.md`), then `scripts/local_llm_splits.py`
  (qwen3:8b reads each flagged decision: question, kind, sides; kept only with a verbatim quote that itself shows a split and
  circuits named in the passage; worker item 22, after case tags), then `build_splits.py --group` (groups decisions by
  question wording, shared circuits and citations; marks splits a later Supreme Court opinion resolved; writes
  `docs/data/splits.js` and `data/raw/splits/groups.md`). Page: `#/splits` and `#/split/<id>` (app-circuits.js), a third tab in
  the Cases switch, and a "Part of a circuit split" panel on circuit case pages.
  Numbers (106,324-decision index): 5,578 decisions flagged (5.2%); the phrase scan finds 105 of the 149 answer-key splits
  (70%). Model, first 2,180 decisions read: 516 confirmed; after the quote rule 242, in 208 splits. Hand check of 25 splits:
  about 22 right (88%); errors are mostly sides misread (a circuit that agrees placed opposite). First publish Dec 10 from
  the partial model run. **To refresh** once the model job finishes: `python scripts/build_splits.py --group`, then stamp,
  fix_text, commit `docs/data/splits.js`.
  Dec 11 refresh from the finished model run: 5,668 decisions read, 1,699 kept by the model, 1,062 after the quote rule, in
  881 splits (19 resolved; 144 constitutional, 658 statutory, 80 procedural). Spot check of 12: 11 right; the miss ("chary to
  create a circuit split") led to a wider no-split rule.
  Dec 11 (later): Supreme Court matching widened after Jack found Crowther v. Board of Regents (No. 25-183, granted May 2026)
  missing from its own split. A split now counts as resolved when the Court reviewed one of its decisions (index `rv`) on a
  like question, or decided a case with the same name (`same_case` in build_splits.py), besides the old "resolved a split"
  sentences; `how` records which. Granted but undecided docket.js cases go in `pd` ("Before the Supreme Court"). 72 resolved,
  2 pending. Rerun `--group` after docket.js gains new grants.

- **Phase 4, cert watch (Dec 14; owner said go Dec 14, and wants the site to capture everything the Court does, cert denials
  included):** `scripts/cert_watch.py` walks every petition docket page (paid <yy>-1.., IFP <yy>-5001..) for OT2024-OT2026 and the
  order lists (index page + PDFs, pypdf), at most one request per 1.5 s (robots.txt crawl delay 1 s; the Court's /rss/ JSON is
  disallowed and not used). `scripts/cert_build.py` parses status (granted, denied, GVR, summary, dismissed) with the order list,
  relists (conferences passed without action; calls for a response or CVSG cancel a distribution), CVSG, responses requested,
  cert-stage amicus, SG petitioner/respondent (usdoj.gov in the attorney block), capital cases; links to circuit decisions by
  case number and date (Codex's dk_norm idea from the codex-drafts-dec13 branch; that branch's other changes were not merged);
  fits a logistic regression (numpy, no sklearn) on petitions disposed after a conference with a Term-by-Term backtest
  (data/raw/certwatch/backtest.md). Page `#/petitions` (app-petitions.js, a Supreme Court subtab): watch list, granted, order
  days (every petition per order day, denials included), all petitions with search. Circuit case pages and split pages show the
  petition. Header search lists notable petitions. Daily: scotus_daily.py runs `cert_watch.py --daily`. No GPU used.
  First walk started Dec 14 ~8 PM ET (worker item 26, log data/raw/certwatch/run.log).

### Handoff (Dec 5, weekly usage about 95%; live: about 11,935 decisions from the partial filter plus the feeds)
Next session, in order:
1. If `data/raw/circuits/build.log` (UTF-16) ends with "finished build_circuits" after `op/DONE` appeared: spot-check the new
   `flag_sample.md` (flagged entries with score <= 2 are where errors are), check `#/circuits`, a court page and a case
   Opinion tab in the preview at desktop and phone width, then stamp, fix_text, commit `docs/data/circuit-index`,
   `docs/data/circuits.js`, `docs/data/circuit-sc-cites.js` and push. If the job hasn't run, run the launcher.
2. Delete `data/raw/cl-bulk/opinions-2026-09-30.csv.bz2` (55 GB) once the final build is committed, unless a re-filter is planned.
3. Check `data/raw/circuits/daily/run.log` after the first unattended daily run (commit and push happen inside it).
4. Next: confirm the FJC biography URL pattern by hand and set `FJC_URLS = True`; daily feeds for ca2/ca3/ca6 if they
   appear; footnotes from court PDFs sometimes land mid-paragraph; Phase 3 (circuit splits).
   Known data gaps: author missing for about a quarter of cases; a few CourtListener case names are placeholders
   ("An opinion was released in case ..."): could be replaced from the caption.

## Phase 0 findings (Dec 5)
- **CourtListener bulk files**: public, no account, at `https://storage.courtlistener.com/bulk-data/<table>-<date>.csv.bz2`
  (the S3 listing is stale; probe dates). Now **quarterly**; latest 2026-09-30: opinions 55.3 GB, opinion-clusters 2.5 GB,
  dockets 5.1 GB, citations 0.13 GB, citation-map 0.53 GB, oral-arguments 0.69 GB, people-db small. Postgres CSV with
  **backslash escapes** (`csv` with `escapechar='\\', doublequote=False`; the default dialect breaks on 96% of rows).
  Clusters carry no reporter cite: it comes from the `citations` table. Download ran at about 25-40 MB/s.
- **Disk**: 1.2 TB free on C:. The compressed dumps (~63 GB) are kept until the filter finishes; filtered output is small.
  Delete `data/raw/cl-bulk/opinions-*.csv.bz2` once `data/raw/circuits/op/DONE` exists if space is needed.
- **Courts' own sites (robots.txt)**: ca1, ca7, ca8, ca9, ca10, ca11, cadc allow general crawling of opinion pages; ca2, ca3,
  ca5 have no robots.txt; ca6/cafc redirect. **ca4 disallows Claude-Web and ClaudeBot**: never fetch ca4's site from
  scripts; the Fourth Circuit comes only from CourtListener. RSS/daily refresh is Phase 2.
- **Audio**: CourtListener's `oral-arguments` dump (0.69 GB, public-domain recordings mirrored by CourtListener) joins to
  dockets for per-circuit availability; counts to be computed in Phase 2 rather than probing each court.
- **Relevance filter sample** (Dec 5, 200 random clusters from the first ~28k filtered, rule RULES 3): 52 flagged (26%); of
  about 45 flagged read by hand, 3-4 were not really constitutional (Quiet Title Act, FAA with the Commerce Clause as context,
  jurisdiction) -> precision about 91-93%; of 22 borderline rejected (score 1-1.5) 2-3 were constitutional (a § 1983 Eighth
  Amendment claim, an alien due process waiver) and the 125 at score 0-0.5 are statutory -> recall about 94%. RULES 4 fixed
  the SC-cite loophole and the unpublished-memoranda leak; a second sample's low-score flagged cases were all correct
  (precision estimated about 95%). Share flagged: 24.4% (7,165 of 29,330 at that point).

Owner's request: rename "Supreme Court" to "Cases", add a circuit-courts section that mirrors the Supreme Court pages (opinions, oral arguments), plus a page for circuit splits and cases likely headed to the Supreme Court. Planning only; no code written.

## Principles
- Free-to-reuse sources only. Federal court opinions are public domain (17 U.S.C. 105 covers government works; opinions are not copyrightable). No blocks bypassed: SCOTUSblog (Cloudflare), Justia (captchas) and Digital Commons stay off the list.
- Quota-aware: the CourtListener key allows about 125 API requests a day, shared with the daily runner. Bulk files and GovInfo cost no CourtListener quota, so they carry the backfill; the API is only for daily top-ups and lookups.

## Data sources (in order of use)
1. **CourtListener bulk data** (Free Law Project, S3 CSV dumps, CC0 for the data; opinion text is public domain): `opinion-clusters`, `opinions`, `dockets`, `citations`, `citation-map`, updated monthly. This is the backbone: cluster metadata, citation graph (feeds the citator and network already built), judges, dates. Download once per month to `data/raw/cl-bulk/`; the files are tens of GB, so filter streaming to federal appellate courts (`ca1`..`ca11`, `cadc`, `cafc`) and drop everything else on read. Needs only disk and time, not API requests.
2. **GovInfo USCOURTS** (govinfo.gov, bulk data and API, public domain): opinions from many circuits and districts, but coverage is uneven and mostly 2004 on. Use it as a cross-check and to fill CourtListener gaps (published PDF plus structured metadata). Its API has its own key (api.data.gov, the owner already has a data.gov key).
3. **The courts' own pages**: each circuit publishes recent opinions (e.g. ca9.uscourts.gov, ca5.uscourts.gov RSS feeds). Use RSS/JSON feeds only, honour robots.txt, back off on any 403. Value: same-day freshness for the daily refresh, and **oral-argument audio** (most circuits post MP3s: 1st, 2nd (partial), 3rd, 4th, 5th, 6th, 7th, 8th, 9th (also video), 10th, 11th, D.C., Federal). CourtListener also mirrors audio (its `audio` endpoint, public domain recordings), so try that first and link out to the court's own page when the file is not mirrored.
4. **Supreme Court side for "likely to go up"**: supremecourt.gov docket pages (already used by `scotus_daily.py`) give cert petitions with the lower court named. The petition PDFs, where posted, contain the "circuit split" argument. Counts of petitions, amicus filings and "relists" are public signals.

Not usable: SCOTUSblog (blocked), Westlaw/Lexis, PACER (paid; RECAP archive on CourtListener is fine where already uploaded), Justia, Casetext.

## Scope
- Courts: 13 courts of appeals (1st-11th, D.C., Federal). Not district courts, not state courts. Phase 1 starts with published opinions only; unpublished (non-precedential) are excluded at first because they are 85% of volume and rarely matter.
- Years: published opinions from **1993 onward** first (CourtListener coverage is solid; about 7-9k published opinions a year across circuits, about 250k total), with **2010 onward** as the minimum viable slice (about 110k). Older (F.2d era back to 1950) is a later phase only if the owner wants it.
- Constitutional relevance filter so the site stays about constitutional law: keep opinions that cite the Constitution or an amendment, or cite a site-indexed Supreme Court constitutional case (reuse the issue codes and the citator's SC citation matching). That cuts the set to about 15-20% (roughly 40-50k opinions for 1993+).

## Storage
- Public-domain opinion text goes to Cloudflare R2 (`rclone` remote `r2:`) as one JSON per opinion, `circuit/<court>/<year>/<id>.json`, same pattern as the Supreme Court opinion mirror. Site only ships small index files (`docs/data/circuit-index/<court>-<year>.js`: id, name, citation, date, judges, disposition, SC cases cited, tags), loaded per court-year like the citator files. Estimated R2: 45k opinions x about 40 KB = under 2 GB; well inside the free tier (10 GB).
- Audio: link to the court's file or CourtListener's mirror; do not re-host unless the licence is clear (public-domain recordings can go to R2 by the same rule as the existing SC audio).
- The git repo gets only indexes (target under 60 MB), never the opinions.

## Circuit-split detection (all computed, labelled as such)
Honest framing: there is no free authoritative list of splits (Westlaw and Bloomberg have editorial ones). We can compute **candidates**, with sourced evidence, and say so, as the citator does.
1. **Explicit split language in opinions** (strongest, cheapest): regex plus local-model confirmation over circuit opinion text for "circuit split", "split among the circuits", "we join the X, Y and Z circuits", "we part ways with", "we disagree with the Fifth Circuit", "the circuits are divided", "other circuits have held". Capture the sentence verbatim plus the circuits named and the issue. Group by the legal question using SCDB issue codes, cited statutes/constitutional clauses and cited SC cases.
2. **Cert-stage signals**: SC petitions whose text or the Court's own docket entries mention a split; Court's later opinions often write "we granted certiorari to resolve a split among the Courts of Appeals" (extractable from SC opinions already on file: gives a verified historic set of resolved splits, ideal for testing the detector's precision).
3. **Opposite outcomes on the same cited authority**: for a given SC case or statute section, circuit opinions that cite it and diverge in disposition (needs the local model; later phase).
4. **Likelihood scoring for "might go to the Supreme Court"**: a transparent score = number of circuits on each side, recent petitions filed on the issue, Solicitor General involvement, a federal statute held unconstitutional (near-automatic cert), en banc dissents, and issue-code base rate; reuse the outcome-model machinery. Show the inputs, never a bare probability.
Validation: backtest on resolved splits (from method 2) before publishing; list only candidates with a quoted source sentence; err on exclusion.

## UI
- Header: rename **Supreme Court** to **Cases**. Inside, a segmented switch **Supreme Court | Circuit courts** in the existing style (the Supreme Court page keeps its tabs, no Cases/Justices toggle). Routes: keep `#/scotus` working (redirect/alias), add `#/circuits`, `#/circuit/<court>`, `#/splits`. Update the nav key map, sitemap, footer, search index.
- Circuit case page mirrors the SC case page: Overview, Opinion (reuse the opinion reader, reading from R2), Citations (reuse the citator/network, circuit-to-SC edges), Oral argument (audio/video link), Judges (panel and author, link to the Federal Judicial Center biography database, public), and "Supreme Court review" (cert history if any).
- Circuit pages: per-circuit court page (recent opinions, panel stats, reversal rate from SC reviews), a **Splits** page (issue, circuits on each side, quoted source sentences, petition status, likelihood inputs), and a "Watchlist" of cases with pending petitions.
- Phone first; compact lists; "Computed, not editorial" notice on splits as on citator flags.

## Effort and cost (Claude usage is the scarce resource)
Mostly local/Python and background jobs; Claude sessions only for design and UI. Rough weekly-limit cost:
| Phase | Work | Claude usage |
|---|---|---|
| 0 | Confirm bulk-file access, court RSS/robots, audio availability per circuit; sample 200 opinions | about 1% |
| 1 | Bulk filter to constitutional-relevant published opinions 2010+, indexes, R2 upload, circuit case pages (reuse opinion reader), Cases/Circuit switch and rename | about 6-8% (one Opus design pass, rest Sonnet) |
| 2 | Oral-argument audio links, per-circuit pages, judges, daily refresh via RSS plus 20-30 CourtListener calls/day | about 3% |
| 3 | Split detector (regex, then local model confirm, backtest on SC-resolved splits), Splits page | about 4-5% plus local-model hours |
| 4 | Likelihood score, pending-petition watchlist, extend years back to 1993 (and 1950 if wanted) | about 3-4% |
Local-model work (about 130-140 requests/hour, shared): split confirmation of a few thousand candidate sentences is roughly 20-40 GPU hours; schedule behind briefs and citation fixes. Total about 17-20% of a week spread over several weeks.

## Risks
- Bulk files are large and monthly: stream-filter, keep only what is needed.
- Free quota collisions: never run API backfills; the daily runner owns the 125/day.
- Split detector precision: publish only quoted, verified candidates; label as computed.
- Scope creep into districts/state courts: out of scope until asked.

## Decision for the owner (one)
Start with published opinions 2010 onward, constitutional-relevance filtered (recommended), or go back to 1993 from the start (about 2x the storage and local-model time).
