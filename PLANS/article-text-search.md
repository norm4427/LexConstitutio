# Search inside article texts (live Dec 22, 2026)

The search page's "In article text" searches every word of the articles whose licence clearly lets the site copy them. Every other
article stays listed and linked; its text is never copied.

## What qualifies (data/article_licences.tsv lists each one)

| Source | Articles | Why it may be copied |
|---|---|---|
| Constitutional Commentary | 1,170 | its repository marks every article CC BY-NC 4.0 (OAI field dc:rights.license) |
| JSTOR Early Journal Content | 1,638 | published in the U.S. before 1923; JSTOR's cover page allows posting and sharing non-commercially |
| Columbia J. Gender & Law, Columbia J. Race & Law | 48 | CC BY 4.0 on the article's own page |
| Boston College Law Review | 17 | CC BY-NC 4.0 on the article's own page (2024 on) |

Fewer have a text on the site: some have no single text file, and a short note that shares its page with others is left out when
its start or end can't be found.

## Checked and left out

- The repository records of the site's other Digital Commons journals: almost none state a licence. Buffalo's women's law journal and
  the Minnesota Law Review say "In Copyright"; the Wyoming Law Review allows classroom copies only.
- University of Pittsburgh Law Review: CC BY-NC-ND (no derivatives), so left out to be safe.
- Six Cambridge articles (Journal of Law and Religion, Journal of Law and Courts) are CC BY; too few to write a reader for.

## Next, if wanted

- About 1,300 more articles from 1930 or earlier are public domain too, but not in JSTOR's release. HathiTrust and the Digital Commons
  file servers refuse scripts, so they need another source.
- New Constitutional Commentary, Columbia and Boston College articles: rerun `licences`, `fetch`, `build`, then
  build_article_text_search.py.
