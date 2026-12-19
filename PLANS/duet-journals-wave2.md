# Duet stream: journal gap list, wave 2 (Dec 19, 2026)

Branch `duet/journals-wave2` (scripts, list, notes); article data on `duet/journals-wave2-data`. Storyboard content track,
item 3; owner's decision 1 (high impact first, then be ready for the rest). Follows PLANS/duet-journal-gap.md (wave 1, PR #42).

## What this branch does

- Wave 2 of `ops/journal-gap.csv` is the 29 core specialist journals (constitutional law, public law, legislation,
  law and politics, civil rights, federal courts). Each now has a route in `scripts/journal_gap.py` `ROUTES`, and
  `journal_gap.py --apply 2` added the 19 harvestable ones to `scripts/sources_new.tsv`:
  - **OpenAlex (7, harvested here):** American Journal of Jurisprudence (`ajj`), Supreme Court Economic Review (`scer`),
    Penn Journal of Constitutional Law (`pajcl`), Saint Louis U. Public Law Review (`slupl`), Texas Review of Law & Politics
    (`trolp`), U. St. Thomas Journal of Law & Public Policy (`stjlpp`), Journal of Law & Politics (`jlpol`). All have at least
    `OA_MIN` (100) OpenAlex works; the Digital Commons copy, where there is one, stays in `site_route`.
  - **Digital Commons OAI (7, for the PC):** Washington U. Jurisprudence Review (`wujur`), First Amendment Law Review
    (`falr`), NAALJ journal (`naalj`), Seton Hall Legislative Journal (`shlj`), Alabama C.R. & C.L. Law Review (`acrcl`),
    Cardozo Public Law, Policy & Ethics Journal (`cplpej`), Hamline Journal of Public Law & Policy (`hamjpl`).
  - **WordPress (5, for the PC):** Harvard Journal on Legislation (`hjl`), NYU Journal of Legislation & Public Policy
    (`nyujlpp`), Federal Courts Law Review (`fclr`), Georgetown Journal of Law & Public Policy (`gjlpp`), Kansas Journal of
    Law & Public Policy (`kjlpp`).
  - **No route yet (10):** Constitutional Law Journal, Texas J. on Civil Liberties & Civil Rights, Stanford J. of Civil
    Rights & Civil Liberties, Administrative Law Journal (American University), George Mason Civil Rights Law Journal,
    Cato Supreme Court Review (cato.org pages only), Mid-Atlantic J. on Law & Public Policy, Syracuse J. of Legislation &
    Policy, Temple Political & Civil Rights Law Review, Texas Administrative Law Journal. Under 100 OpenAlex works (most have
    none) and no Digital Commons or WordPress archive found.
- How routes were checked: Digital Commons sets from OpenAlex's landing pages (`--openalex` proposes them) or a web search
  that shows the repository's `/<set>/volN` pages; WordPress sites from a web search showing `?p=` or dated post addresses.
  The cloud cannot open these hosts, so the PC confirms each on its first harvest (a 403, login or bot check there means drop
  the journal and say so). `web.archive.org` is also refused from the cloud (only `archive.org` is allowed), so no Wayback
  copies were used.

### Script changes

- `journal_gap.py`: **stable waves.** Rerunning the list after `--apply 1` dropped the 20 wave-1 journals (now in
  `sources_new.tsv`) and shifted every later wave (215 rows became 195, and wave 1 took in wave 3's journals). Rows listed in
  an earlier run now keep their rank and wave; journals new to the list go after the last wave. `--openalex --wave N`
  refreshes only wave N's OpenAlex figures (so a harvested wave's figures do not move). `NOT_OPENALEX`: the name search had
  matched "Administrative law journal" to a Korean journal (S4210218795); it is now kept off OpenAlex. `OPENALEX_IDS` adds
  Seton Hall Legislative Journal's later title (S5407042570). Only `score` moved outside wave 2 (percentiles recomputed).
- `openalex.sh`: `ALL` list. For the seven wave-2 OpenAlex journals every work is fetched, not only the con-law topics,
  because the whole journal is in scope; `build.ps1` / `build_new_openalex.py` still apply the constitutional-law test.
- `build.ps1` `$conlawJournals` and `local_llm_relevance.py` `SPECIALIST`: add `pajcl` and `falr` (every article is
  constitutional law, as for Duke's journal and Constitutional Commentary).
- `build_crosslinks.py`: Bluebook keys for the 19 routed wave-2 journals (e.g. `U. Pa. J. Const. L.`, `Tex. Rev. L. & Pol.`,
  `First Amend. L. Rev.`, `Geo. J.L. & Pub. Pol'y`), so footnotes already indexed link to the new articles.
- README "Additional journals": count (78) and the two new options.
- The citation-count fix from #42 (`merge_new.py`, `ct`) is untouched; checked: no record in the merged file has a string `c`.

## Harvest (cloud)

`bash scripts/openalex.sh ajj scer pajcl slupl trolp stjlpp jlpol && perl scripts/openalex_flatten.pl &&
python scripts/build_new_openalex.py ajj scer pajcl slupl trolp stjlpp jlpol && python scripts/merge_new.py`

- OpenAlex: 18 pages, 2,926 works. Build kept 928. Merge added **768 articles** (42,484 in `articles.js`, was 41,716); 160 wait
  for the local-LLM relevance check; 8 years corrected from the volume.
- Per journal: Penn J. Const. L. 587, Am. J. Juris. 58, SLU Public Law Review 57, Texas Rev. L. & Pol. 34, St. Thomas JLPP 16,
  Supreme Court Economic Review 11, J.L. & Pol. 5. Waiting: Texas Rev. 49, SCER 38, AJJ 32, SLU 28, St. Thomas 10, JLP 3.
- Size: `articles.js` +0.63 MB raw (35.65 to 36.28 MB), about +0.22 MB gzipped.

## Where the data is

The repository is over GitHub Pages' 1 GB limit, so this PR changes no file in `docs/`. Branch `duet/journals-wave2-data`
(from this branch) holds:
- `docs/data/articles.js` with the 768 articles merged (main's copy as of 4a1e2ff plus wave 2);
- `data/raw/new_articles.js` (force-added; `data/raw/` is ignored) — the wave-2 build, which the PC's relevance check and
  any re-merge need.

## Left for the PC / Claude Code

1. **Integrate the 768 articles.** If main's `articles.js` has not changed since 4a1e2ff, take it from the data branch:
   `git checkout origin/duet/journals-wave2-data -- docs/data/articles.js`. Otherwise re-merge on main's copy:
   `git show origin/duet/journals-wave2-data:data/raw/new_articles.js > data/raw/new_articles.js && python scripts/merge_new.py`
   (re-runnable; the PC's full `build.ps1` on `sources_new.tsv` also works and replaces these records without duplicates).
   Then `python scripts/build_crosslinks.py`, `fulltext_cites.py build`, `site_stats.py`, `build_seo.py` (article pages),
   `sh scripts/stamp.sh`, `python scripts/fix_text.py`. If `articles.js` moves to R2 (storyboard item 1b), merge there instead.
2. **Relevance check** for the 160 waiting records: `python scripts/local_llm_relevance.py` then `python scripts/merge_new.py`.
3. **Own-site harvest** (12 journals; rows are in `sources_new.tsv`):
   `SOURCES=scripts/sources_new.tsv bash scripts/harvest.sh wujur falr hjl naalj shlj nyujlpp acrcl cplpej hamjpl fclr gjlpp kjlpp`,
   then `build.ps1` on `sources_new.tsv` and `merge_new.py`. WordPress REST roots to confirm: Harvard JOL may sit under
   `journals.law.harvard.edu/jol/wp-json`, Georgetown under `www.law.georgetown.edu/public-policy-journal/wp-json`.
4. The 10 journals with no route need a site scraper per platform (for example cato.org's pages for the Cato review), a
   lower `OA_MIN`, or a check whether a law-school repository holds them.
5. Waves 3 to 8 (156 journals) are listed with ranks; `python scripts/journal_gap.py --openalex --wave 3` and route checks
   start the next one.

## Counts

Wave 2: 29 journals; 19 routed (7 OpenAlex harvested, 7 OAI and 5 WordPress for the PC); 10 no route. 768 articles added on
the data branch, 160 waiting for the relevance check. PR adds no data to `docs/`.
