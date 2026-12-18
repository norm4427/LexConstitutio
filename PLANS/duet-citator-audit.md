# Duet stream 6: citator audit (Dec 18 2026)

Report: `ops/citator-audit-2026-12.md`. Branch `duet/citator-audit`.

- Opinion mirror and CourtListener were 403 from the cloud; the audit read opinion text already in the repo
  (`docs/data/op`, `docs/data/csc`). Samples: 50 SC cases (seed 20261218), 100 circuit decisions (seed 20261218).
- Fixed in `scripts/build_circuit_citator.py`: one decision listed twice (shared cite, same court + docket) now resolves;
  Supreme Court reversal/vacatur carried across opinions of the same appeal; `--fetch --rescan`.
- Not run here: the rescan and the ccit rebuild (PC, needs the mention cache). `docs/data/ccit/` is unchanged in this PR.
- Left for review: missing review links from `scotus_lower.py` (Southern Union, Horne); index entries with no Federal
  Reporter cite; whether Lochner and Collector v. Hubbard (in part) join the verified overruled list.
