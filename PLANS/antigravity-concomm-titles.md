# Item 39: Wrong titles in the 2011 Constitutional Commentary symposium

Branch: `antigravity/concomm-titles` (from `origin/main`, PR unmerged for Claude review)

## Findings and source verification

In Volume 27, Issue 2 (2011) of *Constitutional Commentary* (the "Individual Autonomy and Free Speech" symposium), the University of Minnesota Law School Scholarship Repository (`scholarship.law.umn.edu`) metadata shifted the titles of the first four pieces by one slot while keeping authors, page numbers, and PDF links attached to the right records:

| ID | Author | Page | PDF file | Previous (wrong) title | Verified title | Evidence / basis |
|---|---|---|---|---|---|---|
| `concomm-11061` | Dale Carpenter | 249 | `1_EditorsNote3.pdf` | Autonomy and Free Speech | Individual Autonomy and Free Speech: Editor's Note | **Inference (no printed byline checked on PDF):** UMN Law Journals Vol. 27 Iss. 2 TOC (`journals.law.umn.edu/concomm/vol27/iss2/freedom-of-speech-and-two-types-of-autonomy`) lists `"Individual Autonomy and Free Speech: Editor's Note"` among the 15 issue pieces; the repository record (`scholarship.law.umn.edu/concomm/154`, PDF `1_EditorsNote3.pdf`, `fp: 249`) holds author Dale Carpenter and opening page 249 (immediately before Baker on p. 251), while the other three shifted slots in the 4-way cycle (`2_Baker_...` p. 251, `3_SeanaShiffrin_...` p. 283, `4_Blasi_...` p. 309) are accounted for by printed PDF title pages/bylines. Note: `1_EditorsNote3.pdf` itself was not opened to inspect any printed byline on p. 249, and the individual publisher web pages in this issue have shifted bylines/titles. |
| `concomm-10841` | C. Edwin Baker | 251 | `2_Baker_272_AutonomyAndFreeSpeech3.pdf` | A Thinker-Based Approach to Freedom of Speech | Autonomy and Free Speech | **Direct printed PDF title page:** `scholarship.law.umn.edu/cgi/viewcontent.cgi?article=1111&context=concomm` (p. 251 heading `AUTONOMY AND FREE SPEECH` and printed author byline) & symposium cross-citations (`27 Const. Comment. 251`). |
| `concomm-11340` | Seana Valentine Shiffrin | 283 | `3_SeanaShiffrin_272_ThinkerBasedApproach3.pdf` | Seana Shiffrin's Thinker-Based Freedom of Speech: A Response | A Thinker-Based Approach to Freedom of Speech | **Direct printed PDF title page:** `scholarship.law.umn.edu/cgi/viewcontent.cgi?article=2005&context=concomm` (p. 283 heading `A THINKER-BASED APPROACH TO FREEDOM OF SPEECH` and printed author byline) & cross-citations (`27 Const. Comment. 283`). |
| `concomm-10368` | Vincent Blasi | 309 | `4_Blasi_272_ResponseToSeanaShiffrin3.pdf` | Individual Autonomy and Free Speech: Editor's Note | Seana Shiffrin's Thinker-Based Freedom of Speech: A Response | **Direct printed PDF title page & archive record:** `scholarship.law.umn.edu/cgi/viewcontent.cgi?article=2125&context=concomm` (p. 309 printed heading and author byline) & Columbia Law Scholarship Archive (`scholarship.law.columbia.edu/faculty_scholarship/2959/`). |

### Rest of Volume 27 checked
- Checked all 39 `concomm` entries in `site-data/articles/articles.js` with `v: 27` (Issues 1, 2, and 3) against PDF filenames, UMN Law Journals Vol. 27 Iss. 2 TOC, and printed PDF title pages for Issue 2 (`article=2080`, `2081`, `2058`, `1340`, `1466`, `1467`, `2065`, `2006`, `1621`, `1387`, `2128`).
- No other shifted titles exist in Volume 27.
- Two minor publisher-cover-vs-PDF-heading spelling differences in Issue 2 match UMN's own published TOC/repository metadata and were left unchanged:
  - `concomm-10877` (Susan H. Williams, p. 399): UMN TOC & repository metadata say `Systematic`; printed PDF heading says `Systemic`.
  - `concomm-10780` (Larry Alexander, p. 439): UMN TOC & repository metadata say `Prior Restrains`; printed PDF heading says `PRIOR RESTRAINTS`.

## Changes made
- `site-data/articles/articles.js`: corrected `t` on `concomm-11061`, `concomm-10841`, `concomm-11340`, and `concomm-10368`; kept `id`, `a`, `fp`, `v`, `y`, `u`, `pdf`, `c`, `tp`, `kw`, `ab` unchanged.
- `docs/data/article-refs.js`: updated `t` for those four IDs.
- `docs/data/art/*.js`: updated `t` in the four own-record shards (`65.js`, `a6.js`, `61.js`, `3a.js`) and in every `_rel` / `_mb` reference to those IDs (50 shard files total; `build_article_shards.py` could not run directly because `numpy` is not installed in this environment).
- Rebuilt non-overlapping article indexes:
  - `docs/data/art-cards/2011-{3,5,6}.js` (`scripts/build_browse.py`)
  - `docs/data/as/*` (`scripts/build_article_search.py`)
  - `docs/data/doctrine-arts/free-speech.js` (`scripts/build_article_shortrefs.py`)
  - `docs/data/seo/a/{3a,61,65,a6}.json` and `docs/browse/articles/{10,21,100,158}/index.html` (`scripts/build_seo.py`)
  - `docs/downloads/articles.csv` (+ `versions.json`, `CITATION.cff`, `docs/data/downloads.js` via `scripts/build_downloads.py`)
- Added `tests/test_concomm_titles.py`.

## Deliberately left for integration / notes
- **Shared search shards (`docs/data/sx/`, `docs/data/rs/`):** Left untouched on this PR to avoid overlapping `#571` (`docs/data/sx/d-2691.js`, `d-2766.js`, `d-3183.js` and `docs/data/rs/`—all four titles remain stale in both `sx` and `rs`, including `"editor"` indexed under `concomm-10368` Blasi instead of `concomm-11061` Carpenter in `docs/data/rs/x-120.js`). At integration after `#571`, run **both**:
  1. `python3 scripts/build_search_v2.py` (rebuilds `docs/data/sx/`)
  2. `python3 scripts/build_research_index.py` (rebuilds `docs/data/rs/`)
  3. `sh scripts/stamp.sh code`
- **Open PR overlap:** `sh scripts/stamp.sh code` updates `docs/index.html` (merged with `origin/main`) and `docs/data/manifest.json`; `docs/index.html` also appears in open PR `#602`.
- **Browser & live checks:** Local browser checks at `1280x800` (desktop) and `390x844` (phone) in light and dark mode ran against a local HTTP server serving `docs/` via headless Playwright/Chromium (see Verification below). Live `https://lexconstitutio.com` could not be checked from this sandbox because external DNS resolution fails (`Temporary failure in name resolution`).

## Verification
- `python3 scripts/build_browse.py`: `59719 articles, 3066 card files; 3 files changed` (`docs/data/art-cards/2011-{3,5,6}.js`).
- `python3 scripts/build_article_search.py`: `59719 articles, 94349 words, 3247 files, 65 MB`.
- `python3 scripts/build_article_shortrefs.py`: `125 doctrines, 1204 articles cited in opinions; 1 files changed` (`docs/data/doctrine-arts/free-speech.js`).
- `python3 scripts/build_seo.py`: updated `docs/data/seo/a/{3a,61,65,a6}.json` and `docs/browse/articles/{10,21,100,158}/index.html` (unrelated pre-existing SEO diffs outside those files were left uncommitted).
- `python3 scripts/build_downloads.py`: updated `docs/downloads/articles.csv` (and `versions.json`, `CITATION.cff`, `README.txt`, `docs/data/downloads.js`, version `2026.12.31`).
- `sh scripts/stamp.sh code`: passed after merging `origin/main` (`stamped v=202701010215`).
- `python3 -m unittest tests/test_concomm_titles.py tests/test_shards.py tests/test_published_index.py`: passed (6 tests, OK).
- `node tests/article-search.cjs`: passed (`42 queries match the full list; 1 need it (ati)`).
- Targeted Node search check on `docs/data/as/` (`"Individual Autonomy and Free Speech" Carpenter`, `"Autonomy and Free Speech" Baker`, `"A Thinker-Based Approach to Freedom of Speech" Shiffrin`, `"Thinker-Based Freedom of Speech: A Response" Blasi`): 4/4 matched the corrected ID and excluded the old shifted ID.
- `node tests/first-view.cjs`: passed (`24 parts, home, case and article drawn`).
- `node tests/style-rules.cjs`: passed (`38 stylesheets, 115 scripts`).
- Local browser check (`http://127.0.0.1` serving `docs/` via headless `/usr/bin/google-chrome` / Playwright at `1280x800` desktop and `390x844` phone in both light and dark modes): all 4 article routes (`#/article/concomm-11061`, `10841`, `11340`, `10368`) rendered their corrected titles with 0 console/page errors and no horizontal overflow. Live `https://lexconstitutio.com` check blocked by sandbox DNS (`Temporary failure in name resolution`).
