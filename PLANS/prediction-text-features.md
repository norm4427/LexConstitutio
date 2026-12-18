# Plan: text features for the vote and split predictions

Planning only (Dec 3, 2026). Nothing in the model, site or data was changed. Numbers below were read from the shipped
`docs/data/models.js` (version 3, built Nov 26) and from SCDB (`data/raw/scdb/csv/`) with small scripts.
Owner's request: study case text to fix two faults (too many 6-3 reverse headlines, 9-0 not ruled out), hold out a test set,
and adopt a new model only if it predicts better. Sources must be free to reuse, and bulk reading goes to the local model.

## 1. How the current model works (`scripts/build_models.py`)

- **Rows**: one row per justice per argued case since OT1946 with a winning party (`decisionType` 1, 6, 7). Label: voted for the
  petitioner (to reverse or vacate) versus the respondent.
- **Per-justice model** (`pooled` gradient-boosted trees over all justices, a random forest since 1986, averaged = `ens`),
  refit term by term on earlier terms only. Validation terms 2016-2021, locked test terms 2022-2025.
- **Features** (about 40): issue area, lower-court group, party classes, jurisdiction; the justice's earlier liberal / petitioner /
  dissent rates (overall and by issue); lower-court direction (`lcLib`) times the justice's lean; Solicitor General side, CVSG;
  merits and cert amicus counts by side; oral-argument question counts, words, interruptions, first and last question by side
  (from `data/raw/transcripts/features.json`, OT2004 on); Martin-Quinn score; Court-wide reversal trend.
- **"SCDB-coded" vs "pending-case" versions**: the SCDB version uses fields that a pending case does not have (issue code, law
  type, cert reason, disposition below, lower-court disagreement, parties). The pending version, which is the one the site shows,
  replaces issue and lower-court direction with classifiers (`issue_estimates`: 73.4% held-out accuracy, `lc_estimates`: 70.1%
  against a 54.9% base) trained on the question presented, the docket summary and the party classes (TF-IDF plus logistic
  regression, `text_model`).
- **Split**: the nine probabilities are kept exactly as margins. A mixture adds "all nine for the petitioner" (weight w+) and
  "all nine for the respondent" (w-), each a share kappa of its Frechet bound (w+ <= min p_j, w- <= min(1-p_j)); otherwise votes follow a
  two-factor latent model (a Court-wide factor and a lean-weighted factor). kappa is a logistic in four things: spread of the nine
  predictions, the Court's lean, amicus participation, spread of argument questioning. `check_splits()` aborts the build if
  P(9-0 reverse) > min P(reverse), P(9-0 affirm) > min P(affirm), or expected votes disagree with the margins. **Keep all of this.**

## 2. The problem, measured

Locked test terms 2022-2025, 226 argued cases (`calib.eval.joint`):

| | Model's headline split | Actual |
|---|---|---|
| 9-0 either way | 158 cases (70%) | 102 (45%) |
| 8-1, 7-2, 5-4 together | 9 (4%) | 66 (29%) |
| 6-3 | 59 (26%) | 58 (26%) |

- Headline split hit rate 36.7%, against 30.5% for always guessing "9-0" and 35.4% for the previous model. On 226 cases a 95%
  interval is about plus or minus 6 points, so the current model is **not distinguishable from a history-frequency guess** on split.
- Winner accuracy 73.0% against 66.4% for "always reverse"; individual-vote accuracy 72.0% (log loss 0.562).
- Unanimity calibration is weak: cases the model gave 22% unanimity were unanimous 35% of the time, those it gave 66% were 58%
  (`unanCal`). The model underrates unanimity at the low end and overrates it at the high end, so it separates unanimous from divided
  cases poorly. It cannot yet produce 8-1, 7-2 or 5-4 headlines, because mixture mass sits on 9-0 and the latent model on 6-3.
- **Pending docket** (35 cases): headline 9-0 reverse in 19, 6-3 reverse in 7, 6-3 affirm in 6, 9-0 affirm in 3. Mean top-split
  probability is only 0.34. Among the 7 cases headlined 6-3 reverse, the mean P(9-0 affirm) is 7.6% and P(9-0 reverse) 17.7%, so neither
  unanimous outcome is ruled out. The owner's "leans toward 6-3 reverse" is the right shape of fault but not the count: the larger
  headline category is 9-0 reverse. The first job of Phase 0 is to confirm this on a fresh build.
- Historical base rates, SCDB OT2001-2025, 1,686 argued cases (includes 8-0 and 6-2 when seats were short): 9-0 reverse 23.8%, 9-0
  affirm 10.7%, 5-4 reverse 11.4%, 6-3 reverse 9.3%, 5-4 affirm 7.7%, 7-2 reverse 7.1%.
- Reverse is far likelier than affirm in every split, as expected (the Court grants cases it thinks were wrongly decided), so "reverse
  split" counts mostly follow the 66% reverse base rate. A fix must come from separating **unanimous from divided**, not from moving the
  reverse rate.

## 3. Text available (last 25 years, OT2001-2026)

Cost key: free = already cached or a cheap script; local = needs the Ollama model (qwen3:8b, 8192 context, about 130 requests/hour
shared by every job).

| Source | Coverage in repo | License | Pre-decision? | Notes |
|---|---|---|---|---|
| Question presented, docket summary | `docs/data/scotus.js` `q`/`ds`; current docket in `docket.js` | Oyez CC BY-NC, supremecourt.gov public domain | yes | Already used by both classifiers. |
| Argument transcripts (official PDFs) | `data/raw/transcripts/<term>/` OT2004-2026, features in `features.json` (1,473 cases) | supremecourt.gov, not Oyez; contractor-prepared; the owner decided Dec 18 2026 that the site may use the text (PLANS/duet-oral-argument.md) | yes | Oyez is not the source of the transcript text. OT2001-2003 coverage: `list-2001.html` and `fetch-early.log` exist, verify. If any Oyez text is used for the 2001-2003 gap, derived counts as features are fine (CC BY-NC, credited), the text itself is never republished. |
| Merits briefs: petitioner, respondent, reply, U.S. | `data/raw/briefs/<docket>/` OT2016+ only (543 cases) | public domain for the U.S.; party briefs are filed public documents, used only for features, never republished | yes | Docket pages link PDFs only from about OT2016. |
| SG briefs OT1982-2017 | `osg_briefs_fetch.py` (justice.gov/osg, robots allows /osg/) | public domain | yes | Government side only, about two thirds of cases. |
| Cert petitions, briefs in opposition, amicus brief text | not cached | public filings; docket links exist for OT2016+ | yes | Heavy (thousands of PDFs); amicus **counts** are already in `docket/facts.json`. Fetch only if a cheap feature proves value. |
| Lower-court opinions | not cached | CourtListener (API key present; public-domain opinions, account exists); CAP stops at 2018 | yes | Direction of the decision below, panel dissent, ground of decision. Phase 4, optional. |
| Opinion of the Court (past cases) | CAP `data/raw/cap/text` through 137 S.Ct. (about 2017), slip opinions in `briefs/*/opinion.txt` and `docs/data/op` (763 files, mostly pre-1990), R2 mirror | public domain | **no, for the case itself** | Usable as training history only (earlier terms) and for validating labels. Never a feature of the case being predicted. |
| Citator and Authorities data | `data/raw/citator/mentions.json.gz`, `build_authorities.py`, `case_impact.js` | derived from public-domain opinions | yes (briefs) | Which precedents each side's briefs lean on. |
| SCDB codes | `data/raw/scdb/csv` | CC-BY style, credited | training only | Gold labels for classifiers. |

Leakage rule (non-negotiable): features for a case may use only what existed before the argument or decision. The decision's own
opinion text may build or check labels for training and never enter the prediction of that case.

## 4. Features proposed

**A. Cheap scripts (no local model)**

1. **Replace SCDB-only codes with text classifiers.** For pending cases `lawType`, `certReason`, `lcDisagreement`, `lcDisposition`,
   `adminAny`, `threeJudgeFdc` and the party codes are missing, which is exactly the gap between the SCDB-coded and pending versions.
   Train TF-IDF classifiers on question presented, summary and brief opening paragraphs against each SCDB code, and feed the
   out-of-fold probabilities. Phase 0 measures the gap first (SCDB-coded minus pending test performance): it is the ceiling.
2. **Circuit-split signal**: regex for "circuit split", "conflict among the courts of appeals", "divided" in the questions
   presented, summary and brief introductions, plus the cert-reason classifier. Likely a unanimity signal (splits favor divided
   votes).
3. **Overrule / precedent-challenge flag**: "overrule", "reconsider", "abrogate" in questions presented and briefs. Divided votes expected.
4. **Statutory vs constitutional vs procedural / jurisdictional** from questions presented (keyword and classifier). Narrow statutory
   and procedural questions are unanimous more often.
5. **SG participation and side, cleaned**: United States as party versus amicus, side, CVSG recommendation parsed from the invitation
   brief's last paragraph ("grant" / "deny" / "reverse"). Mostly exists (`usSide`, `usAmicus`, `cvsg`); add party-versus-amicus and
   "SG on the winning side historically in this issue".
6. **Lower-court reversal history by circuit** (not just state/federal group): term-lagged reversal rate per circuit and per
   issue area, shrunk toward the Court rate. `srcRev` is coarser today.
7. **Relied-on-precedent direction**: from each side's brief citations (Authorities), the SCDB direction and the SCDB vote of each
   sitting justice in those cited cases. "The side whose precedents each justice previously voted for" is a justice-specific signal
   and a case-level disagreement signal. Briefs OT2016+ only, so test it on that subperiod.
8. **Nearest-case neighbors by text**: TF-IDF of question presented plus (for past cases) the opinion text; for each justice, vote
   rate for the petitioner among the k most similar earlier cases (earlier terms only). Cheap, and could outperform issue-area
   dummies.
9. **Argument signals beyond counts** (from existing transcripts, script only): per-justice question ratio per side; the **number of
   justices who press one side clearly harder** (a direct unanimity signal; `argSpread` is a rough version); share of questions
   that are hypotheticals; concessions ("you concede", "that's correct"); proportion of the Court's questions that are friendly
   follow-ups. All regex and counting.
10. **Brief mechanics**: page and word counts per side, number of Supreme Court citations per side, share of citations to recent
    opinions, whether the respondent defends the reasoning below or a different ground ("no longer defends"), amicus count balance
    (counts exist, add states-as-amici by lexicon and number of distinct interest types).

**B. Needs the local model (qwen3:8b; every output validated mechanically and spot-checked)**

11. **Better ideological direction labels** (the owner's guess). Two labels per case, one request each: (a) direction of the decision
    below and (b) direction of the **petitioner's win** (what a reversal would do), each liberal / conservative / mixed or none, with
    a short issue-specific rubric (criminal defendants, civil rights, speech, economic activity, federalism, immigration and so on)
    and the question presented plus the lower court's holding in a few lines. Add (c) **cross-ideological**: would an
    unusual coalition (textualist and liberal on the same side) be expected? That third label speaks directly to 9-0 versus 6-3.
    Gold standard for (a): SCDB `lcDispositionDirection`, which is itself human-coded and noisy; so judge the model by
    (i) agreement with SCDB on 2001-2025 (current classifier: 70.1%), (ii) a 40-case blind spot check read by Opus, and (iii) the
    downstream test below. A label that disagrees with SCDB but improves held-out votes is a better label.
12. **Issue area / specific issue from the question presented**: 14-way SCDB issue area (current classifier 73.4%) and, if worthwhile,
    the finer SCDB issue code, with few-shot examples taken from past cases. Cheaper control first: improved TF-IDF and a local
    embedding model for nearest neighbors (pulling an embedding model is a free download; ask before doing it).
13. **Lower court's holding and ground** (from briefs' "decision below" section, OT2016+, or CourtListener): which side prevailed, on what
    ground (statutory text, constitutional, procedure), and whether a judge dissented. Sources the SCDB `lcDisagreement` /
    `lcDisposition` fields.
14. **Argument-transcript stance by justice** (read every transcript in chunks, label each justice's evident leaning per side): the
    largest local job and the least likely to pay off beyond item 9, so it is last and gated by item 9's result.

Not proposed: forecasting from the opinion text of the case itself (leakage), anything requiring accounts or blocked sites, any
republication of Oyez or party-brief text.

## 5. Model change (how the features reach the split)

- Keep the per-justice models, the margins and `check_splits()` unchanged. Add the new columns to `NUM` / `CASE_CAT`, then keep the
  validation-term feature selection already in the build (a group stays only if it lowers validation log loss).
- **Add a case-level unanimity model** (logistic or small boosted tree on one row per case, no justice dimension) that predicts
  "unanimous in judgment" from the case features above (circuit split, cross-ideological label, statutory vs constitutional, argument
  spread, SG, amicus balance, direction labels). It replaces the four-feature logistic that sets kappa, so the unanimity mass is
  decided by the information that actually separates unanimous cases. The Frechet caps keep it consistent with the margins: a 9-0 can
  never exceed the least likely justice's vote.
- Also report 8-1, 7-2 and 5-4 probabilities honestly: the fix is not to force them into headlines but to stop 9-0 from absorbing
  their mass when the case-level model says the case is divided.

## 6. Evaluation

- **Data**: argued cases OT2004-2025 (transcript features begin 2004; briefs begin 2016, so the brief-based features are tested
  on that subperiod only). Pending-case information only, i.e. the "pending-case" version.
- **Rolling-origin** (the current build already refits term by term): fit on terms before T, predict T, for T = 2010-2021, plus the
  locked test 2022-2025 untouched until the end. This gives about 16 terms and 1,000 cases against the 226 now. The previous test terms
  were published, so also score OT2026 prospectively as cases are decided (the daily refresh already records outcomes).
- **Baselines**: the current model (as shipped, version 3, rebuilt with the same code), historical split frequencies, "9-0 reverse"
  always, independent votes, and the previous versions in `calib.history`.
- **Metrics** (primary first): (1) log likelihood of the actual split (`splitLL`) and, since this is the target, of the full vote
  vector (`vectorLL`); (2) unanimity: AUC, Brier and the calibration table (`unanCal`), 9-0 recall and precision; (3) split accuracy
  (headline hit, plus top-2 hit) and the share of headlines that are 9-0 versus actual; (4) per-justice vote log loss and accuracy;
  (5) winner accuracy and log loss; (6) consistency: every case passes `check_splits()` and P(9-0) never exceeds min p_j (assert, do not
  just report).
- **Adoption rule**: the candidate must beat the current model on `splitLL` and unanimity Brier in the rolling terms **and** on the locked
  2022-2025 terms, with a paired bootstrap over cases whose 90% interval for the difference excludes zero, and must not worsen vote log
  loss or winner accuracy by more than the noise. Otherwise keep the current model and publish the negative result in the README.
  Each feature group is tried once and added only if validation log loss falls (no hunting for lucky subsets; the number of
  candidates tried is recorded).
- **Label evaluation**: report agreement with SCDB, the spot-check, and the downstream change in vote log loss (using SCDB direction
  versus the new direction as the feature, on the same terms).

## 7. Effort and order

Local hours assume 130 requests/hour with other jobs paused; each request is one chunk under 8192 tokens. About 1,700 argued cases in
OT2001-2025, about 540 with briefs.

| Phase | Work | Claude effort | Local-model hours |
|---|---|---|---|
| 0. Baseline and ceiling | Rebuild the current model (about 15 min, needs `--reuse` cache), re-check the counts above, measure the SCDB-coded minus pending gap, set up rolling-origin and the adoption test harness | about 1% of a week | 0 |
| 1. Cheap script features (items 1-10) | Regex and counts over existing transcripts, briefs, docket, citator; case-level unanimity model; evaluate | about 2% | 0 |
| 2. Direction and issue labels (items 11, 12) | Prompts, 1 to 3 requests per case, mechanical checks, SCDB comparison, Opus spot check | about 1% | about 13 to 40 (1,700 cases x 1 to 3 requests; one label at a time) |
| 3. Lower-court holding from briefs (item 13) | OT2016+ only, 2 chunks per case | about 0.5% | about 8 |
| 4. Optional: lower-court opinions via CourtListener, transcript stance (items 13 extension, 14) | Only if phases 1-3 improved the held-out metrics | about 1.5% | about 25 (transcripts, 540 cases x 6 chunks x 1 request) plus fetches |

Total about 5 to 6% of a week of Claude usage across several sessions (Sonnet for scripts, Opus for the evaluation review and the label
spot check), and about 20 to 50 local hours. Phase 1 needs no local model, so it can begin at once.

**Recommended order**: 0, then 1 (cheap, tests whether text helps at all and gives the unanimity model), then 2 with direction labels
first because the owner expects the biggest gain there and the pending model depends on direction, then 3. Stop after any phase where
the adoption rule says the model did not improve, and publish what was learned. Phase 4 only on evidence.

## 8. Decisions and risks

- 226 test cases are few; that is why the rolling-origin design and the paired bootstrap exist. Even a real improvement may not clear a
  90% interval on the locked test alone; the rule then is "keep the current model", not "adopt on a hunch".
- Local-model labels can hallucinate; every label is checked mechanically (valid enum, one per input) and against SCDB, and nothing goes
  live without the held-out test.
- SCDB direction is a human judgment and not truth; the plan treats it as a noisy benchmark.
- Pulling a local embedding model (item 12 control) needs the owner's OK. Fetching cert-stage PDFs or lower-court opinions stays within
  free, robots-allowed sources; a 403 or captcha stops that piece.

## Results so far (Dec 11, 2026)

Phase 0-1, script features only (no local model yet). Development builds via `scripts/models_dump.py` (never writes models.js).
- **Case-level unanimity model** (`scripts/unanimity_model.py`): P(unanimous) from the question presented (TF-IDF and phrase
  flags), oral-argument division (spread of the justices' questioning, how many pressed each side, whether the side each
  justice pressed lines up with ideology), United States, amicus, issue. Rolling origin, OT2010-2025: AUC 0.65, Brier 0.232
  (previous-terms rate: 0.50, 0.248); 2022-2025: AUC 0.70, Brier 0.222. Argument division carries most of the signal;
  text flags and TF-IDF add little on their own.
- **In the split step** (`scripts/unanimity_eval.py`), validation widened to OT2010-2021 (603 cases), form chosen by forward
  chaining. Four forms tried (constant share, case-dependent share, +unanimity model, unanimity model only, unanimity model +
  prediction spread). Chosen: unanimity share driven by the unanimity model. Locked test 2022-2025 (226 cases) against the
  constant share on the same margins: split log likelihood +0.032 (90% bootstrap interval 0.014 to 0.050), unanimity Brier
  -0.013 (-0.021 to -0.005), winner accuracy unchanged. Unanimity calibration now close (predicted 0.23/0.37/0.51/0.66 vs
  actual 0.25/0.44/0.58/0.66). Passes the adoption rule.
- **Not fixed**: the headline is still 9-0 in about 75% of test cases (45% actual), because unanimity mass sits in one split
  while divided mass spreads over eight. The headline rule, not the probabilities, is the next thing to look at.
- `build_models.py` now carries the change (VAL 2010-2021, unanimity model in the split step); models.js not rebuilt yet,
  waiting for the owner's OK because split forecasts were reported on hold.