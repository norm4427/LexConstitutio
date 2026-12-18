# Duet stream 5: opinion reader coverage (Dec 18, 2026)

Storyboard: features track item 4, "the remaining Supreme Court opinions into the reader". Branch duet/opinion-coverage.
Done in a Claude Duet cloud session. First pass: no source was reachable, so code only. Second pass (same day, after Jack
allowed supremecourt.gov, govinfo.gov, static.case.law and others for the cloud): every PDF was downloaded and parsed here,
which found and fixed three parser bugs (below). The R2 upload needs the PC's rclone credentials, and the CAP download is
left for Jack to decide (robots.txt, below). Nothing in docs/ changes, so no stamp.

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
(one-line dispositions such as Republic of Hungary v. Simon, and Wilkinson v. Garland, a full opinion that now parses: second pass).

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

## Second pass: PDFs downloaded and parsed in the cloud

- All 63 PDF targets downloaded (supremecourt.gov at its robots Crawl-delay of 1 s, floor 1.5 s; govinfo.gov, whose robots
  allows /content/). tile.loc.gov is still closed to the cloud, but GovInfo serves the same bound-volume PDFs
  (usrep578403.pdf = USREPORTS-578-403.pdf), so `fetch_url()` now fetches every LoC link from GovInfo.
- **52 new opinions parse** (Riley v. California, Whole Woman's Health v. Hellerstedt, Glossip v. Gross, Zubik v. Burwell,
  Wilkinson v. Garland, ...). The other 11 are one-line rulings with no opinion (affirmed by an equally divided Court,
  dismissed as improvidently granted: LeDure, Friedrichs, United States v. Texas, Emulex, ...): left out on purpose.
- Parser bugs found on real PDFs and fixed in `build_opinions_slip.py` (they affect the opinions already on R2 too):
  1. A "* * *" section break was taken for the first page's counsel footnote, so **the rest of that page was dropped**.
     286 of the 352 Court PDFs for 2021-2025 have one.
  2. In the preliminary prints the footnote number is set on its own line ("1" / "This second step..."), which the
     footnote rule did not match, so **footnotes were run into the opinion text as paragraphs**. Footnotes found in the
     352 PDFs: 179 before, 3,094 after (269 opinions had none before).
  3. "Page Proof Pending Publication" watermark lines and typesetter slugs ("601US1 Unit: $U10 [...]") sat between page
     numbers, running heads and author lines, so page heads leaked into the text and **separate opinions were merged into
     the one before** (Carson v. Makin: the two dissents were part of the majority). Opinions found: 712 before, 872 after.
  Old vs new parser on the 352 PDFs: text plus footnotes 24.50 M to 25.07 M characters; 335 changed, 17 the same, none
  lost more than 81 characters (moved footnote markers).
- Also: `one_line_ruling()` drops a bound-volume one-liner whose amicus list passed the length test (579 U.S. 547), and
  `parse_raw()` (text in, shards out) lets the tests run without PDFs. Three new tests cover the fixes.
- The shards built here (52 new, about 3 MB; 352 rebuilt, about 25 MB) are not committed: the PC rebuilds the same files
  from the same PDFs in a few minutes, and the repo is near GitHub's limit.

### CAP: not downloaded from the cloud

static.case.law's robots.txt is `User-agent: * / Disallow: /`, so a script should not fetch from it, and the cloud did not.
Batches 1 and 2 downloaded the other 231 volumes from the same host on the PC. CAP publishes these CC0 zips for bulk
download, so the PC run was Jack's call. **Decision (Dec 18 2026, Jack): skip it for now. The PC should not run
`build_opinions_r2.py --all` or `--fetch`.** The fetch fix stays in this PR so the volumes can be built later from CAP or
another copy if that changes; if it ever runs, one volume at a time is gentler (`ThreadPoolExecutor(3)` in do_fetch).

## Checked / not checked

- Checked: `python -m unittest tests.test_opinion_coverage tests.test_cfr tests.test_state_materials` passes; the coverage
  numbers match op-index.js; `build_opinions_slip.targets()` now lists 63 cases (6 court PDFs, 34 LoC, 23 GovInfo).
- Second pass: 15 tests pass; 52 bound-volume and Court PDFs parse; the old/new comparison above; spot-read Wilkinson v.
  Garland (4 opinions, footnotes 1-3 anchored, no running heads or slugs left) and Whole Woman's Health (36 footnotes
  across the dissents, subsection numbers "1", "2" kept as headings).
- Not checked: a real CAP download (robots, above), and how the rebuilt shards look in the reader in a browser.

## PC run (Jack's Claude Code project)

From the repo root, after merging:

1. `python scripts/build_opinions_slip.py --fetch` (63 PDFs, about 20 MB; most from govinfo.gov), then
   `python scripts/build_opinions_slip.py --build --force` (52 new shards, and every Court-PDF shard rebuilt with the three
   fixes: expect "built" near 400 and 11 "too short"/"no parse"), then `python scripts/build_opinions_r2.py --upload`.
   Spot-check Carson v. Makin (three opinions) and Wilkinson v. Garland (footnotes) in the reader.
2. Skipped (Jack, Dec 18 2026): do not run the CAP download (`build_opinions_r2.py --all` or `--fetch`, about 338 volumes,
   ~14,600 opinions). The 14,626 cap-volume-skipped cases stay without text for now.
3. `python scripts/opinion_coverage.py --write`, then rebuild the opinion full-text search
   (`python scripts/build_fulltext_index.py`, then `python scripts/r2_opinions_sync.py search`).
4. `sh scripts/stamp.sh`, `python scripts/fix_text.py`, commit docs/data/op-index.js and ops/opinion-coverage.md.

If step 1 is skipped, scotus_daily.py's `build_opinions_slip.py --all` still builds the 52 new ones on its next run, but
does not rebuild the existing shards (no `--force`).

Repo size: this PR adds about 35 KB. The shards go to R2 only; no data branch was needed.

## Left

- Six recent per curiams have no PDF link in scotus.js (Pitts v. Mississippi and Clark v. Sweeney 607 U.S. 1 and 7, Zorn v.
  Linton, District of Columbia v. R.W., Goldey v. Fields, Hamm v. Smith): they come from the Supreme Court Database with no
  `pdf`. Once scotus_daily.py (or a by-hand fix) gives them their supremecourt.gov PDF, the slip builder takes them.
- 309 CAP cases with no usable text and 22 order PDFs stay as they are.
- `build_opinions.py --fetch` (batch 1) still treats any cache as done; it is not run any more, so it was left alone.
