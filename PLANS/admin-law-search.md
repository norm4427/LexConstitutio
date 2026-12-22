# One search for administrative law, and who cites what (started Dec 22, 2026)

Storyboard: Administrative law expansion, higher effort items 3 (rulemaking histories and dockets) and 5 (one search and a citation network).

## How it is built
- Workflow "Administrative law search" (admin-law.yml), Wednesdays or by hand. Nothing is committed: pages read `adminlaw/latest.json` on R2,
  which names the newest build's folder. The two newest builds are kept.
- `admin_corpus.py` only reads what other builds publish. The Federal Register list (every final and proposed rule since 1994) is its own.
- `build_admin_cites.py` links a citation only when it names one record. The rules are in its first lines; tests in tests/test_admin_law.py.
- `build_admin_search.py`: six indexes in the format of the opinion search, so the browser ranks them with the same code.

## Known gaps
- Labor board decisions can be found by name only (the Board closes its PDFs to scripts).
- OSHC reporter citations are matched by the docket number printed with them, because the Commission's list has no reporter pages.
- Federal Register citations before 1994 are not linked: the API's lists start that year.
- Law review articles are not in the citation lists: their text is on the owner's PC (see scripts/article_statutes.py).
