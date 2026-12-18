# State appellate cases: one-state pilot (Illinois)

Storyboard content item 1 / roadmap C.1: state supreme court opinions, constitutional cases first, in the circuit-case
format with citing references, no West headnotes. Built in Claude Duet on 2026-12-18; branch `duet/state-cases-pilot`,
data on `duet/state-cases-data`.

## robots.txt: read this first

All 639 volumes were downloaded by script from static.case.law on 2026-12-18. That host's robots.txt (read
afterwards, at 20:41 UTC the same day) says `User-agent: *` / `Disallow: /`, which asks every script to stay off the whole
site. I did not check it before downloading, which was a mistake. The data itself is CC0 and the opinions are public
domain, so the question is the host's request, not the licence. Jack decides whether to keep this pilot's data, rebuild
it another way (for example CourtListener's bulk files, which carry the same CAP text), or drop it. No more downloads from
static.case.law were made after this was found, and the "rebuild" PC step below should not be used unless Jack says so.

## Why Illinois

- The Caselaw Access Project (CAP, Harvard Law School Library) made Illinois fully open first, and every Illinois Supreme
  Court reporter is on static.case.law: Illinois Reports (`ill`, 1819-1953, 415 volumes) and Illinois Reports 2d
  (`ill-2d`, 1953-2011, 224 volumes). The opinions are public-domain court documents; CAP's own data is CC0.
- The storyboard's state-constitutions idea starts with Illinois, and the site already mirrors the Illinois statutes (ILCS).
- No account, key, login or paid source is needed. CourtListener was not used (its API needs an account).

## What was built

| | |
|---|---|
| Decisions downloaded | 49,180 Illinois Supreme Court decisions, 1819-2011 (639 of 639 volumes, 0 failures) |
| Constitutional decisions on the site | 6,133 (2,061 on the U.S. Constitution, the rest on the Illinois Constitution) |
| Site data (committed on the pilot branch) | 6.5 MB: `docs/data/state-court-index/il-<decade>.js` 1.4 MB, `docs/data/state-court-cite/il-<decade>.js` 4.9 MB, `docs/data/state-courts.js` 4 KB |
| Opinion text (reader shards) | 6,133 files, 155 MB raw (161 MB on disk), 28 MB as `tar.xz` on the data branch; meant for R2 at `state/op/il/<year>/<id>.js` |
| CAP download cache (not committed) | 371 MB in `data/raw/statecourts/cap/il/` |

Pages (`docs/app-state-courts.js`, routes added in `docs/app.js`):

- `#/state-courts` and `#/state-court/il`: the court's constitutional decisions by decade (newest first), search by name,
  justice or citation, "U.S. Constitution only", chips for the U.S. clauses most cited in that decade.
- `#/state-court/il/<year>/<id>` with tabs Overview (author, opinions, U.S. clauses, Illinois Constitution provisions,
  U.S. Supreme Court cases cited, link to CAP's copy), Opinion (the site's opinion reader, text from R2), Cited by (later
  constitutional decisions of the same court that cite it, with mention counts) and Authorities (U.S. Supreme Court cases
  and earlier Illinois Supreme Court decisions it cites).
- "State courts" tab added to the Cases switch (Supreme Court | Circuit courts | Circuit splits | Compare circuits | State courts).
- `docs/app-bluebook.js` now recognises `Ill.` and `Ill. 2d` citations, so "Copy citation" gives e.g.
  *People v. Ouellette*, 78 Ill. 2d 511 (1979).
- `scripts/build_asof.py`: "Data as of" line for the state court pages. `scripts/r2_opinions_sync.py`: new part `state`.

Only the court's opinions are shown. CAP's head matter (the reporter's syllabus, headnotes and counsel) is not shown or stored.
Decisions whose volume CAP rates below 0.6 OCR confidence carry a "Scan quality low" note.

## How a decision is marked constitutional (`scripts/build_state_cases.py`, RULES 2)

- U.S. Constitution: the same scoring as the circuit filter (`build_circuits.analyze` / `finalize`, threshold 2.0).
- Illinois Constitution: named references ("Ill. Const.", "constitution of this State", "1870 constitution", "art. II,
  sec. 2", "section 2 of article 2") plus weaker signals ("unconstitutional", "the constitution", "constitutional
  provision"); yes when there is at least one named reference and the score reaches 2.0, or the weak signals alone
  reach 2.5.
- Veto: "no constitutional question is involved" style transfers, unless the opinion has strong references anyway.

Hand checks (`data/raw/statecourts/il/flag_sample.md`, not committed): 40 flagged decisions were nearly all right (one
transfer for want of a constitutional question slipped through); 14 decisions added only by the weak signals were 13
right. Precision is about 95%. Recall is not measured: a sample of near misses shows some constitutional decisions left
out (for example a remedy-clause case and fair-trial cases that never name the constitution, and OCR misreads such as
"art. Ill"). 1,549 unflagged decisions score at least 1.5 and would be the place to widen the filter.

## Not checked

- No real browser: tested in jsdom only (list, decade and filter links, search, case page tabs, opinion reader with a
  local shard, the error message when the R2 file is missing, not-found page, the court switch on the circuit pages).
  Desktop and phone layout and light and dark themes still need a look.
- The opinion tab shows "could not be loaded" until the shards are on R2 (see PC steps).
- Overruled or questioned status is not computed; the case page says so.
- Justice names come from CAP's captions and OCR: 48 decisions have no author shown; old ones show the commissioner
  where one wrote the opinion. The opinion reader still shows the raw caption ("MR. JUSTICE UNDERWOOD").
- U.S. Constitution links inside Illinois opinions: "Art. II, § 2" style references are only linked to the U.S.
  Constitution when "United States" or "federal" is nearby, to avoid sending Illinois provisions to the federal text.
  Not every case was checked.
- Decisions after 2011 (public-domain citations like "2011 IL 110000") are not in CAP. They would come from
  CourtListener's bulk files (court id `ill`) on the PC.

## PC steps for Claude Code

1. Put the shards in place, either from the data branch:
   ```
   git fetch origin duet/state-cases-data
   git show origin/duet/state-cases-data:data/statecourts/state-shards.tar.xz.part-aa > part-aa   # and -ab, then:
   cat part-aa part-ab > state-shards.tar.xz && tar -xJf state-shards.tar.xz -C data/raw/statecourts
   ```
   or rebuild them (downloads ~370 MB from static.case.law; only if Jack accepts the robots.txt question above):
   ```
   python scripts/build_state_cases.py --all il
   ```
2. Upload them: `python scripts/r2_opinions_sync.py state` (or `python scripts/build_state_cases.py --upload`).
3. Open `#/state-court/il/1979/3075987?tab=opinion` (People v. Ouellette) and check that the opinion loads.
4. The data branch can then be deleted without merging; nothing on it is needed by the site.

## Next steps (not started)

- Post-2011 Illinois decisions from CourtListener bulk data.
- The Illinois appellate court (CAP `ill-app`, `ill-app-2d`, `ill-app-3d`), constitutional ones only.
- A second state with CAP coverage (the script takes a `STATES` entry: reporters, court name, Bluebook abbreviation and
  the state-constitution patterns in `RX_STCONST`).
- Link Illinois Constitution provisions to a reader page once the site has one.
