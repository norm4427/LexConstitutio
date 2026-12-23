# Private copies of the free article versions (Dec 23, 2026)

For the owner's own analysis (his request, Dec 22). `scripts/article_copies.py` plans, downloads, lists and bundles them under
`data/raw/article_copies/`, which git ignores. The files are never put on the site, on R2 or in this repository.

## Where the articles stand (59,719 in the index)

`python scripts/article_copies.py plan` prints the current split. On Dec 23, 2026, in rounded numbers:

| Group | Articles | Route |
|---|---|---|
| Journal sites that serve scripts | about 3,000 | `fetch` |
| Stanford Law Review | 287 | `fetch --host www.stanfordlawreview.org` (and `review.law.stanford.edu`): robots.txt asks for 10 minutes between requests, so two days |
| Digital Commons repositories | 42,000 | their PDF files answer scripts with a bot check. CORE's texts (`core_harvest.py`, needs CORE's key: in .keys.env on the PC, a network secret in the cloud), then, on the PC, `wayback` |
| No free copy known (JSTOR, DOI or Scholar link only) | 7,000 | none |
| Harvard Law Review, HathiTrust, Yale's openYLS, eScholarship, SSRN, Boston College, Southern California | 3,000 | none: bot check, 403 or robots.txt |
| Free page, but no file on it | 2,700 | none |

## Done

- Dec 23, 2026: 2,533 articles from journal sites (`article_copies.py`) and 30,261 texts from CORE (`core_harvest.py`, 55,596
  articles looked up; 15,460 of the texts are for articles never read before). Together 32,794 of the 59,719 articles. list.csv and
  core-list.csv match each file to its article.
- In all but 33 of the CORE texts at least 70% of the title's words are in the first pages. The 23 under 40% are other pieces and are
  left out of the list and the zips.

## Notes

- The cloud can't reach web.archive.org (the connection is reset), so `wayback` is written but untested; run it on the PC.
- CORE gives no full text without a key, and its own download pages have a bot check. The key allows about 150 requests in five
  minutes; going over blocks every request for five more, and each request made meanwhile starts the wait again. Twenty titles go in
  one search. Its answers leave out some texts it has; `core_harvest.py` asks for those by number at the end.
- `core_harvest.py --unread` leaves out the articles whose footnotes were read before: their texts are probably on the PC already.
- "Footnotes read before" in list.csv comes from docs/data/ft. `fulltext_cites.py` read many of those articles without keeping the
  text, so it marks a possible duplicate only.
- Archive.org scans of the Harvard Law Review are whole issues; list.csv gives the printed page where the article starts.
- list.csv gives the share of the title's words found in the file's first pages. Under about 0.7, check the file by hand; 0 with little
  text means a PDF of page images.
- yalelawjournal.org's robots.txt allows copying but reserves AI training (`ai-train=no`).
- JSTOR: the terms ban automated and bulk downloads, signed in or not. Its Text Analysis Support service gives the scanned text (no
  PDFs) of chosen articles for a non-commercial research project, on request, with deletion when the project ends.
