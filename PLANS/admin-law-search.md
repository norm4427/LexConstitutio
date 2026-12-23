# One search for administrative law, and who cites what (started Dec 22, 2026)

Storyboard: Administrative law expansion, higher effort items 3 (rulemaking histories and dockets) and 5 (one search and a citation network).

## How it is built
- Workflow "Administrative law search" (admin-law.yml), Wednesdays or by hand. Nothing is committed: pages read `adminlaw/latest.json` on R2,
  which names the newest build's folder. The two newest builds are kept.
- `admin_corpus.py` only reads what other builds publish. The Federal Register list (every final and proposed rule since 1994) is its own.
- State boards are in `STATE_SETS`: a set with no index.json on R2 is left out. A new one also needs its name in `AG` and `STATE` in app-admin-search.js.
- `build_admin_cites.py` links a citation only when it names one record. The rules are in its first lines; tests in tests/test_admin_law.py.
- `build_admin_search.py`: six indexes in the format of the opinion search, so the browser ranks them with the same code.
- Rulemaking pages (`app-rulemaking.js`) read dockets, comment counts and supporting documents from the Federal Register API's `dockets`
  field, because Regulations.gov refuses the cloud. Comments are linked, never copied. FCC dockets link to the FCC's own system.

## Rulings on regulations (verified by hand)
- The workflow's artifact `admin-cites` holds `treatment.json`: every passage in which a court's own opinion seems to decide a
  regulation's validity. Read it, open the opinion where the passage is not plain, and add only real rulings to `data/reg_treatment.json`.
- Leave out: arguments of the parties, dissents, stays and injunctions pending appeal, rulings on one person's case, state regulations,
  and rulings later reversed or vacated. When Congress or a later court changed the result, say so in `later`.
- Then `python scripts/reg_treatment.py build`, which refuses a quotation that is not in the opinion.

## Known gaps
- Labor board decisions can be found by name only (the Board closes its PDFs to scripts).
- OSHC reporter citations are matched by the docket number printed with them, because the Commission's list has no reporter pages.
- Federal Register citations before 1994 are not linked: the API's lists start that year.
- Law review articles are listed for CFR parts only, from the 13,615 with a free full text on the owner's PC
  (`article_statutes.py cfr`, run there; docs/data/stat-art/c-*.json). Agency decisions and Federal Register rules cited in
  articles are not linked yet.
