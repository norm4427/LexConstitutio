# Search v2: design note

Owner's request (Dec 13, 2026): research how search engines capture what a person means, then build a new search algorithm for the site, accuracy first. The trigger: searching "Karoline Leavitt" did not show the case that names her.

The record and opinion indexes shipped on main. The full-text manifest reports 13,948 Supreme Court and 106,344 appeals decisions as of December 13, 2026.

## 1. Why "Karoline Leavitt" found nothing

The old search (`app-search.js` over `search-index.js` and `caseindex.js`) had four gaps, all confirmed by running it in Node:

1. Court of appeals decisions were not in the search at all. *Ateba v. Leavitt* (D.C. Cir. 2025, 133 F.4th 114) is one.
2. Only case names were searched: no judges, no counsel, no party initials ("AP" for Associated Press).
3. No F., F.2d, F.3d or F.4th citations and no appeals docket numbers, so "133 F.4th 114" and "24-5004" also found nothing.
4. No text inside the opinions, so a person named only in an opinion could never be found.

## 2. What the research says, and what was taken from it

| Question | What the literature finds | What the site now does |
|---|---|---|
| Ranking words | BM25 is still the strongest simple ranker, in legal case retrieval too (Rosa et al. 2021). BM25F scores each field (party, judges, counsel) on its own length (Robertson & Zaragoza 2009). BM25+ fixes long-document bias (Lv & Zhai 2011). Lucene's idf avoids negative weights (Kamphuis et al. 2020). | BM25F over record fields, with BM25+ and Lucene idf. |
| Several words | Results holding all the rare words should beat results holding many common ones; words near each other matter (Metzler & Croft 2005, sequential dependence). Product search engines use the same order of tie-breakers: typos, words matched, proximity, field, exactness, popularity (Algolia, Meilisearch docs). | Score multiplied by the square of the idf-weighted share of the query matched; proximity and phrase bonuses; exact-name bonus; a small popularity prior. |
| Names | Dense (embedding) search misses rare names that word search finds easily (Sciavolino et al. 2021; BEIR, Thakur et al. 2021). Name matching needs initials, surnames and spelling variants (Christen 2006). | Word search stays the core. Party initials are indexed. A surname alone matches a person. Party order ("A v. B" or "B v. A") is checked. |
| Typos | Edit distance with a frequency prior (noisy channel; Brill & Moore 2000), made fast with candidate filtering (SymSpell, Garbe). | One edit for 4-7 letters, two for 8+, only for words that are not already common; a letter-set filter makes it fast (1-5 ms). |
| Citations and dockets | Legal citations follow fixed patterns that a parser should recognize before word search (eyecite, Cushman et al. 2021). | U.S., S. Ct., L. Ed., F. (all series) and F. App'x citations, docket numbers, U.S.C. sections and constitutional clauses are recognized first and matched exactly. |
| Intent | A query is a name lookup, a topic search or a "go to" (Broder 2002). | A "best guess" card appears only when one result clearly wins (rules in `pickBest`); otherwise the grouped list. |
| Big text index on a static site | Impact-ordered lists cut at a fixed length ("champion lists", Manning et al. 2008 ch. 7; Anh & Moffat 2005; Lin & Trotman 2015) let a client fetch only a small part per word. Pagefind does chunked static indexes. | The opinion-text index stores a quantized BM25 weight per (word, opinion), lists sorted by weight and cut at 2,500 opinions, hashed into files that load on demand from R2. |
| Combining methods | Reciprocal rank fusion is a robust way to merge word and meaning search (Cormack et al. 2009; Bruch et al. 2023). | Not used in the main search box (names dominate there, where meaning search is weak). The research assistant (`#/ask`) already has meaning search; fusing it with this word search there is a sensible later step. |
| Tuning | Coordinate ascent on a fixed query set (Metzler & Croft 2007); judge on held-out queries (nDCG, Järvelin & Kekäläinen 2002). | `scripts/search_eval.js --tune`, with a 100-query tuning set and a 60-query held-out set written before the first run. |

## 3. Record search (`docs/app-search.js`, `scripts/build_search_v2.py`)

One index over 136,812 records: Supreme Court cases, court of appeals decisions, justices, appeals judges, statutes, clauses, guides, corner pages, books, library works and authors.

- **Fields**: first party, second party, other names, people (judges, counsel, panel), and exact keys (citations, dockets, years, courts, statutes).
- **Index files** (`docs/data/sx/`, about 31 MB, rebuilt in about 10 s): 512 hashed posting files, a front-coded vocabulary, and display blocks. Only the files a query needs are loaded.
- **Score**: BM25F + BM25+ per word, times coverage squared, plus proximity, phrase, exactness and side-alignment bonuses, times the record's prominence. Scaled to 0-100; the best-guess card needs a clear margin.
- **Weights** are in `T` at the top of the ranking code; `search_eval.js --tune` re-fits them.

## 4. Search inside opinions (`docs/app-search-text.js`, `scripts/build_fulltext_index.py`)

Shown as "In opinion text" on the results page, under the record results.

- **Corpus**: every opinion the site can show: `docs/data/op/` and `data/raw/op_r2/` (Supreme Court, about 14,000) and `data/raw/circuits/shards/` (courts of appeals, about 106,000).
- **Index**: per (word, opinion), a BM25 weight quantized to 31 levels and the first three places the word occurs (part and paragraph). Lists are sorted by weight and cut at 2,500 opinions; the browser knows each word's true count, so an opinion outside a cut list counts as "may contain it" with the right probability. Common legal phrases ("qualified immunity", "freedom [of] speech") get lists of their own, chosen from a sample.
- **Results** are ranked by the summed weights, coverage of the query, same-paragraph proximity and prominence. The opinion tab checks up to 12 decisions at a time against the original text and shows one matching passage per decision. “Check more opinions” advances through the ranked candidates. The check count refers only to loaded decisions. A term's capped list can miss relevant decisions even after the final batch.
- **Opinion search** opens the existing “In opinion text” tab at `#/search?type=mention&court=scotus`. Filters cover court, author, opinion type and inclusive decision dates (year or YYYY-MM-DD). If only a year is known it must fall entirely inside the range. The Supreme Court Database writer flags in `votes.js` prioritize likely matches when available. The text check still requires a matching byline for an author filter. Author and type apply to the specific opinion containing the match. Some scans have incomplete author names.
- **Exact phrases and proximity** use the original word sequence, retaining common words, ignoring capitalization and punctuation between words. `"freedom of speech" NEAR/5 press` requires at most five word positions from the closest phrase endpoint to the other term, in either order, within a single paragraph. Distances range from 1 to 100. Quoted and proximity clauses are mandatory and disable spelling substitutions. Unquoted words retain the existing ranking behavior. Searches need at least one indexed content word.
- **Reader links** use the verified quotation and opinion ID for unique Supreme Court body text, with the existing paragraph link as a fallback. Footnotes retain their own source index and paragraph within the note (`fn`, `fp`, both zero-based).
- **Further coverage** should first test circuit author and date coverage against the original court records, then add article search only where full-text indexing and displaying excerpts are licensed. Keep a per-work rights record and source link, exclude uncertain licenses and verify snippets against the eligible text before enabling article results.
- **Spelling**: a word no opinion contains is swapped for the record search's correction when one is within two edits ("Brandenberg" becomes "brandenburg").
- **Hosting**: built on the owner's PC, uploaded to R2 (`r2:opinions/search/optext/`) like the other opinion files. Until `docs/data/optext-meta.js` exists, the section simply does not appear.

## 5. Results

Measured in Node with the real page code (`scripts/search_eval.js`).

| Test | Old search | New search |
|---|---|---|
| 60 held-out queries: right result first | 72% | 93% |
| Held-out: right result in the top five | 81% | 98% |
| Held-out: best-guess card wrong | 18% | 2% |
| Held-out: MRR | 0.754 | 0.953 |
| 100 tuning queries: right result first | 69% | 100% (tuned on these, so expect less in use) |
| "Karoline Leavitt", "Caroline Leavitt", "133 F.4th 114", "24-5004", "AP v. Budowich" | nothing | *Ateba v. Leavitt* first |

Every record searched by its own title (300 random per kind): it comes first 93-100% of the time for cases, appeals decisions, justices, judges, authors, statutes, clauses, books and works, and 75-81% for guides and corner pages (many share a title with a clause or another page). It is in the top five 99-100% of the time for every kind.

Opinion text, 30 queries of words remembered from an opinion, run on the 763 opinions stored in the repo: the source opinion comes first 77% of the time and in the top five 93%. With the list cut set to the same share as the full corpus will have, the top five stays at 97%. Those measurements predate the full index and the exact passage checks.

Remaining misses in the held-out set: three cases named *Carpenter v. United States* (the 2018 one is second), *Sackett v. EPA* (two cases by that name), "Kavanagh" (a real name, so it isn't treated as a typo) and "585 U.S. 296" (the data has only the S. Ct. citation for *Carpenter*).

## 6. How to build and check

```
python scripts/build_search_v2.py                 # record index into docs/data/sx/ (about 10 s); commit docs/data/sx/
python scripts/build_fulltext_index.py            # opinion-text index into data/raw/optext/ (tens of minutes; writes docs/data/optext-meta.js)
python scripts/r2_opinions_sync.py search         # upload it to R2; then commit docs/data/optext-meta.js
node scripts/search_eval.js                       # tuning set; --set scripts/search_eval_test.json for the held-out set
node scripts/search_eval.js --check               # the page splits words exactly as the builder does
node scripts/search_eval.js --ftcheck             # the same for the opinion-text index
node scripts/test_opinion_search.mjs              # offline text verification, filters and link tests
node scripts/search_eval.js --ftset scripts/search_eval_fulltext.json
node scripts/search_eval.js -q "karoline leavitt" # one query; --ft "words" for the opinion text
python scripts/build_fulltext_index.py --local    # a quick opinion-text index of docs/data/op only, in docs/data/optext/ (ignored by git)
```

Rebuild the record index after `caseindex.js`, `circuit-index/`, `circuit-judges.js`, `parties/` or `search-index.js` change, and the opinion-text index after new opinions are added.

## 7. Not done, and why

- **Meaning (embedding) search in the main box**: research shows it is weak on names, which are most of what people type there. The assistant already has it.
- **Learning from clicks**: the site keeps no query logs, and starting to would be a privacy change for the owner to decide.
- **Typeahead from opinion text**: too slow to fetch on every keystroke; the dropdown uses the record search only.

## Sources

- Robertson, S. & Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. *Foundations and Trends in Information Retrieval* 3(4).
- Robertson, S., Zaragoza, H. & Taylor, M. (2004). Simple BM25 extension to multiple weighted fields. *CIKM*.
- Lv, Y. & Zhai, C. (2011). Lower-bounding term frequency normalization. *CIKM* (BM25+).
- Kamphuis, C., de Vries, A., Boytsov, L. & Lin, J. (2020). Which BM25 do you mean? A large-scale reproducibility study of scoring variants. *ECIR*.
- Metzler, D. & Croft, W. B. (2005). A Markov random field model for term dependencies. *SIGIR*.
- Metzler, D. & Croft, W. B. (2007). Linear feature-based models for information retrieval. *Information Retrieval* 10(3).
- Cormack, G., Clarke, C. & Büttcher, S. (2009). Reciprocal rank fusion outperforms Condorcet and individual rank learning methods. *SIGIR*.
- Bruch, S., Gai, S. & Ingber, A. (2023). An analysis of fusion functions for hybrid retrieval. *ACM TOIS* 42(1).
- Sciavolino, C., Zhong, Z., Lee, J. & Chen, D. (2021). Simple entity-centric questions challenge dense retrievers. *EMNLP*.
- Thakur, N. et al. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. *NeurIPS Datasets and Benchmarks*.
- Rosa, G., Rodrigues, R., Lotufo, R. & Nogueira, R. (2021). Yes, BM25 is a strong baseline for legal case retrieval. arXiv:2105.05686.
- Anh, V. N. & Moffat, A. (2005). Simplified similarity scoring using term ranks. *SIGIR*.
- Lin, J. & Trotman, A. (2015). Anytime ranking for impact-ordered indexes. *ICTIR*.
- Manning, C., Raghavan, P. & Schütze, H. (2008). *Introduction to Information Retrieval*, ch. 6-7 (tf-idf, champion lists).
- Brill, E. & Moore, R. (2000). An improved error model for noisy channel spelling correction. *ACL*.
- Garbe, W. SymSpell (symmetric delete spelling correction), github.com/wolfgarbe/SymSpell.
- Christen, P. (2006). A comparison of personal name matching: techniques and practical issues. *ICDM Workshops*.
- Broder, A. (2002). A taxonomy of web search. *SIGIR Forum* 36(2).
- Cushman, J., Dahl, M. & Lissner, M. (2021). eyecite: A tool for parsing legal citations. *Journal of Open Source Software* 6(66).
- Manku, G. & Motwani, R. (2002). Approximate frequency counts over data streams. *VLDB* (used to choose phrases in bounded memory).
- Järvelin, K. & Kekäläinen, J. (2002). Cumulated gain-based evaluation of IR techniques. *ACM TOIS* 20(4).
- Cai, F. & de Rijke, M. (2016). A survey of query auto completion in information retrieval. *Foundations and Trends in IR* 10(4).
- Algolia, "Ranking criteria" and Meilisearch, "Ranking rules" (product documentation): the tie-break order.
- Pagefind (static-site search with chunked indexes), pagefind.app.
