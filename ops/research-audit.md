# Lex research audit and implementation register

[PR 552](https://github.com/norm4427/LexConstitutio/pull/552) · 29 December 2026 · [baseline main](https://github.com/norm4427/LexConstitutio/tree/6bfed5aa63141902dbb294a711e36bb88ecb5b60) · [Storyboard](Storyboard.txt)

**The first priority was preventing false matches and unsupported statements about precedent.** A search for 591 U.S. 894 could send a reader to Trump v. Mazars. It now returns McGirt. The checker could accept a quote inside a longer word, and a later concurrence could generate a majority treatment label. Each of these failure modes has a check or a reproducible audit below. Results apply to the inspected snapshot.

The following three parts of the register include source paths, data rights, tests, estimates and open work.

* [Citation resolution and brief checks](brief-citation-review.md) covers shared pages, parallel reporters, short forms, quotation boundaries, statute identifiers and tables of authorities.
* [Primary law and scholarship coverage](coverage-comparison.md) includes the Court inventory by term, case and journal totals, provenance, exact article repairs and limits of the denominators.
* [Legislation and regulatory history](legislative-comparison.md) covers enactments versus codification, amendments, state sessions, USLM, Akoma Ntoso, annual CFR and eCFR evidence.

## Current architecture and coordination

The public reader uses plain browser scripts in `docs/`, hash routes, script-loaded data, small JSON indexes and larger files delivered through Cloudflare. The Pages size budget already drove a move of bulk material to R2. Python builders join raw downloads, local caches and reviewed corrections into published projections. Some builders use local databases. Readers do not query a central relational database of all the law. The SEO and read-only MCP Workers consume public material. GitHub Actions run tests, refresh selected collections and deploy. Private caches and local models are separate from the published shards. Browser trails, local saved material, follow searches, exports, case graphs, doctrine pages, issue codes, passage navigation and original-source links already exist.

Reviewed the operations guide, handoff, design rules, storyboard, research roadmap, recent main changes and open PRs before selecting edits. The circuit feed refresh and Illinois Pollution Control Board work in #549–551 stay with their owners. No changes to reserved opinion restorations, overrides, state survey judgments, source downloads on the owner's PC or model publications. No new endpoint, migration, recurring service, credential, bulk transfer or public assistant. Existing routes remain intact.

## Comparative feature matrix

CourtListener paths below are under [Free Law Project CourtListener, 154c0c8](https://github.com/freelawproject/courtlistener/tree/154c0c8) in `cl/`. Inspected code, tests and schemas. No CourtListener stack or live database was run.

| Area | CourtListener evidence | Lex baseline and outcome |
|---|---|---|
| Legal identity | `search/models.py` separates Docket, DocketEntry, RECAPDocument, OpinionCluster, individual Opinion and OpinionContent. The cluster groups writings and citations. | A Supreme Court ID links metadata, text, votes, citation lists and scholarship. Keep stable URLs and resolve ambiguity using identity, docket, date and reporter. Court-list checks implemented. No equivalent universal docket archive verified. |
| Directed authority graph | `OpinionsCited` tracks directed opinion pairs with depth. `search/tests/test_opinion_cluster_authorities.py` checks aggregation across writings and two-query retrieval with no further queries for display. | Lex aggregates by decision and limits citing lists. `build_citing_parts.py` locates citations independently of `build_citator.py`. Added cross-checks, list limits in MCP and opinion provenance in browser and export. Passage-to-author linkage remains partial. |
| Resolution | `citations/tasks.py` groups nearby parallel citations, deduplicates and updates parentheticals. `citations/match_citations_queries.py` excludes self and narrows candidates by filing date, reporter years, court and phrase. | The brief checker now abstains on shared keys lacking unique context. The builder consults complete parallel U.S. citations. Neither proximity nor mere citation determines treatment. |
| Discovery | `search/documents.py` indexes opinions, RECAP, people, positions and audio. `search/tests/tests_es_opinion.py` and `tests_semantic_search_opinion.py` cover filters, docket and citation matching and hybrid retrieval. | Lex uses a local ranked index, full-text shards, Boolean verifier and a separate passage/vector pipeline. Fixed proximity, retained exact lookup and measured the ranked index. No new Elasticsearch cost. |
| Alerts | `alerts/models.py` and `alerts/tasks.py` maintain searches, match documents by percolation and avoid repeated notifications. | `app-follow-search.js` checks a newer index in the browser. Failed opinion reads now retry on the same build, retain the search window and leave successful reads alone. Truncated expansions are refused and new results at the list cap still count. No email queue. |
| Ingestion and preservation | `scrapers/tasks.py` handles duplicates and document extraction. Juriscraper supplies site adapters and test data. CAP separates page labels, order and duplicate status. | `scotus_daily.py` and `court_list.py` already supplement Oyez. Corrected parsing and added a term fixture. Future checks need source markup and raw file manifests for opinions and audio. |
| Judges and litigation | `people_db/models.py` separates Person, Position and Education. RECAP ties documents to docket events. | Lex has justice profiles, votes, issue and doctrine pages and some lower court links. A nationwide judge career history, appeal cohorts and verified outcomes would require dated roles and disposition links. Raw citation counts cannot measure reversal rates. |

### What changed

| Value and effort | Implementation and source comparison | Validation and limits |
|---|---|---|
| High, modest | **Completed for listed Supreme Court links.** Added `citator_evidence.py` to both builder paths. Preserve the edge, passage and depth while withholding a label when the independent locator finds only separate writings. Recalculate affected counts and reasons, preserve verified outcomes, regenerate extras. CourtListener's opinion pairs show why decision totals alone lose evidence. | 219,401 listed pairs. 123 conflicts across 115 cited cases → 0 by this test. 98 positive, 24 distinguished and 1 overruling-language signal withheld. Three related at-risk rows changed. This measures internal consistency. The two extractors can both be wrong. |
| High, modest | **Completed.** `app-citator.js` and `workers/mcp/worker.js` distinguish unknown placement. CSV adds court and treatment confidence. MCP exposes citing types, date where available, jurisdiction, listed counts, truncation and uncertainty. A missing required year now reports an error. | `tests/citator-placement.cjs`, `tests/mcp-worker.mjs` and `tests/test_citator_evidence.py` exercise mixed writings, unknown, filters, caps, counts and partial versus full overruling. 5,833 links lack placement, including 84 with treatment. A plurality is included under Court. Placement does not identify the speaker of an excerpt. |
| High, modest | **Completed for tested inputs.** `app-briefcheck*.js`, `app-research.js`, `build_citator.py` and `app-search.js`. Compared eyecite, reporters-db and unitedstates/citation. | 15/54 → 54/54 targeted verification fixtures. Table pins 3/8 → 8/8. 235/477 → 477/477 uniquely resolvable shared keys with court/year. All 82,504 singleton keys preserved. The 63 additional mapping candidates require a future cache rebuild. |
| High, modest | **Completed.** `app-boolean.js`, `app-search-text.js`, `app-follow-search.js`. Require distinct spans, recognize +S and +P and retry missing reads. CourtListener separates index matching from downstream delivery. | Connector examples 7/16 → 16/16. `tests/follow-retry.cjs` checks transient failure, caps and persistence. 19 tokenizer samples agree. The corrected Civil Rights Cases fixture brings the graded set to 146. MRR 0.914, success at 1 and 5 of 0.842 and 0.993, nDCG@10 0.935. These are current levels, not causal ranking gains. |
| High, modest | **Completed.** Court parser and citation repair, journal reindex and offline coverage audit. CAP and OpenAlex distinguish original identity from display projections. | 528/529 → 529/529 official reporter matches. 521 reader entries. Repaired 165 article–section pairs on 27 articles. 490,907 case, 38,181 statute/rule and 3,134 CFR pairs agree both ways. No article text added. |
| High, modest | **Completed for the reader.** `app-leghist.js` links individual source credits and avoids assuming the earliest credit enacted the section. `app-cfr-history.js` checks date and text availability before comparison. Compared CFPB dates and Indigo expressions. | Synthetic credits for 724 indexed law IDs link to Act pages. Targeted browser assertions 1/13 → 13/13. No new effective dates or historical text. |
| High, modest | **Completed for offline review only.** In `local_llm_methods.py` both prompts must agree and the evidence must pass in the actual numbered passage before restoring its original position. `local_llm_casebrief.py` compares numeric tokens. Compared Casecite passage checks and LexTrust coverage reporting. | `tests/test_review_evidence.py` rejects three unsupported mocked quotes, retains one supported quote and checks eight numeric examples including 12 versus 2012 and 12.5. `lab_methods.py --score` checks gold identity, types and duplicates and separately scores agreement with evidence. No model inference or reclassification of prior outputs. |

Example for audit review. For Grady (1989/89-474), a concurrence in 2025/24-5774 refers to an earlier overruling. The later case loses the computed overruling label. The Dixon reference (1992/91-1231) and verified status survive. Inspect `--csv` on a copy of the baseline shards with the new script to reproduce the suppressions.

## Additional source and rights register

The comparison below and the three linked notes cover 40 accessible Git repositories. The ledger records the observed tip and commit date. A recent commit does not establish maintenance quality. Inspection varied from a schema or benchmark to several application modules. Only comparisons explicitly described as executed are runtime benchmarks. “Unclear” means no affirmative permission was established for reuse. No third-party code, models, fonts, libraries or packages were incorporated. The only outside data added are normalized public Supreme Court table facts in a test fixture, with attribution and source notices in the coverage note. Existing content and vendor dependencies retain their terms. No third-party APIs were added.

| Project and observed terms | Source evidence | Implication |
|---|---|---|
| CourtListener, AGPL-3.0-or-later | `LICENSE.txt` and modules above | Independent changes only. A modified hosted version would need review of network source obligations. Court records, RECAP uploads, audio and bulk access each need their own review. |
| us-open-us-law, Apache-2.0 | `pinpoint-benchmark/score.py`, `citation-benchmark/scripts/verify.py` | Score exact provision paths and micro precision/recall separately from approximate retrieval. Apply to a future statutory holdout. |
| openregulations-public, CC0 | `deploy/explore/search-core.js`, `scripts/selftest_10_ecfr_ids.py` | FTS prefix handling and round trips for eCFR identifiers. Use identifier fixtures before expanding regulatory search. |
| juriscraper, BSD-2-Clause | `juriscraper/AbstractSite.py`, `OpinionSite.py`, `lib/test_utils.py` | Compare ordered case names, response metadata, warnings and parsed fixtures to detect drift. Lex needs equivalent saved markup for more sources. |
| courts-db, BSD-2-Clause | `courts_db/utils.py` and `models.py` | Group court regexes and jurisdiction metadata before matching. Maintain historical validity and test collisions before any import. |
| recap-chrome, GPLv3 | `src/appellate/appellate.js` | Appellate docket routing shows why a docket number alone is insufficient. No extension or PACER collection proposed. |
| CourtPy, Apache-2.0 | `src/courtpy/references/scores.py`, `tests/core/test_cases.py` | Judge and court joins need measured coverage and role dates before analytics. |
| semiont-caselaw-kb, Apache-2.0 | `skills/ground-citations/script.ts`, `skills/build-citation-graph/script.ts` | Grounding stubs and inversion of outgoing annotations suggest checks for orphan targets. No unverified stub promoted. |
| case-citation-pipeline, MIT | `pipeline/tests/run_regression.py` | Include truth spans, duplicate checks and throughput in a future labeled extraction benchmark. |
| caselaw-mcp, unclear | `tools/citation_resolver.py` | Jurisdiction lookup followed by a broader single-row fallback risks conflating shared citations. Lex abstains. |
| [LLM Law Library](https://github.com/giblfiz/llm-law-lib), unclear | `server/caselaw-api.py`, `caselaw-mcp.py` | Exposes hybrid mode and treatment counts with a worst-severity summary. The wrapper alone does not validate ranking or treatment. Retain evidence and scope alongside signals. |
| LegalBench, unclear | `evaluation.py`, `tasks.py` | Citation and definition tasks, balanced accuracy. Check individual dataset rights before testing. |
| LexGLUE, unclear | `models/tfidf_svm.py`, `models/hierbert.py` | Linear classifier baseline versus long-document encoder. Benchmark against deterministic cues before adding compute. |
| LexNLP, AGPLv3 | `lexnlp/extract/en/citations.py`, `definitions.py` | Reporter data, sentence spans and self-reference rejection. Compare scoped statutory definitions independently. |
| casecite, Apache-2.0 and NOTICE.md | `backend/app/services/deep_research/passages.py` | Passage store and claim quotation verification. Check exact source passage before accepting a proposed tag. |
| FLP_Semantic_Search, unclear | `notebooks_&_data/3a.check_similarities.ipynb` | Cosine similarity and lexical comparisons are experiments. No production relevance guarantee. |
| LexTrust, MIT | `lextrust/evaluation/metrics.py` | Precision, recall, coverage and calibration. Report abstentions separately. |
| awesome-legal-nlp, MIT | Bibliography | Discovery only. Each linked dataset and model needs a separate license check. |

The [Bending the Law](https://www.bendingthelaw.org/) interface suggests comparing text similarity with incoming and outgoing edges. No reusable implementation license verified. Anonymous Git access failed for 18F/eregs, LIME-Editor/lime, coastalcph/legal-bert and pile-of-law/pile-of-law. Used the CFPB repositories, Indigo/Bluebell, LexGLUE and LegalBench for adjacent questions. None substitutes for a licensed pretraining corpus.

For future imports retain BSD/MIT notices and conditions, Apache license and applicable NOTICE material, and attribution for CC BY material. Review GPL, LGPL and AGPL scope, including packaging and hosted modifications. Resolve the Indigo README/license discrepancy before reuse. CC0 on software cannot clear third-party documents. Verify current provider terms, rate limits, dependency trees and each source's permissions for storage, search and redistribution before adding a fetcher. No proprietary headnotes or editorial taxonomy used.

## Ranked work still open

Ordered within groups by accuracy and reader value, then breadth of primary law, reliability, implementation effort, ongoing cost, fit with the current static architecture and rights. Follow the existing queues for assignments. Each row extends the register above.

| Priority, effort and status | Evidence, dependency and next validation |
|---|---|
| High, small. Open | Review the 84 uncertain placements with labels and eight term-list exceptions against source pages. Record the writing, pinpoint, speaker and any partial effect. Extend Court parser tests to saved HTML including empty terms and format changes. Compare current and prior successful row sets before advancing refresh state. |
| High, small. Open | Use the reciprocal link audit on every journal promotion. Check retired keys in the private cache. Expand article-to-case and article-to-statute evaluation with authorized footnote samples by venue and year. Preserve provenance when deduplicating DOI, author and title variants. |
| High, moderate. Partial | Expand docket, topic, clause and named-test ranking fixtures before tuning. Top-one success on those small subsets is 50%, 41%, 40% and 33%. Compare lexical versus existing `build_research_vectors.py` results on identical passage IDs and measure download size. Keep saved-search and local brief privacy. |
| High, moderate. Blocked on review data | Re-score private answers with `lab_methods.py --score FILE...`. Keyword baseline is 56 true positives in 115 cue-selected passages, 56/56 positives found by construction. This does not estimate general recall. Independently label a held-out set for speaker, issue, disposition, numbers, quote accuracy and abstention. Check older tags with missing quotes before release. |
| High, large. Partial | Separate followed from applied, questioned from criticized, limited from superseded and overruled from abrogated only with passage and holding evidence. Retain distinguished. Discussed and mentioned are depth bands. Annotate the cited proposition, speaker, opinion type, jurisdiction, date, source span and verification status. Evaluate per label with dissent, quotation, negation and multi-case controls. Do not propagate invalidity to unrelated holdings. |
| High, large. Partial | Source-backed act → Statutes at Large → edition-specific Code section → CFR → Federal Register notice → docket. Link sponsor, vote, bill version, amendment, hearing, committee report and Record date only with matching identifiers. Use official classification tables, notes and verified section crosswalks. Compare as enacted, consolidated and prospective text separately. No synthetic amendments. See B.12 and the legislative note. |
| High, large. Open | Verify delayed, withdrawn or vacated rules, comments and agency responses against actual notices and dockets. Extend annual part inventories and session laws by state after rights review. Audit CRS, GAO, treaties, executive orders, agency adjudications, guidance and court rules separately by issuing body and update mechanism. Existing `build_executive.py`, `crs_fetch.py`, `build_guidance.py`, `build_agency_decisions.py` and `build_federal_rules.py` are starting points. No complete denominator established here. |
| High, large. Partial | Connect `app-defined.js` court definitions, act definitions and state comparisons with scope, jurisdiction, edition and provision IDs. Distinguish chapter-only meanings, exclusions and incorporated definitions. Require two verified source passages before presenting a comparison. |
| High, large. Blocked on inventories and storage | Compare older volumes, circuit and state opinions and oral argument recordings against independent court inventories. Separate procedural exclusions, metadata gaps and missing objects. Use resumable per-source manifests with hashes, rights, rate limits, failure logs and checks before publishing. A reader index entry does not verify the object on R2. |
| Lower, large. Deferred | Broader litigation analytics, comprehensive dockets, graph similarity, scholarly PDF extraction and semantic reranking. Require licensed inputs, disambiguated identities, evaluation cohorts, cost measurements and a gain over existing search. Do not infer judicial reversal rates from citation treatment. |

## Reproduction and rollback

Run the [README checks](../README.md#research-integrity-checks), the linked test commands and `sh scripts/run_tests.sh` in a full checkout with the CI dependencies. Browser fixtures use controlled responses. The cold deployed site and full raw-cache rebuilds are distinct checks. The [PR checks](https://github.com/norm4427/LexConstitutio/pull/552/checks) record revision-specific results. The first combined full run caught a snippet regression affecting two tests. The correction confines retry metadata to opinion snippets.

Revert the merge as a unit on a new branch, including regenerated shards and `docs/index.html`, then rerun tests and the usual Pages and Worker deployment. Reconcile any newer generated data first. No schema rollback or object deletion. A revert does not change private review rows generated separately.

## Observed revisions

| Repository | Snapshot | Commit date |
|---|---|---|
| freelawproject/courtlistener | [154c0c8](https://github.com/freelawproject/courtlistener/tree/154c0c864ece50a002b84ab8736877dad4217501) | 2026-12-28 |
| dnawebai/us-open-us-law | [f17f1a8](https://github.com/dnawebai/us-open-us-law/tree/f17f1a806797f33d50e070432dce02db83ebe4ca) | 2026-10-31 |
| DataDawn-org/openregulations-public | [7e4fe11](https://github.com/DataDawn-org/openregulations-public/tree/7e4fe114ff9c94fce126594123d7adc67361d911) | 2026-12-28 |
| harvard-lil/capstone | [c7b553b](https://github.com/harvard-lil/capstone/tree/c7b553b67036a14623b9eb2924cb60eb10851062) | 2024-09-10 |
| harvard-lil/capstone-static | [30ca7b0](https://github.com/harvard-lil/capstone-static/tree/30ca7b0830d1870487fd0c4767f9ad4a7043f79d) | 2024-09-05 |
| freelawproject/eyecite | [8a42eae](https://github.com/freelawproject/eyecite/tree/8a42eaee8bd00d513661154cff942bcb884d9f9e) | 2026-12-28 |
| freelawproject/juriscraper | [2af64af](https://github.com/freelawproject/juriscraper/tree/2af64af37815e611de02c57b6a428e4453ee3f02) | 2026-12-28 |
| freelawproject/reporters-db | [2bf7fe5](https://github.com/freelawproject/reporters-db/tree/2bf7fe58540cfc450a65218c8170261f82522cb0) | 2026-12-17 |
| freelawproject/courts-db | [4e5a09c](https://github.com/freelawproject/courts-db/tree/4e5a09c373be340483c51759638bcf1342d8b539) | 2026-12-19 |
| unitedstates/citation | [953c03d](https://github.com/unitedstates/citation/tree/953c03d3200080ef3ad85978b46879f9783ba1bb) | 2017-10-12 |
| freelawproject/recap-chrome | [f379755](https://github.com/freelawproject/recap-chrome/tree/f37975599876e44387d8184661cde8a1b5dde30d) | 2026-12-16 |
| unitedstates/congress | [67b16d8](https://github.com/unitedstates/congress/tree/67b16d82b1c410604dc3e95f7ae984c9c8563fa6) | 2026-12-09 |
| unitedstates/uscode | [21c7a18](https://github.com/unitedstates/uscode/tree/21c7a184dd8ae40ce97d87436aeb96d6f3b28324) | 2014-06-08 |
| openstates/openstates-scrapers | [ed8b52b](https://github.com/openstates/openstates-scrapers/tree/ed8b52b0ea36d39b9d91a39d92bd68138327029b) | 2026-12-29 |
| openstates/openstates-core | [b3bdef6](https://github.com/openstates/openstates-core/tree/b3bdef6124bbd83b3718a5d9d6b628bb31c61dd7) | 2026-12-22 |
| openstates/people | [62845fd](https://github.com/openstates/people/tree/62845fdc1032c0f57f08e9306420bc34d0b294a1) | 2026-12-29 |
| govtrack/govtrack.us-web | [074043e](https://github.com/govtrack/govtrack.us-web/tree/074043e9bcbdbe847fb22869a191db66f5548722) | 2026-07-24 |
| unitedstates/congress-legislators | [822fa5b](https://github.com/unitedstates/congress-legislators/tree/822fa5b2f30bf037fa50183970fc2438af710650) | 2026-12-22 |
| cfpb/regulations-parser | [9b6e1ab](https://github.com/cfpb/regulations-parser/tree/9b6e1ab2dbec93a915eb6da9a2d88c723b9ac424) | 2018-07-02 |
| cfpb/regulations-site | [0ed3775](https://github.com/cfpb/regulations-site/tree/0ed37754a8025b6e7d631cf482e987600a6c884b) | 2018-12-03 |
| opencivicdata/python-opencivicdata | [1ac9bd8](https://github.com/opencivicdata/python-opencivicdata/tree/1ac9bd81a8c1f48322dfcb76e32ecb8b59276f13) | 2026-12-10 |
| laws-africa/indigo | [c68fb34](https://github.com/laws-africa/indigo/tree/c68fb34f7cf41961d5eb95d5f0882913f4eca5be) | 2026-12-10 |
| laws-africa/bluebell | [ce677bb](https://github.com/laws-africa/bluebell/tree/ce677bbf5ea7ce94eb889ce4ccf7afe74ab79a63) | 2026-12-10 |
| laws-africa/indigo-web | [b996439](https://github.com/laws-africa/indigo-web/tree/b9964394edcff137dab995de709d29e434b38256) | 2022-08-03 |
| laws-africa/cobalt | [cfae024](https://github.com/laws-africa/cobalt/tree/cfae024569f5276d5b2c90bda405d8682efc6dde) | 2026-06-18 |
| WithPrecedent/CourtPy | [d6de5c1](https://github.com/WithPrecedent/CourtPy/tree/d6de5c12ecdcc3a588279120780290c1043fc1fc) | 2026-12-21 |
| The-AI-Alliance/semiont-caselaw-kb | [4bce9b6](https://github.com/The-AI-Alliance/semiont-caselaw-kb/tree/4bce9b6feacbf8c7bba114cf57af4656f66c7519) | 2026-11-16 |
| yubow47-bot/case-citation-pipeline | [f5a46d4](https://github.com/yubow47-bot/case-citation-pipeline/tree/f5a46d41eca5c99b66303d7f4b0d568ba5a7b560) | 2026-10-23 |
| HazyResearch/legalbench | [b46bf4f](https://github.com/HazyResearch/legalbench/tree/b46bf4ffae90524b2b72aaa30e7745fe9db64481) | 2026-03-29 |
| coastalcph/lex-glue | [419a49d](https://github.com/coastalcph/lex-glue/tree/419a49d0fe82ecb69eb8e9343a9eb3382f1040fd) | 2025-07-23 |
| LexPredict/lexpredict-lexnlp | [330b4e1](https://github.com/LexPredict/lexpredict-lexnlp/tree/330b4e113c9bced0cc06f2c864c5015bb5ed2199) | 2023-03-06 |
| thomasunise/casecite | [bf235d4](https://github.com/thomasunise/casecite/tree/bf235d45389a30670c32a12fcdfbd32204ca814e) | 2026-11-04 |
| rachlllg/FLP_Semantic_Search | [5d95a0e](https://github.com/rachlllg/FLP_Semantic_Search/tree/5d95a0e5e4a9d97cad8850483f1a785f0a9302b0) | 2025-03-10 |
| NikolasRoufas/LexTrust | [707778e](https://github.com/NikolasRoufas/LexTrust/tree/707778e579a6bf42b80d42d46746b5374c0395ee) | 2026-12-15 |
| maastrichtlawtech/awesome-legal-nlp | [397ef5e](https://github.com/maastrichtlawtech/awesome-legal-nlp/tree/397ef5e0fbbe52be13867c43072332376ea4c28f) | 2025-10-14 |
| kermitt2/grobid | [0e51cf7](https://github.com/kermitt2/grobid/tree/0e51cf77c4ef4829843a988756d71548ad1a757f) | 2026-12-29 |
| CrossRef/rest-api-doc | [00b1cc2](https://github.com/CrossRef/rest-api-doc/tree/00b1cc2c90e62d49c82f5381710590a6d9ca53ff) | 2024-09-25 |
| ourresearch/openalex-guts | [8b0e87d](https://github.com/ourresearch/openalex-guts/tree/8b0e87d0589abb75e03b66dbc7e6b6a00896688f) | 2026-03-05 |
| giblfiz/llm-law-lib | [e740605](https://github.com/giblfiz/llm-law-lib/tree/e740605a7916098c0964f78144a9bd62e78c24e8) | 2026-10-06 |
| Agentic-governance/caselaw-mcp | [70737db](https://github.com/Agentic-governance/caselaw-mcp/tree/70737db69ba83b8b211b77884c3a6bb0943f4d44) | 2026-06-29 |
