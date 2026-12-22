# Library content review (December 2026)

What the review added to the library and the Originalist's Corner, what it left out, and what could come next.

## Added

62 works, about 8.8 million words, all public domain or CC0. Defined in `scripts/library_additions.py`, built by
`scripts/library_books.py`. 40 passages from them (17 new sources) were added to the Corner's topics through
`scripts/corner_curated.json`. Most of the 62 come from Project Gutenberg; the collections of pamphlets and trials come from the
Text Creation Partnership (CC0).

- Before the Revolution: Glanville, the Five Knights' Case, Penn and Mead, Sidney's trial, jury tracts, Henry Care, Roger
  Williams, toleration tracts, Milton's *Tenure*, colonial-rights pamphlets, dissenters on conscience, Burgh, Sullivan.
- Founding and early republic: Samuel Adams, Benton's *Abridgment* (1789-1813), early cases on judicial power, the Sedition Act,
  Fries, the Pennsylvania impeachments, Chipman, Sharp on the militia, pamphlets of 1784-1797, antislavery arguments 1783-1793.
- Later: Richardson's *Messages and Papers* (Washington to Jackson, Lincoln and Johnson), the Peace Conference of 1861, the
  Lieber Code, the 39th Congress, Ida B. Wells, Robert Smalls, Susan B. Anthony's trial, woman suffrage, Apess, Jackson's
  *Century of Dishonor*, Holmes, Warren and Brandeis, Thayer, Corwin, Beard, Chafee.

## Left out

Too many unreadable spots in the transcription (marks per 1,000 words; the works added have about 5 or fewer):

| Work | Marks |
|---|---|
| Walwyn, *Toleration Justified* | 25 |
| Filmer, *Patriarcha* (his Freeholder tracts volume: 6.7) | 24.7 |
| Addison's charge on the Alien Act | 12.8 |
| Hamilton, *The Farmer Refuted* | 12.8 |
| *An Agreement of the People* | 10.8 |
| Parker, *The Case of Shipmony* | 10.3 |
| Dickinson, *Essay on the Constitutional Power of Great Britain* | 7.5 |

Other reasons:

- Fortescue (1567 translation) and Smith's *De Republica Anglorum*: period spelling too hard to read or search.
- Selden's *Table-Talk*: only marginally constitutional.
- Burgess, *Reconstruction and the Constitution*: the text does not divide into chapters cleanly, and the history is outdated.
- The Virginia Company charters booklet (1957) and Smith's *Powers of the President* (1960): rights uncertain.
- Corwin's 1952 annotated Constitution: superseded by the *Constitution Annotated*, already in the library.
- State constitutions of 1797 (16 states): covered elsewhere on the site.
- Cooley, Pomeroy and Reconstruction debates parts 7-13: added separately at the same time, proofread by hand
  (`PLANS/duet-reconstruction-text.md`).

Sources not used: founders.archives.gov (bot check), the Liberty Fund and HathiTrust (refused with 403), Wikisource (rate limited
during the review, not refused).

## Possible next wave

Jefferson's *Memoir, Correspondence and Miscellanies* (Gutenberg 16781-16784), Beveridge's *Life of John Marshall* (40388, 40389,
40445, 40533), Van Buren on political parties (35932), Pound (32168), the other volumes of *History of Woman Suffrage* and of
Richardson's *Messages*, and Cardozo's *Nature of the Judicial Process* (Wikisource).

## Word search

The word search of founding-era texts (`build_word_search.py`) reads new works by itself. Its 57 MB of index files are not in git:
after a push, the "Site data to R2" workflow rebuilds and uploads them when `docs/data/fws-meta.js` names a new version. So after a
library change, run `build_word_search.py` and commit `fws-meta.js`.
