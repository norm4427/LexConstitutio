# Duet stream 7: journal gap list (Dec 18, 2026)

Branch `duet/journal-gap`. Storyboard content track, item 3; owner's decision 1 (high impact first, rest ready later).

## What this branch does

- `scripts/journal_gap.py` (new): builds `ops/journal-gap.csv`, 215 missing American con-law journals ranked by Supreme Court
  citations, in waves of 30; `--openalex` adds OpenAlex h-index, mean citedness and a proposed Digital Commons route;
  `--apply N` appends a wave's checked routes to `scripts/sources_new.tsv`.
- Wave 1 (30 most-cited journals, 685 Court citations between them): routes found and recorded in the script's `ROUTES`
  (first round: 13 Digital Commons OAI, 4 WordPress, 13 OpenAlex; after re-ranking and the `OA_MIN` rule: 16 OpenAlex,
  3 WordPress, 1 OAI, 10 none).
- `scripts/openalex.sh`: also reads `kind=openalex` rows from `sources_new.tsv`, so a new wave needs no edit there.
- `scripts/build_crosslinks.py`: 80 Bluebook abbreviation keys for wave 1, so footnotes already indexed link to the new articles.
- README "Additional journals": how to run the gap list. Appendix in PLANS/more-journals.md: the list and how waves run.

## Wave 1 harvest (second round, after the owner allowed api.openalex.org)

- OpenAlex answered from the cloud; Digital Commons hosts, the journals' WordPress sites and web.archive.org were still
  refused (proxy 403), so nothing was taken from them and they were not retried.
- Re-ranked wave 1: Supreme Court citations first, OpenAlex h-index as tie-break (Tennessee in, Howard to wave 3 on the tie).
- Route rule (`OA_MIN` = 100 in the script): a journal goes through OpenAlex when OpenAlex holds at least 100 of its
  con-law-topic works; otherwise it keeps its own-site route. 16 journals qualified: Boston University, Hastings,
  Administrative Law Review, Cincinnati, Pittsburgh, Buffalo, DePaul, Nebraska, Boston College, Villanova, Houston,
  West Virginia, Kansas, Arkansas, Albany, Connecticut. Boston College and Kansas needed their OpenAlex ids set by hand
  (`OPENALEX_IDS`), because the name search missed them.
- `--apply 1` added 20 rows to `scripts/sources_new.tsv` (16 OpenAlex, 3 WordPress, 1 OAI) with clean display names.
- `openalex.sh` fetched 7,163 works in the con-law topics; `scripts/build_new_openalex.py` (new: a Python stand-in for
  `build.ps1` on OpenAlex rows, reading `build.ps1`'s own taxonomy and filters, because PowerShell is not in the cloud) kept
  2,445; `merge_new.py` added **1,544 articles** to `docs/data/articles.js` (40,172 to 41,716). 901 more wait for the
  local-LLM relevance check (`local_llm_relevance.py`, PC only). Per journal: Boston College 249, DePaul 220, Villanova 217,
  Hastings 195, Nebraska 162, West Virginia 142, Albany 113, Pittsburgh 47, Buffalo 45, Cincinnati 43, Kansas 32, Arkansas 26,
  Boston University 22, Houston 15, Connecticut 11, Administrative Law Review 5.
- Size: `articles.js` grows 35.65 MB raw; compressed (what git stores) about +0.47 MB.

### Bug fixed in `merge_new.py`

`merge_new.py` reused the name `c` for the cleaned title, so every new record's citation count (`c`) became its title string
(122 records in a test merge). Renamed to `ct`. Also: when a rebuild renumbers ids, records already in `articles.js` are now
kept only if the same journal and title are not in the new build (no duplicates), and a missing `data/raw/cites.json` no
longer stops the merge.

## Left for the PC

1. Own-site harvest the cloud could not reach (hosts refused): George Washington (`gwlr`, WordPress), Temple (`templr`,
   WordPress; REST root may be `www.templelawreview.org/lawreview`), Wayne (`waynelr`, WordPress), Alabama (`alalr`,
   Digital Commons set `ualaw_alr`). Rows are already in `sources_new.tsv`:
   `SOURCES=scripts/sources_new.tsv bash scripts/harvest.sh gwlr templr waynelr alalr`, then `build.ps1` on
   `sources_new.tsv` and `merge_new.py`.
2. Relevance check for the 901 waiting records: `python scripts/local_llm_relevance.py` then `python scripts/merge_new.py`.
   The merge is re-runnable.
3. `python scripts/build_court_articles.py` (needs `data/raw/casecites`): drops the Court-cited `ct-` stubs for journals now
   indexed (e.g. `x-hastingslj`), which duplicate real records until then. Then `build_crosslinks.py`,
   `fulltext_cites.py build`, `site_stats.py`.
4. Ten wave-1 journals have no harvestable route yet (OpenAlex holds under 100 of their con-law works and their sites run
   DSpace, OJS, Janeway, Scholastica or hand-made pages): Iowa, Arizona, American Criminal Law Review, Ohio State, Tulane,
   U.C. Davis, Oregon, Rutgers, Wake Forest, Tennessee. A site scraper per platform, or a lower `OA_MIN`, would add them.
5. OpenAlex rows cover only works OpenAlex tags with the con-law topics; the own-site route in `site_route` can fill gaps later.
6. If another branch also changed `articles.js`, take main's copy and re-run the merge: rebuild `data/raw/new_articles.js`
   with `bash scripts/openalex.sh <16 ids> && perl scripts/openalex_flatten.pl && python scripts/build_new_openalex.py`
   (or `build.ps1`), then `python scripts/merge_new.py`.

## Found along the way

- Site data: the stub journal `x-arizlrev` in `articles.js` is named "The William & Mary Law School Scholarship Repository
  (William & Mary)" but its 36 Court-cited articles are Arizona Law Review (e.g. Van Alstyne, 15 Ariz. L. Rev. 229). The name
  comes from the stub builder; `build_court_articles.py` will drop those stubs once Arizona is merged.
- `ops/westlaw-free-sources.csv` has some non-journals and foreign titles the filters miss; they are in the script's `DROP`.

## Counts

Journals listed 215 (71 specialist). Wave 1: 30 routes checked; 16 harvested (OpenAlex); 1,544 articles added, 901 waiting for
the relevance check; 14 not harvested (4 hosts refused in the cloud, left for the PC; 10 no route yet). Repo size added by this
branch: about 0.5 MB (articles.js delta, scripts, CSV, notes).
