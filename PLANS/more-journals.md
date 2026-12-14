# More journals (Major Project, go-ahead Dec 14)

Goal (owner, Dec 13): constitutional law articles from journals beyond the ones on the site, with every feature the existing
articles have: citation counts, cited-by links, case and doctrine links, summaries, free-copy links, author pages, search.
Only sourced, free-to-reuse material; link out where a license is unclear; never re-host in-copyright articles.

## What already exists (checked Dec 14)

- **Nov 13 harvest.** `scripts/sources_new.tsv` lists 39 more journals (28 Digital Commons via OAI-PMH, 4 WordPress,
  7 OpenAlex). The harvest ran on the PC and `build.ps1` kept 13,879 articles as constitutional law
  (`data/raw/new_articles.js`). `merge_new.py` then let in only "high-impact" ones (OpenAlex citations at the 75th
  percentile of the index for their decade), and `cite_lookup.py` had only looked up 1,080 titles (no OpenAlex key then).
  Result: about 750 articles live, mostly from the OpenAlex journals; 31 journals have 0 or 1 article on the site.
- **Codex, Dec 13.** `scripts/import_journals.py` + `data/journal-expansion.json`: a hand-reviewed path for open-access
  articles with an explicit license. Six CC BY articles from the Journal of Law and Religion and the Journal of Law and
  Courts (Cambridge) are live. Keep it for small open-access journals; it does not scale to thousands.
- **Court-cited stubs.** 1,847 `ct-` records for articles the Court cites in journals outside the index (`x-` journals,
  no abstract, Scholar link). New journals should absorb the matching stubs so there is one record per article.

## Journals

Wave 1 (now): the 39 already harvested. Digital Commons journals: Duke J. Const. L. & Pub. Pol'y, Notre Dame J. Legislation,
ND J. Law, Ethics & Pub. Pol'y, Cornell J. L. & Pub. Pol'y, BYU J. Pub. L., Mich. J. Race & L., Minn. J. L. & Inequality,
North Carolina, Florida, Georgia, Indiana, Maryland, Cardozo, Pepperdine, Case Western, Catholic U., Florida State, Brooklyn,
Missouri, Kentucky, Colorado, Louisiana, Seton Hall, Loyola L.A., Miami, Marquette, American U., Hofstra. WordPress: Harvard
CR-CL, Harvard L. & Pol'y Rev., Illinois, Southern California. OpenAlex: Supreme Court Review, Harvard JLPP, Washington,
Utah, SMU, Law & Contemporary Problems, J. Crim. L. & Criminology.

Wave 2 (after wave 1 is live): specialist and widely cited journals still missing, checked one by one for a harvestable
source (Digital Commons OAI, WordPress API, OpenAlex/Crossref) before adding: e.g. U. Penn J. Const. L., Georgetown JLPP,
Texas Rev. L. & Pol., Seton Hall Circuit/Const., Boston U., Iowa, Ohio State, Wisconsin, Washington U., GW, Emory's
specialist journals, plus Cambridge/OUP open-access journals through Codex's reviewed path.

## How each feature is produced

| Feature | How | Claude usage |
|---|---|---|
| Records, abstracts | OAI / WordPress / OpenAlex metadata already harvested; author-written abstracts, same as the current index | none |
| Con-law relevance | Already filtered by `build.ps1`. 9,202 of 13,879 match on title or are from specialist journals; the other ~4,700 got in on abstract keywords only, so the local model checks those (yes/no with a quoted reason), dropped when unsure | spot-check 30 |
| Citation counts | `cite_lookup.py` with the OpenAlex key (title + year + shared surname), then DOI/Crossref for misses. Book reviews get no count. Running now | none |
| Cited-by and works cited | `fulltext_cites.py`: footnote citations from free full texts (CORE texts, Wayback raw copies of the Digital Commons PDFs, journal sites). Add the 39 journals' Bluebook abbreviations to `build_crosslinks.ABBR`, so the 27,795 existing articles' footnotes also link to the new ones | scripts + spot-check |
| Case links | `build_crosslinks.py` (case names and U.S. Reports cites in abstracts and footnotes) | none |
| Doctrine links, topics | `build.ps1` topic rules, then `build_doctrines.py` | none |
| Summaries | author abstract; where none, the local-model summary from the CORE text, labelled AI (`local_llm_abstracts.py`) | none |
| Free copies | the journal's own repository page/PDF (link out); Wayback raw copy for the in-site viewer (approved exception); nothing re-hosted on R2 | none |
| Author pages | `merge_authors.py`, `author_openalex.py`, `build_authors.py` | none |
| Search, counts, blurbs | `site_stats.py`, search index rebuilds; journal counts computed from data | none |

## Order

1. Citation counts for all 13,879 (running Dec 14; under an hour on the key).
2. Local-model relevance check on the ~4,700 abstract-only matches (about 35 GPU hours at ~135/h; queued behind current jobs).
3. Merge into `articles.js` under the rule the owner picks (below), absorbing matching `ct-` stubs; authors; topics; doctrines.
4. Full texts: CORE first (key expires about Dec 29), then Wayback raw PDFs; `fulltext_cites.py fetch/build` for cited-by.
5. AI summaries for articles without an abstract (local model, after the relevance check).
6. Stamp, fix_text, preview check at desktop and phone width (Articles list, a new article page, an author page, a case page
   Citations tab), push. Then wave 2.

## Usage estimate

Claude work is scripting, spot-checks and preview checks: about 8-12% of a week for wave 1 (weekly usage 31% on Dec 14, budget
80%). Bulk reading and writing runs on the local model; OpenAlex/CORE/Wayback fetches run as detached jobs on the PC.

## Open decision

Inclusion rule: all constitutional-law articles from these journals (as for the 44 journals already indexed) or only the
high-impact ones (the Nov 13 rule).
