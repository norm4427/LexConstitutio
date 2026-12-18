# Duet stream 5: opinion reader coverage (Dec 18, 2026)

Storyboard: features track item 4, "the remaining Supreme Court opinions into the reader". Branch duet/opinion-coverage.
Done in a Claude Duet cloud session, which cannot reach static.case.law, supremecourt.gov, tile.loc.gov, govinfo.gov or the
R2 mirror: the code is here, the downloads and the R2 upload are a PC run (below). Nothing in docs/ changes, so no stamp.

## What was found

`python scripts/opinion_coverage.py` (new) counts the site's cases without opinion text and says why. On main today:
**13,949 of 29,116 cases have text; 15,167 do not.**

| Reason | Cases |
|---|---:|
| CAP volume never downloaded (bug, below) | 14,626 |
| CAP has no usable text (orders, short per curiams) | 309 |
| no PDF link (recent per curiams listed only by SCDB; orders) | 147 |
| bound U.S. Reports PDF on LoC/GovInfo, vols 573-601 (not a target until now) | 57 |
| other PDF (order lists, back matter) | 22 |
| supremecourt.gov PDF not yet parsed | 6 |

The 2020-2025 slip opinions were already done: `build_opinions_slip.py` (Dec 3) parses the Court's PDFs and
`scotus_daily.py` runs it for every new decision. 2020s: 412 of 439 cases have text. Of the 27 without, 22 have no PDF
link or an order-list PDF (orders, dismissals, recent SCDB-only per curiams) and 5 have a Court PDF the builder skipped
(one-line dispositions such as Republic of Hungary v. Simon, and Wilkinson v. Garland, a full opinion: see Left).

**The big gap was a bug, not missing CAP text.** PLANS/opinion-reader.md put the ~14,000 missing cases down to "cases CAP
lacks or has only as orders". They are ordinary opinions (United States v. Dixon, Elfbrandt v. Russell, NLRB v. General
Motors, Thompson v. North American Stainless...). Cause: batch 1 (`build_opinions.py --fetch`) cached each U.S. Reports
volume it touched as `data/raw/opinions_html/us-<vol>.json.gz` holding only its own 763 cases. Batch 2
(`build_opinions_r2.py --fetch`) writes the same path and treated any existing file as done, so it never downloaded those
volumes again and built nothing from them. The split in op-index.js shows it: 337 of the 339 volumes with a batch-1 shard
have no R2 shard at all, and all 231 volumes without a batch-1 shard were built. Volume 44 (49 cases) has neither and is
retried too.

## What changed

- `scripts/build_opinions_r2.py`: a cached volume counts as done only if it holds every wanted case or the case is recorded
  as absent from CAP (`<vol>.absent.json`); otherwise the zip is downloaded again and merged into the cache (batch 1's cases
  are kept). Failed downloads get one slow retry; failures go to `data/raw/opinions_html/fetch_failed.json`, and the fetch
  ends with a count of wanted cases still not cached. `--vols 150-199,384` limits a fetch.
- `scripts/build_opinions_slip.py`: targets also include 2014+ cases in volumes 573 on whose linked PDF is the bound volume's
  per-case PDF on tile.loc.gov or govinfo.gov (57 cases: Riley v. California, Whole Woman's Health v. Hellerstedt, Glossip
  v. Gross, ...). Source line says which. Volumes 1-572 stay with CAP. Each host is fetched at its robots.txt Crawl-delay
  (at least 1.5 s); a robots Disallow or a 401/403/429 stops the run; a response that is not a PDF is skipped.
- `scripts/opinion_coverage.py` (new): the report above; `--write` writes ops/opinion-coverage.md, `--ids` lists every case,
  `--cache` (PC) says how many missing CAP cases the volume cache already holds.
- `tests/test_opinion_coverage.py` (new, no network): reasons, the cache bug (a batch-1 cache with one case, a fake CAP zip,
  merge, absent list, no second download), `--vols`, PDF URL kinds, robots handling, no bound target in CAP volumes.
- README entries for the three scripts; a log line in PLANS/opinion-reader.md.

## Checked / not checked

- Checked: `python -m unittest tests.test_opinion_coverage tests.test_cfr tests.test_state_materials` passes; the coverage
  numbers match op-index.js; `build_opinions_slip.targets()` now lists 63 cases (6 court PDFs, 34 LoC, 23 GovInfo).
- Not checked: a real CAP download, and parsing a bound-volume PDF. The parser reads "Cite as:" running heads, which the
  bound volumes from 573 on print like the preliminary prints, but no sample PDF could be fetched here. Spot-check two
  or three after the PC run (Riley v. California 573 U.S. 373, Glossip v. Gross 576 U.S. 863).

## PC run (Jack's Claude Code project)

From the repo root, after merging:

1. `python scripts/opinion_coverage.py --cache` (how many CAP volumes need a download; expect about 338)
2. `python scripts/build_opinions_r2.py --all > data/raw/op_r2.log 2>&1` detached: about 338 CAP zips (3 at a time),
   about 14,600 new shards in data/raw/op_r2/ (estimate ~300 MB raw at batch 2's 20 KB a shard), upload to R2, rewrites
   docs/data/op-index.js. Check the last "fetch done" and "build done" lines and fetch_failed.json.
3. `python scripts/build_opinions_slip.py --all` (the 57 bound-volume cases; scotus_daily.py would also pick them up on its
   next run). Spot-check as above; a PDF that does not parse is logged "no parse" and left out.
4. `python scripts/opinion_coverage.py --write`, then rebuild the opinion full-text search
   (`python scripts/build_fulltext_index.py`, then `python scripts/r2_opinions_sync.py search`) so the new opinions are
   searchable.
5. `sh scripts/stamp.sh`, `python scripts/fix_text.py`, commit docs/data/op-index.js (grows about 300 KB) and
   ops/opinion-coverage.md.

Repo size: this PR adds about 30 KB. The shards go to R2 only; no data branch was needed.

## Left

- Six recent per curiams have no PDF link in scotus.js (Pitts v. Mississippi and Clark v. Sweeney 607 U.S. 1 and 7, Zorn v.
  Linton, District of Columbia v. R.W., Goldey v. Fields, Hamm v. Smith): they come from the Supreme Court Database with no
  `pdf`. Once scotus_daily.py (or a by-hand fix) gives them their supremecourt.gov PDF, the slip builder takes them.
- Wilkinson v. Garland (601 U.S. 209, 2024) has a Court PDF but no shard: the PC log of `build_opinions_slip.py --build`
  should say "no parse" or "too short" for it; worth one look.
- 309 CAP cases with no usable text and 22 order PDFs stay as they are.
- `build_opinions.py --fetch` (batch 1) still treats any cache as done; it is not run any more, so it was left alone.
