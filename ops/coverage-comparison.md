# From a case or statute to the article and back

Audit of main at `6bfed5aa6314`, 2026-12-29. The site already has decade totals in `build_coverage.py`, reasons for missing opinion text in `opinion_coverage.py`, a journal acquisition list in `journal_gap.py` and a daily Court refresh. The new checks compare individual published links in both directions and check the case inventory against an independent denominator. They run without private caches, keys, database writes, subscriptions or external requests.

## Reproduce the checks

From a full checkout with Python 3.10 or later, run

```sh
python -m unittest discover -s tests -p test_research_coverage.py
python scripts/audit_research_coverage.py
python scripts/audit_research_coverage.py --json > coverage-audit.json
python scripts/reindex_article_statutes.py
```

Use `--root PATH` on the audit for a second checkout. The JSON includes terms, volumes, reviewable case IDs, journals by year, agency counts, courts by year or decade, U.S. Code title counts, regulation dates, link exceptions, ID duplicates and DOI collision candidates. It is a local report. Keep it outside the published data. A missing input referenced by a manifest fails the run. No live R2 request or inference about whether an indexed file actually opens is made.

## Repaired article links

After the journal expansion, some references had moved from Court citation stubs to journal articles only on the statute side. The article reader in `docs/app-code.js` loads the exact journal key and then the article ID. Seventeen retired IDs stranded 112 article-to-section links, and 10 valid IDs were filed under old journals, hiding another 53. Testing that lookup in Node against every article and every indexed journal shard gave the following results.

| Check | Main | Repaired |
| --- | ---: | ---: |
| Articles with reachable statute or rule links | 7,505 | 7,532 |
| Reachable article–section pairs | 38,016 | 38,181 |
| Pairs with a missing article ID | 112 | 0 |
| Article rows under wrong or retired journal keys | 27 | 0 |
| Distinct article–case pairs, both directions | 490,907 | 490,907 |
| Distinct article–CFR part pairs, both directions | 3,134 | 3,134 |

For example, `camplr-o1112` now reaches `18a/Crim-24` with two mentions. All three link sets now agree on IDs and mention counts in both directions. This checks internal consistency. Source texts, R2 sections, subsection precision and unrecorded citations still need independent verification.

`scripts/reindex_article_statutes.py --write` rebuilds only journal projections and the journal list from the existing section lists, with the article catalog as the source for journal membership. It refuses unknown target IDs, duplicate target pairs, unexpected count changes, lost citation sets and changes on retained IDs. No fuzzy pairing, attribution changes or article texts. It retires only previously indexed projections that no longer contain a current article. A second run proposed zero changes. Use a clean branch and revert the generated-file diff to roll back. If a raw-cache rebuild changes the section lists, check the underlying extraction cache instead of forcing this repair.

## Court inventory and parser

[Opinions of the Court](https://www.supremecourt.gov/opinions/slipopinion/25) tables for [2018](https://www.supremecourt.gov/opinions/slipopinion/18), [2019](https://www.supremecourt.gov/opinions/slipopinion/19), [2020](https://www.supremecourt.gov/opinions/slipopinion/20), [2021](https://www.supremecourt.gov/opinions/slipopinion/21), [2022](https://www.supremecourt.gov/opinions/slipopinion/22), [2023](https://www.supremecourt.gov/opinions/slipopinion/23), [2024](https://www.supremecourt.gov/opinions/slipopinion/24) and [2025](https://www.supremecourt.gov/opinions/slipopinion/25) supply the independent fixture `tests/scotus-opinions-2018-25.tsv`. Derived from publicly displayed official federal court facts only, checked Dec 29, 2026. The row identifier, docket, displayed date and reporter citation are retained with normalized fields. No publisher text, opinions, external attachments or editorial material. See the [Court’s notices](https://www.supremecourt.gov/policies/web_policies_and_notices.aspx). For another term add the factual fields, check the numbered sequence and any separately labeled decrees, then update the test counts.

| October Term | Court rows | Matched | Matching U.S. citation | In reader index |
| --- | ---: | ---: | ---: | ---: |
| 2018 | 73 | 73 | 73 | 72 |
| 2019 | 63 | 63 | 63 | 61 |
| 2020 | 68 | 68 | 68 | 66 |
| 2021 | 66 | 66 | 66 | 65 |
| 2022 | 58 | 58 | 58 | 57 |
| 2023 | 60 | 60 | 60 | 60 |
| 2024 | 67 | 67 | 67 | 67 |
| 2025 | 74 | 74 | 74 | 73 |
| Total | 529 | 529 | 529 | 521 |

Matching uses the normalized principal docket, term and exact date. One case, Sharp v. Murphy, is filed under OT2018 in Lex. A unique docket, decision date and reporter match identifies it in OT2019. Shared pages alone never establish identity. The denominator includes one D1 decree, but excludes the separate opinions relating to orders and in-chambers inventories. These are publication rows, not counts of argued merits decisions, docket numbers or separate writings.

The eight without reader entries include three dismissals as improvidently granted (18-459, 19-963, 21-1397), an equally divided affirmance (20-807), a vacatur and remand (18-1447), companion dispositions (17-1107, 19-518) and the D1 decree. Review these against the PDFs before deciding on inclusion. They should not be reported as eight lost merits opinions.

Replaying the 529 displayed dates and citations inside synthetic single-link table rows produced **528 dates and 526 complete citations before, 529 of each after**. The prior parser dropped one unpadded day and two alternate U.S. abbreviation styles. The revised `scripts/court_list.py` also accepts double-quoted PDF links. This tests parsing, not current raw HTML markup or the daily job. McGirt (2019/18-9526) had a placeholder in the published snapshot. The [OT19 list, row 61](https://www.supremecourt.gov/opinions/slipopinion/19) identifies 591 U. S. 894 on July 9, 2020. Correcting the parallel cite alongside 140 S. Ct. 2452 raised agreement from 528 to 529. The PDF link already pointed to print page 453 of the second file. Rebuilt case shards and caseindex with the normal scripts, added the matching MCP term and count, and updated the single display record and exact citation posting in sx using the builder’s encoding and the existing S. Ct. posting as an identity check. This preserves R2-only entries during an offline repair. Search for 591 U.S. 894 previously suggested Trump v. Mazars based on proximity. It now finds McGirt exactly. The full-text search and citation graph were not regenerated. The next citator rebuild can use 63 more complete U.S. citations from the parallel field (28,985 to 29,048 mappings, excluding suppressed shared pages). None of these additions conflicted with another mapped case.

## Other coverage and gaps

- Across 29,392 Supreme Court records, 28,734 have reader index entries. No orphan reader IDs. Of 658 without entries, 171 have no complete U.S. citation. Across 238 term keys and 609 numbered volumes plus unknown, the first review candidates include volume 6 (10 unindexed of 24) and volume 9 (9 of 46). Nineteen records lack a decision date. Do not assign disposition or missing-source status from those facts alone.
- Court indexes report 100,234 entries across 13 circuits, 196,594 across three district courts and 5,366,239 across 98 state or D.C. court keys. The Southern District of New York flags 2017–18 gaps. Northern California flags selective reporting before mid-2019. No national completeness estimate follows from these metadata totals.
- 59,719 articles, 192 indexed journals and 411 supplemental journal keys, 9,571 journal/year buckets, 1,730 Court-sourced additions. Nonempty author lists on 52,825, nonblank abstracts on 26,250, a DOI field or resolver URL on 9,825. No duplicate article or Supreme Court IDs and no collisions among normalized DOI strings. Resolver URLs were not followed. Missing DOIs, organization names and generic titles limit deduplication. Footnote scan data on 22,859 articles, case links on 20,635, CFR links on 1,584. Absence of an extracted link does not imply no citation.
- 60,697 U.S. Code search records across 55 title keys, built Dec 23, 2026. State regulation metadata lists 312,142 live entries across 25,324 chapters in 18 states. Guidance lists 9,727 entries under 187 agency keys. Retrieval and build dates establish neither currency nor effectiveness. Full legislative sessions, title/chapter histories, docket documents and version texts on remote storage still lack independent denominators here.

## Upstream comparison and rights

Revision dates below are the observed latest commit dates. These are source inspections, with no upstream code, models, datasets or services integrated. No added package or transitive license obligations. Any future import must separately check current API rules, model licenses, provenance and terms for each text.

| Repository and observed license | Evidence and difference from Lex | Decision and next check |
| --- | --- | --- |
| [OpenAlex guts](https://github.com/ourresearch/openalex-guts/tree/8b0e87d0589abb75e03b66dbc7e6b6a00896688f), MIT, 2026-03-05 | `merge/merge_work.py` preserves a destination ID and moves related records. `scripts/merge_duplicate_works.py` ranks known duplicates. Lex's `oa_article_refs.py` already restricts title/year matches. Published article IDs can still change during import. | Independently rebuild reciprocal projections from existing IDs. High value, small effort, completed. Next add crosswalk checks to each journal promotion, including its raw cache. |
| [Crossref REST documentation](https://github.com/CrossRef/rest-api-doc/tree/00b1cc2c90e62d49c82f5381710590a6d9ca53ff), CC BY 4.0, 2024-09-25 | `api_format.md` and `examples/partial-licenses.xml` separate DOI, contributor identifiers and license metadata. The specification is historical. Lex often has a resolver URL alone. | Local identifier collision check completed. Medium effort to verify candidate DOI, venue and author against current permitted metadata. Keep full-text reuse separate. |
| [GROBID](https://github.com/kermitt2/grobid/tree/0e51cf77c4ef4829843a988756d71548ad1a757f), Apache-2.0, 2026-12-29 | `grobid-core/.../engines/CitationParser.java` processes layout tokens and PDF DOI links with optional batch consolidation. `CitationParserTest.java` gives a parser testing pattern. Lex's `fulltext_cites.py` scans legal footnotes and emits count pairs. | Deferred. Larger effort and local model costs. First benchmark licensed footnote samples by journal and year with network consolidation disabled. |
| [CAP](https://github.com/harvard-lil/capstone/tree/c7b553b67036a14623b9eb2924cb60eb10851062), MIT, 2024-09-10 and [CAP static](https://github.com/harvard-lil/capstone-static/tree/30ca7b0830d1870487fd0c4767f9ad4a7043f79d), MIT, 2024-09-05 | `capstone/capdb/models.py` separates inclusion, duplicate flags, page labels and page order. `src/components/cap-case.js` handles shared citation targets and PDF links. Lex's reader index records the availability of an ID. | Independent multi-key match completed. Next review older inventory gaps against official volume indexes, high value and larger effort. No requests to the restricted CAP data host. |
