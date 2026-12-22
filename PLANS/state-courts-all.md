# State courts: every state's high court, then the intermediate appeals courts

Follows PLANS/duet-state-cases.md (Illinois) and PLANS/duet-state-courts-more.md (eight states), which explain the source, the
constitutional filter and the pages. Started Dec 21, 2026 on Jack's go-ahead (state supreme courts first, then intermediate courts).

## How it is built

`.github/workflows/state-courts.yml` (run by hand) does the whole build on GitHub's runners, so it needs neither the PC nor its
63 GB of bulk files: the dumps are read as they download. `extract` makes one artifact per court; `build` filters, writes the
reader files and the index, and with `upload` on puts the opinions and citing lists on R2. Then, in a checkout:

1. Read `sample-<st>.md` in each `ix-<st>` artifact (40 flagged decisions, 20 near misses). Fix rules, not single cases, and run
   `build` again from the same extract (`extract` off, `extract_run` = its run id).
2. `python scripts/build_state_cases.py --collect DIR` with the downloaded artifacts.
3. `sh scripts/stamp.sh`, `python scripts/fix_text.py`, commit. The push copies `site-data/state-court-index/` to R2.

## Settings

`scripts/state_court_settings.py`: one entry per court, with the reporters, the constitutions' years and how opinions cite them.
Kentucky joins two CourtListener courts (its high court was the Court of Appeals until 1976). Texas and Oklahoma have two high
courts, so the criminal ones are `txcr` and `okcr`. The District of Columbia has no constitution of its own.

## Decisions about the data

- A LEXIS or WL number is never shown as a decision's citation. (1,074 Delaware decisions showed one until this rebuild.)
- CourtListener files some lower court decisions under the high court (about 4,700 in Pennsylvania). A record whose reporters are
  only a lower court's is left out.
- The decade indexes are in `site-data/state-court-index/` and served from R2: all states together would add about 40 MB to GitHub Pages.
- CourtListener files Kentucky's Court of Appeals under one id (`kyctapp`) for its years as the high court (to 1975) and as the
  intermediate court (since 1976), and some old Virginia high court decisions under the 1985 Court of Appeals. `cl_court` entries
  with years split them by date.

## Intermediate appeals courts

`APPEALS` in `state_court_settings.py`: 45 courts, constitutional decisions only, each with its state's constitution settings. Texas and
Florida cite the district ("Tex. App.—Dallas"). Trial courts are left out.
