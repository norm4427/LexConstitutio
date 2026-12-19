# State appellate cases: one-state pilot (Illinois)

Storyboard content item 1 / roadmap C.1: state supreme court opinions, constitutional cases first, in the circuit-case
format with citing references, no West headnotes. Built in Claude Duet on 2026-12-18; branch `duet/state-cases-pilot`.

## Source: CourtListener's bulk files (rebuilt 2026-12-18)

The first version of this PR downloaded 639 volumes from static.case.law (the Caselaw Access Project's download site).
Its robots.txt (`User-agent: *` / `Disallow: /`) asks every script to stay off, which I only checked afterwards. Jack
chose to rebuild from CourtListener instead. Everything derived from that download is gone: the committed index files
were removed from this branch and the local copies were deleted. It remains in this PR's first commit, so squash-merge
the PR, and in the branch `duet/state-cases-data`, which the cloud session was not allowed to delete: delete that
branch without merging (step 0 below).

The pilot now reads the Free Law Project's quarterly bulk dumps (data CC0, opinions public domain), the same files the
circuit pages use: `python scripts/circuit_bulk.py download` puts them in `data/raw/cl-bulk/` (dockets, opinion-clusters,
opinions; the circuit pipeline's clusters stage fetches citations). No API and no key. The cloud session could not reach
storage.courtlistener.com and www.courtlistener.com answered 403, so nothing was downloaded here: the script was built
and tested on a small hand-written sample in the dump format, and the PC runs the real build.

CourtListener's court `ill` should cover the court's whole history, including decisions after 2011 (cited
"2015 IL 117000"), so those come in with no extra step. The PC run will show the actual first and last years.

## Why Illinois

- The storyboard's state-constitutions idea starts with Illinois, and the site already mirrors the Illinois statutes (ILCS).

## What the PR holds

- `scripts/build_state_cases.py`: `--extract il` (one pass over each dump: the court's dockets, their published clusters,
  citations and opinion text, with the citation links CourtListener put in the text), `--flag`, `--sample`, `--shards`,
  `--index`, `--upload`, `--all`. Opinion text is parsed with `build_circuits.parse_opinion`, as for the circuit pages.
- `docs/app-state-courts.js` and the route in `docs/app.js`:
  - `#/state-courts` (one state: goes straight to its court) and `#/state-court/il`: constitutional decisions by decade,
    newest first, with search, "U.S. Constitution only" and chips for the U.S. clauses most cited in the decade.
  - `#/state-court/il/<year>/<id>` (id = CourtListener cluster id): Overview (author, opinions, U.S. clauses, Illinois
    Constitution provisions named, U.S. Supreme Court cases cited, CourtListener link), Opinion (the site's reader,
    text from R2), Cited by (later decisions of the same court that cite it) and Authorities.
  - A "State courts" tab in the Cases switch.
- `docs/app-bluebook.js` reads `Ill.` and `Ill. 2d` citations; the page writes public-domain citations itself
  ("People v. Later, 2015 IL 117000").
- `scripts/r2_opinions_sync.py`: new part `state` (shards to `r2:opinions/state/op/`). `scripts/build_asof.py`: "Data as of" line.
- No data files: `docs/data/state-courts.js`, `docs/data/state-court-index/` and `docs/data/state-court-cite/` are
  written by the PC run. Until then `#/state-courts` says no state has been added yet.

Only the opinions are used. CourtListener's syllabus, headnote and summary fields are never read.

## The constitutional filter (RULES 3)

- U.S. Constitution: the circuit filter (`build_circuits.analyze` / `finalize`, threshold 2.0).
- Illinois Constitution: named references ("Ill. Const.", "constitution of this State", "1870 constitution", "art. II,
  sec. 2", "section 2 of article 2") plus weaker signals ("unconstitutional", "the constitution", "constitutional
  provision"); yes with at least one named reference and a score of 2.0, or weak signals alone reaching 2.5.
- A decision that says no constitutional question is involved is dropped unless the references are strong.

On the earlier CAP text the same rules (then RULES 2) kept 6,133 of 49,180 decisions, about 95% of them correctly in a
hand check; recall was not measured and some constitutional decisions were missed. The rules are unchanged, but the
text now comes from CourtListener, so the PC run should repeat the check: `--sample il 60` and read `flag_sample.md`.

## Checked here

- The whole pipeline (`--all il --dumps <sample>`) on five hand-written decisions in CourtListener's dump format: the
  other court's docket and the unpublished decision are left out; the headnote field never reaches the output; the two
  constitutional decisions are flagged and the contract case is not; authors ("Justice Clark" from the caption,
  "Per curiam" from the flag); Mapp v. Ohio is linked; the later decision's two citations of the earlier one become a
  cited-by entry with 2 mentions; the public-domain citation is chosen over the regional reporter.
- jsdom run of the real `index.html` on that output: landing, decade links, case page tabs, cited by, authorities,
  both citation formats, the opinion reader with the shard served as R2 would serve it, the message when the R2 file is
  missing, and the empty state with no data files. No console errors.
- Not checked: a real browser (desktop, phone, light and dark), and any real Illinois text: counts, sizes and filter
  quality come from the PC run.

## PC steps for Claude Code

0. Delete the old data branch: `git push origin --delete duet/state-cases-data` (it holds only the static.case.law text).
1. If `data/raw/cl-bulk/` lacks the 2026-09-30 dumps: `python scripts/circuit_bulk.py download`, and for the citations
   file `python -c "import sys; sys.path.insert(0, 'scripts'); import circuit_bulk; circuit_bulk.download('citations')"`.
2. `python scripts/build_state_cases.py --all il --workers 8`
3. `python scripts/build_state_cases.py --sample il 60` and read `data/raw/statecourts/il/flag_sample.md`.
4. `python scripts/r2_opinions_sync.py state`
5. Commit `docs/data/state-courts.js`, `docs/data/state-court-index/` and `docs/data/state-court-cite/` (about 6.5 MB
   on the CAP text; check the size), then run `sh scripts/stamp.sh` and `python scripts/fix_text.py`.
6. Open `#/state-courts` and one case's Opinion tab.

## Next steps (not started)

- The Illinois appellate court (CourtListener `illappct`), constitutional decisions only.
- A second state: a `STATES` entry (CourtListener court id, Bluebook abbreviation) and its constitution patterns in `RX_STCONST`.
- Link Illinois Constitution provisions to a reader page once the site has one.
