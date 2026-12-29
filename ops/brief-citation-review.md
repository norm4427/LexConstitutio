# Brief checker and citation resolution

Review of [Lex 6bfed5a](https://github.com/norm4427/LexConstitutio/tree/6bfed5aa63141902dbb294a711e36bb88ecb5b60) on December 29, 2026. At `#/check`, `docs/app-research.js` now requires an earlier full U.S. citation and a unique bounded page interval before an inferred pinpoint enters the table or exports. A short form alone stays unmatched with a possible candidate when available. Independent name and nickname matches remain possible. Eight targeted table checks improved from 3 to 8 passing. The second and third passes verify the references and quotations.

## What changed and why

| Comparator and revision | Evidence in the upstream code | Lex finding and decision | Rights and maintenance |
|---|---|---|---|
| [Free Law Project eyecite](https://github.com/freelawproject/eyecite/tree/8a42eaee8bd00d513661154cff942bcb884d9f9e) | `eyecite/resolve.py` groups earlier authorities, narrows short forms and rejects impossible Id. pins. `tests/test_ResolveTest.py` checks duplicates, ambiguity and broken chains. | Lex kept the last federal citation in each volume. Now it considers distinct earlier pages, excludes pages past the pin, and abstains when several candidates remain. U.S. Reports pins use the indexed starts where available. An unresolved reference can break an Id. chain. | Dec 28 commit. BSD-2-Clause, Free Law Project 2020. Source and tests inspected. No runtime score for eyecite. Its Python dependencies include courts-db, fast-diff-match-patch, lxml, pyahocorasick, regex and reporters-db. Most were absent locally and a Python service would change the browser-only workflow. |
| [Free Law Project reporters-db](https://github.com/freelawproject/reporters-db/tree/2bf7fe58540cfc450a65218c8170261f82522cb0) | `reporters_db/__init__.py`, `reporters_db/data/reporters.json`, `schemas/reporters.json` and `tests.py` separate editions from alternate spellings and check references. The local import returned 1,236 reporter keys, 1,342 edition keys and 2,295 variation keys. | Lex has its own small set of federal reporter families. The short-form key now folds straight and curly apostrophes and spacing without collapsing different series. An exact-looking page shared by multiple entries requires a unique match after court and year filtering. | Dec 17 commit. BSD two-clause text, Free Law Project 2014. The README identifies source metadata from publishers, CourtListener and Harvard. No data or alias table copied. |
| [unitedstates/citation](https://github.com/unitedstates/citation/tree/953c03d3200080ef3ad85978b46879f9783ba1bb) | `citations/usc.js`, `test/usc.js` and the executable `browser/citation.js` support unpunctuated references, subsections and alternate interpretations of hyphens. | Lex linked § 2000bb-1 to § 2000b. Its section list and quotation pass now share recognition of the full identifier, optional punctuation and common dash variants. Bare sections with competing titles are left unresolved. Simple numeric ranges with §§ are skipped. | Oct 12, 2017 commit. Root CC0-1.0 dedication. Old browser bundle and separate dependency licenses make direct adoption unattractive. |

These are original JavaScript changes to `docs/app-briefcheck.js` and `docs/app-briefcheck-more.js`. No upstream code, case data, dependencies, external lookup services or new accounts were incorporated. The BSD licenses require retaining the notice, conditions and disclaimer with redistributed source or binaries. Any future integration needs an independent review of package dependencies, bundled code and data permissions.

A parallel S. Ct. or L. Ed. volume no longer counts as a U.S. Reports pin. The checker tests sentence-final pins, abbreviated ranges and reversed endpoints. A page shared with the next case or missing an upper bound goes to manual review. A quotation must match whole words within one opinion. This prevents a search for “constitutional limits extend” from accepting “unconstitutional limits extend.” The checker distinguishes unavailable data from a successful verification and keeps section links beyond the heading lookup limit.

## Validation

Run from the repository root with Node. To compare two revisions, run the same test file against each revision’s two brief checker scripts with the same local indexes. The old checkout is expected to fail assertions.

```sh
node tests/briefcheck-integrity.cjs --audit
node tests/briefcheck-more.cjs
node tests/brief-table.cjs --audit
node tests/article-writer.cjs
node tests/style-rules.cjs
```

| Check | Before | After |
|---|---:|---:|
| Targeted fixtures passing | 15/54 | 54/54 |
| Unique circuit citation keys returning the indexed row | 82,504/82,504 | 82,504/82,504 |
| Shared keys returning an exact match without context | 3,353 | 0 |
| Shared keys queried with a court and year that select a unique row, returning that row | 235/477 | 477/477 |
| U.S. Code section list matching the fixture’s exact expected output | 4/11 | 11/11 |

The audit reads all six files in `docs/data/circuit-cites/` produced by `scripts/build_circuit_cites.py`. The 89,316 rows contain 660 shared F.3d keys, 58 F.4th and 2,635 F. App’x. The F. Supp. shards have no rows. For example, 4 F.4th 213 has both Third and Fourth Circuit entries for 2021. The audit checks each collision and each distinct court/year at that key. These are **index consistency** results. Shared records can include duplicate copies. The audit does not establish that 3,353 cases had been wrongly identified. The 54 hand-selected fixtures emphasize known errors and do not estimate accuracy on unseen briefs.

For a direct comparison, run the pinned unitedstates/citation browser bundle against the 11 section fixtures with `Citation.find(text, {types: 'usc'})`, comparing the ordered title/section pairs. Six outputs matched exactly. Three included the desired section plus possible endpoints, one accepted an unsupported suffix and one returned the endpoints of a range Lex deliberately leaves unresolved. The test scores suitability for a direct link, not general parsing quality.

Local Chromium 92 at 390 and 1280 pixels, light and dark, exercised the live checker code with two pasted examples per setting. Checks covered the shared page warning, mixed pin outcomes, section link, unresolved quotations and a failed CFR lookup. No page overflow. A test-only Object.hasOwn shim was needed for the existing research trail in this older browser. The sparse checkout lacked some auxiliary data including title lists and precedent shards. Remote requests were disabled, so this did not verify hosted text or the deployed site.

## Supreme Court citations shared across dockets

A final replay against the [official term inventory](coverage-comparison.md) distinguished matching a catalog row by docket and date from looking up a pasted citation alone. Six of the 529 printed reporter citations point to more than one eligible Lex record. For example, 600 U.S. 181 indexes both the Harvard and UNC admissions cases. A single-value map kept whichever row came last. Another citation, 608 U.S 278, lacked the final reporter period and went unrecognized.

The first pass now holds all 26 shared keys across the eligible U.S. and S. Ct. indexes for review when pasted without a name. The existing builder's intentional secondary records marked `sp` remain excluded from citation-only lookup. Shared pages still bound page intervals. Only an exact unique caption among the candidates can select one in the table. Verification of pins and quotations remains conservative. The overruling lookup cannot fall back from a case ID to another docket's shared page. A later bare cite is evaluated independently of an earlier named occurrence.

`node tests/brief-table.cjs` checks all 26 collisions and replays each printed citation. On the corrected catalog, before this final change 522 unique printed citations resolved, six were silently selected from shared keys and one was missed. Afterward 523 unique records resolve and six prompts offer the possible decisions. The optional `--audit` also returned the correct indexed ID on all 29,430 eligible singleton keys. Browser checks at both widths in both themes confirmed that a named Greer resolves, a later bare citation offers both dockets and the admissions cases are shown as alternatives. This exercises retrieval against the index. It does not decide which companion opinion supplies a holding.

## Remaining work

| Priority and effort | State | Dependencies and next check |
|---|---|---|
| High value, moderate effort | Partial | Use one citation stream in the initial table of authorities and verification passes. Check against independently annotated briefs, especially repeated bare cites, missing first pages, non-case references and conflicting party names. No outside dataset needed for synthetic fixtures. |
| High value, higher effort | Open | Link parallel reporters to stable opinion IDs before resolving supra and ambiguous short forms. Verify publisher-derived aliases before any import. Validate common page boundaries and court/year collisions against original opinions and dockets. |
| High value, moderate effort | Partial | Enumerate explicit statutory lists and ranges only with an edition-specific title index. Add regulation version evidence and distinguish transport failures from absent sections in the shared source loader. This checker cannot establish law in force on a historical date. |
| Lower priority, higher effort | Deferred | Evaluate more reporter families and a Python eyecite benchmark on a licensed holdout. Keep pasted text on the user’s device. |
