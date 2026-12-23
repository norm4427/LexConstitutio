# Private copies of the free article versions (Dec 23, 2026)

For the owner's own analysis (his request, Dec 22). `scripts/article_copies.py` plans, downloads, lists and bundles them under
`data/raw/article_copies/`, which git ignores. The files are never put on the site, on R2 or in this repository.

## Where the articles stand (59,719 in the index)

`python scripts/article_copies.py plan` prints the current split. On Dec 23, 2026, in rounded numbers:

| Group | Articles | Route |
|---|---|---|
| Journal sites that serve scripts | about 3,000 | `fetch` |
| Stanford Law Review | 287 | `fetch --host www.stanfordlawreview.org` (and `review.law.stanford.edu`): robots.txt asks for 10 minutes between requests, so two days |
| Digital Commons repositories | 42,000 | their PDF files answer scripts with a bot check. On the PC: CORE's texts (`core_harvest.py`, needs the key in .keys.env), then `wayback` |
| No free copy known (JSTOR, DOI or Scholar link only) | 7,000 | none |
| Harvard Law Review, HathiTrust, Yale's openYLS, eScholarship, SSRN, Boston College, Southern California | 3,000 | none: bot check, 403 or robots.txt |
| Free page, but no file on it | 2,700 | none |

## Notes

- The cloud can't reach web.archive.org (the connection is reset), so `wayback` is written but untested; run it on the PC.
- CORE's public API gives no full text without a key, and its own download pages have a bot check.
- "Footnotes read before" in list.csv comes from docs/data/ft. `fulltext_cites.py` read many of those articles without keeping the
  text, so it marks a possible duplicate only.
- Archive.org scans of the Harvard Law Review are whole issues; list.csv gives the printed page where the article starts.
- list.csv gives the share of the title's words found in the file's first pages. Under about 0.7, check the file by hand; 0 with little
  text means a PDF of page images.
- yalelawjournal.org's robots.txt allows copying but reserves AI training (`ai-train=no`).
- JSTOR: the terms ban automated and bulk downloads, signed in or not. Its Text Analysis Support service gives the scanned text (no
  PDFs) of chosen articles for a non-commercial research project, on request, with deletion when the project ends.
