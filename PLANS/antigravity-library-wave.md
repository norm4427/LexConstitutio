# Item 37: Next Project Gutenberg library wave

Branch: `antigravity/library-wave` (from `main` at `d0a69c439`)

## Works added (13 works, 32 Gutenberg eBooks, 5,645,025 words, 971 parts)
Checked `docs/data/lib-index.js` first to avoid duplicates (already live: `presidents-early`, `presidents-monroe-jackson`, `presidents-lincoln-johnson`, `woman-suffrage-2`, `thayer-marshall`, `corwin-marshall`). Verified each eBook number, HTML availability, pre-1926 publication year, and Project Gutenberg public-domain notice (`cr=False` on all 32).

| ID | Title | Gutenberg eBooks | Parts | Words | `text_check.py` |
| --- | --- | --- | ---: | ---: | --- |
| `jefferson-memoir` | *Memoir, Correspondence, and Miscellanies, From the Papers of Thomas Jefferson* (1829) | 16781–16784 | 271 | 856,075 | 15 flagged / 4,804 (0.31%) — French diplomatic letters |
| `beveridge-marshall` | *The Life of John Marshall* (1916–1919) | 40388, 40389, 40445, 40533 | 54 | 492,862 | 1 flagged / 5,407 (0.02%) — 1727 colonial indenture |
| `van-buren-parties` | *Inquiry into the Origin and Course of Political Parties* (1867) | 35932 | 12 | 138,559 | 0 flagged / 686 (0.00%) |
| `pound-philosophy-law` | *An Introduction to the Philosophy of Law* (1922) | 32168 | 7 | 48,748 | 0 flagged / 177 (0.00%) |
| `woman-suffrage-1` | *History of Woman Suffrage, Vol. I* (1881) | 28020 | 43 | 443,717 | 1 flagged / 3,745 (0.03%) — Sojourner Truth dialect speech |
| `woman-suffrage-3` | *History of Woman Suffrage, Vol. III* (1886) | 28556 | 50 | 506,583 | 0 flagged / 4,436 (0.00%) |
| `woman-suffrage-4` | *The History of Woman Suffrage, Vol. IV* (1902) | 29870 | 78 | 441,617 | 0 flagged / 5,158 (0.00%) |
| `woman-suffrage-5` | *The History of Woman Suffrage, Vol. V* (1922) | 29878 | 28 | 311,420 | 0 flagged / 2,193 (0.00%) |
| `woman-suffrage-6` | *The History of Woman Suffrage, Vol. VI* (1922) | 30051 | 58 | 313,404 | 0 flagged / 2,253 (0.00%) |
| `presidents-van-buren-buchanan` | *Messages and Papers: Van Buren to Buchanan* (1837–1861) | 11034, 10815, 12464, 12463, 10951, 11125, 11021 | 146 | 826,876 | 0 flagged / 7,586 (0.00%) |
| `presidents-grant-arthur` | *Messages and Papers: Grant to Arthur* (1869–1885) | 13012, 13021, 12318, 12754 | 110 | 409,896 | 0 flagged / 5,513 (0.00%) |
| `presidents-cleveland-mckinley` | *Messages and Papers: Cleveland to McKinley* (1885–1901) | 15863, 13617, 14137, 14446, 13893 | 109 | 812,734 | 0 flagged / 11,581 (0.00%) |
| `presidents-roosevelt` | *Messages and Papers: Theodore Roosevelt Supplement* (1901–1902) | 13891 | 5 | 42,534 | 0 flagged / 419 (0.00%) |

Note:
- Gutenberg `#15863` is Cleveland's First Term (1885–1889) and `#14137` is Cleveland's Second Term (1893–1897), placed in chronological order despite PG's mislabeled part number on `#14137`.
- Left out: Cardozo's *Nature of the Judicial Process* (Wikisource only, per item 37) and Richardson Vol. 10 (`#14584`, prefatory/index/supplement compilation).
- No passages added to the Originalist's Corner.

## Size & repo impact
- `site-data/lib/`: `149M → 184M` (+35 MB uncompressed; uploaded to R2 outside GitHub Pages).
- `docs/data/lib-index.js`: updated with all 13 entries (`docs/` remains well under 1 GB).
- `docs/data/fws-meta.js`: rebuilt via `python3 scripts/build_word_search.py` (GitHub Actions "Site data to R2" rebuilds R2 word-search shards on push).

## Verification
- Verified TOC, first chapter, last chapter, and Beveridge 4-volume balance (`103,763`, `121,299`, `137,245`, `130,555` words) in generated `site-data/lib/<id>.js` and `<id>-<n>.js` files.
- Verified footnote handling: `library_books.py` strips PG HTML footnote blocks cleanly; 12 of 13 works have 0 inline bracket/footnote leaks in sampled chapters, and `jefferson-memoir` preserves Randolph's inline `[* ...]` notes cleanly.
- Verified **not yet visually inspected inside the browser reader**: local `http://localhost:8090` hit the sandbox's `::1` loopback block during Item 35, and new `site-data/lib/` files aren't on R2 until merged. Claude Code / owner should spot-check TOC, first/last chapter, and footnotes in the reader after merge & R2 sync.

## Review, Dec 30 (Claude Code)
Each part was compared with its eBook: nothing but notes, tables of contents, indexes, editor's lives of the presidents and some verse is missing. Fixed:
- None of the works had a place on the library page, so all would have stood under "More founding-era texts". Each now has a shelf and a description.
- Jefferson, vol. I: accents and pound signs were encoded twice in the eBook ("Â£8"); put right for any eBook with that fault. Nine letters carried
  impossible years (1735, 1888, 1818 for 1813 ...), corrected from their place in the series and the city they were sent from. Part names
  are now "July 1785: To John Jay ..." from the letters' own dates, not dates found in their text.
- McKinley's supplement printed the messages of four years under "First Annual Message"; the messages of 1899 and 1900 now have their own parts.
- Taylor and Fillmore are separate; an annual message or inaugural address is dated by its own date line, and no part by a date outside the term.
- Roosevelt's "Message" is his first annual message; the last part of Woman Suffrage V is the whole appendix, not that of chapter III.
