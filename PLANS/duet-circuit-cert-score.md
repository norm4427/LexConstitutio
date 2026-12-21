# Circuit decisions likely to reach the Supreme Court (Duet stream, round 3)

Branch `duet/circuit-cert-score`. Storyboard item: circuit courts phase 4, "likely to go to the Supreme Court" score and
watchlist (PLANS/circuit-courts.md, phase 4 and "Likelihood scoring"). Built in a cloud session from the circuit index in
`docs/data` and the opinion text on the public R2 mirror. Older circuit years and `build_split_signals.py --shards` stay PC work.

## What it adds

- **`#/circuits/watchlist`** ("Supreme Court decision watchlist"): published decisions of the last 400 days, scored on case and opinion features, shown as a multiple of the usual rate (never a bare probability) with the inputs that raise
  it. Lists decisions at least twice the usual rate plus any with a petition pending or granted; tabs for no petition yet /
  petition pending / granted, court filter, constitutional-only box. A closed "How the score works" panel gives the backtest.
  Linked from the circuit courts home page and the Cases menus (index.html).
- **Case-page panel**: a circuit decision on the watchlist shows "Supreme Court decision watchlist" with its multiple, its
  percentile among recent decisions and the reasons, under the petition panel.
- **Daily rescoring**: the circuit refresh workflow runs `build_cert_score.py --score` after it adds new opinions (pure Python,
  reads new opinions' text from their shards or the R2 mirror, caches it in the Actions cache) and commits
  `docs/data/cert-score.js` with the index.

## Model

- Outcome: a linked Supreme Court decision within two years (730 days) of the circuit decision (`rv` from scotus_lower.py; the same
  outcome as the unused Dec 12 draft `circuit_forecasts.py`, which this replaces).
- Population: published decisions 2010 on with a reporter cite outside the Federal Appendix. scotus_lower.py finds the decision
  below by its reporter cite, so decisions with no cite (9,415) and Federal Appendix decisions (22,084) had zero hits for a
  measurement reason, not a real one; they are left out of training. Recent decisions without a cite yet are still scored
  (no input uses the cite).
- Inputs (all known on the decision date): court; constitutional flag, clause families and number of clauses; Supreme Court
  cases relied on (only those decided before the decision; count and recent count); kind of parties from the caption
  (federal prosecution, case against the United States, immigration, habeas, federal agency, state, company, In re); panel of
  six or more judges (en banc); and phrases in the decision's own text read from the R2
  mirror: a dissent or concurrence, split language, disagreeing with or joining other circuits, first impression, "the Supreme
  Court has not decided", a law held unconstitutional, en banc discussion, certiorari, the Solicitor General, qualified
  immunity, capital case, number of other circuits named, length.
- Found on the way: CourtListener stopped splitting dissents into their own opinion records in 2020, so the index's `op` list
  shows no dissent at all for 2020-2026 (and no per curiam). Dissents now come from the text ("I respectfully dissent",
  ", dissenting", "the dissent"), and the `op`-based inputs are not used.
- Ridge logistic regression on standardized inputs (numpy, no sklearn). The penalty (300) was picked on 2016-2019 and then
  checked on 2020-2023. The intercept is reset to the rate of the latest three closed years, because the Court takes fewer
  cases than in 2010.

## Checks

Reproduced the original fit and reran with the same cached opinion features, annual folds and penalty (300).
The outcome requires a linked decision. Granting certiorari alone does not count.
The present-day split directory can incorporate later cases, so both fitting and daily scoring now exclude it.
Split language in each opinion remains. Archived texts may incorporate amendments or rehearings.


Held-out years 2016-2023: 31449 published decisions, 218 with a linked Supreme Court decision within 730 days.
Each year is predicted by a model fitted only on decisions whose window had closed before that year began (years up to T-3).
Opinion text read for 100.0% of decisions.

| | AUC | Avg. precision | Log loss | Brier | Expected hits | Hits in top 1% | top 5% | top 10% | top 100 a year |
|---|---|---|---|---|---|---|---|---|---|
| Original with directory | 0.7985 | 0.0311 | 0.03753 | 0.006824 | 247.4 | 16 | 66 | 105 | 34 |
| Without directory | 0.7972 | 0.0306 | 0.03757 | 0.006825 | 248.3 | 17 | 62 | 104 | 37 |
| Dec 12 draft (constitutional x SC cites) | 0.7121 | 0.0174 | 0.03922 | 0.006847 | 246.9 | 10 | 29 | 62 | 15 |
| Dissent or not | 0.6964 | 0.0172 | 0.0393 | 0.006846 | 230.2 | 10 | 35 | 67 | 19 |
| Base rate | 0.5443 | 0.0077 | 0.04131 | 0.006883 | 226.5 | 0 | 6 | 15 | 2 |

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
