# Duet stream 7: journal gap list (Dec 18, 2026)

Branch `duet/journal-gap`. Storyboard content track, item 3; owner's decision 1 (high impact first, rest ready later).

## What this branch does

- `scripts/journal_gap.py` (new): builds `ops/journal-gap.csv`, 215 missing American con-law journals ranked by Supreme Court
  citations, in waves of 30; `--openalex` adds OpenAlex h-index, mean citedness and a proposed Digital Commons route;
  `--apply N` appends a wave's checked routes to `scripts/sources_new.tsv`.
- Wave 1 (30 most-cited journals, 685 Court citations between them): routes found and recorded in the script's `ROUTES`
  (13 Digital Commons OAI, 4 WordPress, 13 OpenAlex).
- `scripts/openalex.sh`: also reads `kind=openalex` rows from `sources_new.tsv`, so a new wave needs no edit there.
- `scripts/build_crosslinks.py`: 80 Bluebook abbreviation keys for wave 1, so footnotes already indexed link to the new articles.
- README "Additional journals": how to run the gap list. Appendix in PLANS/more-journals.md: the list and how waves run.

## Not done here, and why

**No articles were harvested from this session.** The cloud session's network refused api.openalex.org and the Digital Commons
hosts (proxy 403 "this session's network settings don't allow this host"); per the rules I did not retry or test other hosts.
PowerShell (`build.ps1`) is also not available here. So `articles.js` is unchanged and nothing went on a data branch.

To harvest wave 1 on the PC (same chain as README "Additional journals"):

```
python scripts/journal_gap.py --openalex --apply 1     # fills S-ids, appends 30 rows to sources_new.tsv, prints the ids
SOURCES=scripts/sources_new.tsv bash scripts/harvest.sh <oai and wp ids printed>
bash scripts/openalex.sh <openalex ids printed> && perl scripts/openalex_flatten.pl
powershell -ExecutionPolicy Bypass -File scripts/build.ps1 -SourcesFile scripts/sources_new.tsv -OutFile data/raw/new_articles.js
python scripts/cite_lookup.py ; python scripts/local_llm_relevance.py ; python scripts/merge_new.py
python scripts/build_court_articles.py ; python scripts/build_crosslinks.py && python scripts/fulltext_cites.py build && python scripts/site_stats.py
```

Run `--apply 1` once only (it skips ids already in sources_new.tsv, so a rerun adds nothing). A 403, login page or bot check on
any host: drop that row from sources_new.tsv and count it as skipped.

## Checks to make at integration

- Each route was found by web search, not opened. Confirm on the first harvest: WordPress hosts (gwlr, templr, waynelr, kanlr)
  must answer `/wp-json/wp/v2/posts`; Temple's site lives under `/lawreview/`, so its REST root may be
  `www.templelawreview.org/lawreview` instead. Admin. L. Rev.'s and Alabama's Digital Commons sets may cover only some volumes.
- OpenAlex routes need their S-id from `--openalex`; a journal with no OpenAlex source stays out until another route is found.
- `build.ps1` checks that each OAI landing URL contains `/<set>/`; all 13 wave-1 sets match their repository paths.
- Size: wave 1 is roughly 30 journals x (con-law share of a general review) ~ a few thousand records, a few MB in
  `articles.js` (34 MB now). Repo is near GitHub's 1 GB limit: commit the merged `articles.js` once, not per step.
- The specialist lists in `build.ps1` and `local_llm_relevance.py` are unchanged: no wave-1 journal is wholly con-law
  (American Criminal Law Review and Administrative Law Review go through the relevance check like the general reviews).

## Found along the way

- Site data: the stub journal `x-arizlrev` in `articles.js` is named "The William & Mary Law School Scholarship Repository
  (William & Mary)" but its 36 Court-cited articles are Arizona Law Review (e.g. Van Alstyne, 15 Ariz. L. Rev. 229). The name
  comes from the stub builder; `build_court_articles.py` will drop those stubs once Arizona is merged.
- `ops/westlaw-free-sources.csv` has some non-journals and foreign titles the filters miss; they are in the script's `DROP`.

## Counts

Journals listed 215 (71 specialist); wave 1 routes checked 30; harvested 0; articles added 0; skipped 30 (network blocked in
this session, ready for the PC). Repo size added by this branch: under 100 KB (scripts, CSV, notes).
