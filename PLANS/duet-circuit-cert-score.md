# Circuit decisions likely to reach the Supreme Court (Duet stream, round 3)

Branch `duet/circuit-cert-score`. Storyboard item: circuit courts phase 4, "likely to go to the Supreme Court" score and
watchlist (PLANS/circuit-courts.md, phase 4 and "Likelihood scoring"). Built in a cloud session from the circuit index in
`docs/data` and the opinion text on the public R2 mirror. Older circuit years and `build_split_signals.py --shards` stay PC work.

## What it adds

- **`#/circuits/watchlist`** ("Likely to reach the Supreme Court"): published decisions of the last 400 days, scored on inputs
  known the day the court ruled, shown as a multiple of the usual rate (never a bare probability) with the inputs that raise
  it. Lists decisions at least twice the usual rate plus any with a petition pending or granted; tabs for no petition yet /
  petition pending / granted, court filter, constitutional-only box. A closed "How the score works" panel gives the backtest.
  Linked from the circuit courts home page and the Cases menus (index.html).
- **Case-page panel**: a circuit decision on the watchlist shows "Likely to reach the Supreme Court" with its multiple, its
  percentile among recent decisions and the reasons, under the petition panel.
- **Daily rescoring**: the circuit refresh workflow runs `build_cert_score.py --score` after it adds new opinions (pure Python,
  reads new opinions' text from their shards or the R2 mirror, caches it in the Actions cache) and commits
  `docs/data/cert-score.js` with the index.

## Model

- Outcome: the Supreme Court decided the case within 730 days of the circuit decision (`rv` from scotus_lower.py; the same
  outcome as the unused Dec 12 draft `circuit_forecasts.py`, which this replaces).
- Population: published decisions 2010 on with a reporter cite outside the Federal Appendix. scotus_lower.py finds the decision
  below by its reporter cite, so decisions with no cite (9,415) and Federal Appendix decisions (22,084) had zero hits for a
  measurement reason, not a real one; they are left out of training. Recent decisions without a cite yet are still scored
  (no input uses the cite).
- Inputs (all known on the decision date): court; constitutional flag, clause families and number of clauses; Supreme Court
  cases relied on (only those decided before the decision; count and recent count); kind of parties from the caption
  (federal prosecution, case against the United States, immigration, habeas, federal agency, state, company, In re); panel of
  six or more judges (en banc); listed in a split on this site; and phrases in the decision's own text read from the R2
  mirror: a dissent or concurrence, split language, disagreeing with or joining other circuits, first impression, "the Supreme
  Court has not decided", a law held unconstitutional, en banc discussion, certiorari, the Solicitor General, qualified
  immunity, capital case, number of other circuits named, length.
- Found on the way: CourtListener stopped splitting dissents into their own opinion records in 2020, so the index's `op` list
  shows no dissent at all for 2020-2026 (and no per curiam). Dissents now come from the text ("I respectfully dissent",
  ", dissenting", "the dissent"), and the `op`-based inputs are not used.
- Ridge logistic regression on standardized inputs (numpy, no sklearn). The penalty (300) was picked on 2016-2019 and then
  checked on 2020-2023. The intercept is reset to the rate of the latest three closed years, because the Court takes fewer
  cases than in 2010.

## Checks (December 20, 2026)

Rolling backtest: each year 2016-2023 is scored by a model fitted only on decisions whose window closed before that year
(years up to T-3); 31,449 decisions, 218 decided by the Court. Full table: `data/raw/circuits/certscore/backtest.md` (PC copy).

| | AUC | Avg. precision | Log loss | Brier | Hits in top 5% | Hits in top 10% |
|---|---|---|---|---|---|---|
| This model | 0.799 | 0.031 | 0.0375 | 0.00682 | 66 (30%) | 105 (48%) |
| Dec 12 draft (constitutional x SC cases cited) | 0.712 | 0.017 | 0.0392 | 0.00685 | 29 | 62 |
| Dissent or not | 0.696 | 0.017 | 0.0393 | 0.00685 | 35 | 67 |
| Base rate | 0.544 | 0.008 | 0.0413 | 0.00688 | 6 | 15 |

- Beats every baseline on every measure; `--fit` refuses to write if it doesn't. Penalty chosen on 2016-2019 (AUC 0.81), then
  2020-2023 alone: AUC 0.79 (the draft scores 0.71 on all years). Year by year AUC 0.71-0.87.
- Opinion text adds about 0.05 AUC over the same model without it (0.75 to 0.80, same years and penalty) and 20 more hits
  in the top 10% (85 to 105), mostly from dissents, split language and the number of circuits discussed.
- Sanity check on the current list: of the 10 decisions from the last 13 months the Court has already granted, 5 score in the
  top 10% (two at the very top: the New Jersey rifle clubs en banc case and Goldman Sachs v. Brown), without any petition
  input. 3,449 recent decisions scored; 490 listed (273 with no petition yet, 207 pending, 10 granted).
- Strongest inputs (per SD): Supreme Court cases relied on, other circuits named, a dissent, federal prosecution (down),
  split language, en banc. Calibration: expected 247 hits against 218 actual on the held-out years.
- The pages were rendered in jsdom (watchlist, filters, method panel, a case page with the panel, the circuits home page) with
  no script errors. No real browser here, so layout at 1200px and 360px, light and dark, is not verified.

Known limits: a decision amended after rehearing has the amended text on R2, so a dissent from denial of rehearing en banc can
count for an older decision (it is known before any petition is due). Decisions whose petition was denied, dismissed or
GVR'd drop off the list; decisions with no petition found may simply be past their deadline (the list keeps 400 days).

## Files

- `scripts/build_cert_score.py` (new): `--text` (signals from opinion text into `data/raw/circuits/certscore/text.jsonl`,
  local shards first, else the R2 mirror), `--fit` (fit, backtest, write), `--score` (rescore with the saved model, no numpy),
  `--test` (unit checks).
- `docs/data/cert-score.js` (new, 68 KB): model weights, backtest, watchlist.
- `docs/app-circuits.js`, `docs/styles-circuits.css`: the page, the case-page panel, the home-page link.
- `docs/index.html`: menu and site-map links (no version stamps; the integrator re-runs stamp.sh).
- `.github/workflows/circuit-refresh.yml`: the `--score` step, `cert-score.js` in the commit list, the text cache in the
  Actions cache.
- `README.md`: the new script.

## Left for the PC

- Merge, then `sh scripts/stamp.sh` and `python scripts/fix_text.py`.
- Optional: drop the text cache from branch `duet/circuit-cert-score-data` into `data/raw/circuits/certscore/text.jsonl`
  (gunzip) so a refit doesn't re-read 80,000 opinions; or run `python scripts/build_cert_score.py --text` with the local
  shards (fast).
- Refit when the circuit index or the Supreme Court links change a lot (each quarterly CourtListener dump, or after
  `scotus_lower.py`): `python scripts/build_cert_score.py --text --fit`, read `data/raw/circuits/certscore/backtest.md`,
  commit `docs/data/cert-score.js`.
- Check the page and panel in a real browser at 1200px and 360px, light and dark.
- `scripts/circuit_forecasts.py` and `docs/data/circuit-forecasts.js` (the Dec 12 draft, shown nowhere) can be deleted.
