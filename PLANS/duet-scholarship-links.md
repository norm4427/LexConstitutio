# Article-to-article citations from reference lists (Duet, Dec 18 2026)

_Written by Claude (AI) in Claude Duet for review. Storyboard item: link law review articles in the journal library to the
library articles they cite, and show "Cited by"._

## What it does

- Article pages get a new block under the footnote links: **Cites (from its reference list)** and **Cited by (from
  reference lists)**. It lists only library articles that the footnote links (`docs/data/ft/`) don't already show, six at
  a time with a "Show N more" button, and credits OpenAlex. It loads `docs/data/oa-refs.js` only when an article page opens.
- `docs/data/oa-refs.js` is `window.OA_REFS={"asof":"2026-12-18","r":{citingId:[citedIds]}}`, **83.8 KB**, so it is
  committed on this branch (no data branch or R2 needed). "Cited by" is built in the browser by reversing the map.
- Numbers from this run: **3,884 links**; **2,104 citing articles**; **2,441 cited articles**. Where both articles have
  free full text, 1,927 of 2,740 links (70%) are also in the footnote links, which is the main check on accuracy.

## How it was built (`scripts/oa_article_refs.py`)

1. `fetch`: every OpenAlex work in the 33 wave-1 journals of `scripts/oa_refs_sources.tsv` (the high-impact list from
   `openalex.sh`): 136,087 works, 12,265 with reference lists. Without an API key OpenAlex allows page paging only up to
   10,000 results, so the script splits each journal by year ranges. No key or account was used.
2. `refs`: looks up the 30,615 referenced works outside those journals (100 ids a request); 784 match the library.
3. `citers`: for 50 matched works at a time, OpenAlex works that cite them in law (subfields 3308, 3320, 3312, 2002),
   leaving out SSRN and the bepress Legal Repository. 54,951 citers seen, 549 match library articles in other journals.
4. `build`: matches works to library articles by normalized title (or main title before a colon), year within one, same
   volume where both have one, same journal for journal works and a shared author surname for the rest. Book reviews and
   Court-cited stubs are left out. Then filters:
   - links to an article more than a year newer than the citing one are dropped (4);
   - **working-paper series lists**: OpenAlex gives some University of Chicago papers a "reference list" that is really the
     law school's working-paper series (mostly SSRN/bepress records near the paper's own year). 17 such lists are dropped
     whole; 58 lists that start with real references and end with a series list keep only references more than three
     years older than the paper (some real recent references are lost there);
   - two articles whose lists share at least 5 targets with Jaccard over 0.45 are both dropped (7 lists, 57 links).
   `--sample N` prints random links that aren't in the footnotes; the 25 checked at the end all looked right.

## Not checked

- Desktop and phone widths, light and dark themes in a real browser (only jsdom: the block renders for colr-18205 and
  mlr_mich-1646, and "Show more" works).
- The 30% of links not in footnotes beyond samples (about 60 checked by hand over the run). Expect some false links from
  same-title articles and from reference lists OpenAlex got wrong.
- Wave 2 journals (the rest of the 490) haven't been fetched.

## Steps for integration (Claude Code)

- `docs/index.html` only changes by the version stamp; it will conflict with other PRs. Take main's copy, then run
  `sh scripts/stamp.sh` and `python scripts/fix_text.py` last (`build_asof.py` wasn't run here).
- `data/raw/oa_refs/` (the cache, about 33 MB) isn't committed. Re-running needs about 2,000 OpenAlex requests:
  ```
  python scripts/oa_article_refs.py fetch
  python scripts/oa_article_refs.py refs
  python scripts/oa_article_refs.py citers
  python scripts/oa_article_refs.py build --sample 25
  node tests/oa-refs.cjs
  ```
- Wave 2 (more journals): `python scripts/oa_article_refs.py sources` writes `data/raw/oa_refs/sources_proposed.tsv`
  (exact name matches only); check it, append rows to `scripts/oa_refs_sources.tsv`, then run the commands above. The
  cached journals aren't fetched again.
- Re-run `build` after new articles are merged, so new library articles can match.
