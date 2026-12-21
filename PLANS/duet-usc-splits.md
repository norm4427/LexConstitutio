# Statutory splits on U.S. Code pages (brainstorm idea 3)

Built by Duet, Dec 20, 2026, branch `duet/usc-splits`, stacked on `duet/split-clauses` (PR #77) and `duet/clause-xwalk` (#75).

## What changed

- `scripts/build_split_links.py` now also reads, from each split's question and sides:
  - U.S. Code sections cited as "N U.S.C. § X" (subsections dropped), plus 26 sections opinions name bare ("§ 1983",
    "§ 2255", "§ 924(c)"), skipped when the "§" belongs to the Guidelines, the CFR, a rule or an Act;
  - the major federal statutes (#/statutes) by their own popular-name patterns in statutes.js ("Title IX", "ERISA"),
    keeping only the longer name where one sits inside another ("Stored Communications Act", not "Communications Act").
- `docs/data/split-links.js` rows gain `[sections]` and `[statute ids]`, plus `acts: {id: [name, lead section]}`. 481 of
  881 splits are now tagged (356 with the Code: 182 section links and 62 Acts). The file is 112 KB.
- U.S. Code section page (`#/code/<title>/<section>`): a "Circuit splits" panel in the side column with up to five
  splits that cite the section or are about the Act whose page leads with it, and a link to the rest.
- Split page: a "Statute" group in the tags row (Code sections link to the Code page, Acts to #/statutes).
- Splits list: `?u=<title>/<section>` filter.

## Sample check

Every section match was printed with the text around it (182 links). They read correctly, with two known limits:
the AI-written question sometimes cites a wrong title (one patent fee split says "15 U.S.C. § 285" for 35 U.S.C. § 285;
the Code page then says the section is not in the current Code), and lists like "§§ 1341, 1343, 1347" take only the
first section. Act matches were read for the broad patterns (ADA, INA, APA, Medicare, Social Security Act, Sentencing
Guidelines -> Sentencing Reform Act, Communications Act); the only misfire was the Communications Act inside "Stored
Communications Act", now fixed. Guidelines splits land on the Sentencing Reform Act because statutes.js's own pattern
for that Act includes "Sentencing Guidelines"; change the pattern there if you'd rather not.

## Checks

- `node tests/split-links.cjs`, `node tests/clause-xwalk.cjs`.
- No browser in the cloud session, and the Code pages' data is on R2 (statutes host not reachable from here): on the PC
  preview check `#/code/28/2254` and `#/code/20/1681` (Circuit splits panel), `#/split/sp5044093` (Statute tags) and
  `#/splits?u=28/2254`, desktop and phone width.
- Stamp changes reverted; re-run `sh scripts/stamp.sh` when merging.
