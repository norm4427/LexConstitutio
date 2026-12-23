# Precedent survival for the courts of appeals (#/survival?court=ca) — Duet, Dec 22, 2026

Jack's ask (Dec 22): precedent survival for the courts of appeals, using the circuit citator; the page covered only the
Supreme Court (PR #227, notes in `PLANS/duet-precedent-lifespan.md`).

## Review (Claude, Dec 23, 2026)

Merged with these changes; the counts further down are from before it. The page computes its own from the data.
- Dates: S. Ct. cites and the U.S. cites learned by `us_cites.py` (`citUS`) now give the Supreme Court's exact date, and short
  cites ("Chapman, 796 F.3d at 786") are read. Of 458 overrulings, 316 have a full date (was 185), 45 only an upper bound (was
  72), 43 name no decision (was 63); the median time stood goes from 3.8 to 3.6 years. Shares within 10 years are the same.
- A cite is matched to a site decision only when the court the note names agrees; a short cite only within the same circuit. The one
  "another circuit" row was a misreading of this kind and is gone.
- Phone chart labels were about 6 px; the chart is now drawn narrower on phones (both courts). Shorter intro.
- `citators.yml` (Mondays) now rebuilds this data after the citing lists; nothing to do on the PC.
- Checked in a browser at 1280 and 390 px, light and dark; about 50 rows read against their history notes.
- Left as is: "abrogated as recognized by X" is credited to X's court and date (the page says so under "not marked en banc").

## What was built

- `scripts/build_survival_circuits.py` → `docs/data/survival-circuits.js` (≈236 KB, one line, loaded only on the courts of
  appeals view). Pure Python, no downloads: reads `docs/data/circuit-index/*.js`, `site-data/ccit/*.js` (the published circuit
  citator records) and `docs/data/scotus.js`. Reuses `kaplan_meier`, `at` and `at_risk` from `build_survival.py`.
- `docs/app-survival.js`: a "Court: Supreme Court | Courts of appeals" switch on the page; `?court=ca` draws the circuit
  version (`renderCA`, `caRow`, `caList`). The Supreme Court view is unchanged apart from the switch. The chart function
  takes options (time range, tick step, milestone in its label) so both views share it.
- Menu: "Precedent survival" under Courts of appeals (`casurvival`, `#/survival?court=ca`, tab "Survival"); the page uses
  the courts tabs (`courtSwitch('casurvival')`). Styles: `.sv-whol` at the end of `docs/styles-stats.css`.
- Tests: `node tests/survival_circuits.cjs` (data invariants, the groups add up, known cases, every view renders),
  `python -m unittest tests.test_survival_circuits` (reading history notes: en banc, panel, other circuit, Supreme Court by
  U.S. cite / S. Ct. volume / year, impossible dates dropped). `tests/survival.cjs` checks the switch on the Supreme Court view.

## Method

- Population: published decisions (F.2d/F.3d/F.4th reporter cite) of the 13 courts of appeals decided since Jan 1, 2010:
  61,068 (52,962 with a citator record). One decision listed twice (same court and cite) counts once. Unpublished (F.
  App'x) decisions are not precedent and are left out; so are decisions with no reporter cite yet (the citator can't see
  citations to them). The 4,388 published decisions before 2010 on the site are all Supreme Court-reviewed cases, a biased
  sample, so they are left out and counted in the notes.
- Followed from the decision date to the first event, or to Sep 25, 2026 (the latest citing decision the citator has read);
  Kaplan-Meier with Greenwood 95% band, in years (curve times to 0.01 year), milestones 1, 2, 5, 10, 15 years.
- Endpoints, each including the one before:
  - `o` overruled or abrogated, in whole, in part or "on other grounds": citator history notes (`f` reasons with source `h`
    whose label starts Overruled/Abrogated) and a same-circuit court overruling in its own words (source `s`). 459 decisions.
  - `od` + disapproved, + superseded by statute or rule (only when the note names a statute, rule, regulation, guideline,
    amendment or Act; "abrogated by statute" is moved here too). 479.
  - `odl` + "Possible overruling language" / "Possibly limited" (source `a`, local-model confirmed: AI-checked), only when
    the citing opinion is from the same circuit. 493.
- Not counted: Supreme Court reversal/vacatur of the same case (citator `v`), history that only says reversed / vacated
  (incl. for rehearing en banc) / affirmed, an overruling inside the same appeal (same court + shared docket number: the
  panel opinion replaced by the en banc opinion; 8), and a note crediting the Supreme Court on a case the Supreme Court itself
  reversed or vacated (it describes that review, e.g. Hughes v. Kisela; 6).
- Dating, from the history note (the clause after the case's own cite, up to `;` or the period after its parenthetical): the
  first cite after "overruled by": an F. cite on the site → its date; a U.S. cite → the Supreme Court's decision date;
  a U.S. volume / S. Ct. volume (year = volume + 1880) / parenthetical year → July 1 of that year. A date before the decision
  or after the reporting opinion is dropped (a cite inside a parenthetical). Then the citator's own resolved "by"
  decision; then the reporting opinion's date (upper bound). For `o`: 186 full dates, 189 year only, 12 citator, 72 upper bound.
- Who did it (for `o`): Supreme Court 263, same circuit en banc 58 ("en banc" in the note, or 6+ judges listed), same circuit
  not marked en banc 74, another circuit 1, not named 63. A panel generally can't overrule circuit precedent; most "same
  circuit" rows are panels recognizing an intervening Supreme Court or en banc decision, some are Seventh Circuit Rule 40(e)
  circulations, some are en banc decisions whose index entry lists no judges (Olean, 9th Cir. 2022).
- Groups: circuit (13), years decided (2010–14, 2015–19, 2020–26), constitutional provision (index tags `k` with 500+
  decisions: 11 provisions; a decision counts under each of its tags).

## Headline figures (overruled or abrogated, published decisions since 2010)

About 0.05% within 1 year, 0.21% within 2, 0.50% within 5, 0.84% within 10 and 1.0% within 15. Among the overruled, the
middle half had stood 1.9–6.6 years (median 3.8). The Ninth and Eleventh Circuits are highest (about 1.6% within 10 years),
the Seventh, Eighth and Federal lowest (under 0.5%). By provision, Second Amendment decisions stand out (about 7.5% within 10
years, Bruen); Commerce Clause and Supremacy Clause next.

## Spot check (22 random `o` events)

Read right: Bryant v. Warden (11th Cir. 2013) overruled by McCarthan (en banc 2017); Simmons v. Navajo County by Castro (en
banc 2016); Mazza by Olean (2022; en banc, shown as "same circuit, not marked en banc" because the index lists no judges);
Novartis Wage & Hour by Christopher v. SmithKline (2012); Reynolds v. Thomas by Setser (2012). Fixed during the check: the
note's "by" decision was sometimes a later stray cite (In re Hammoud: Ovalles II credited to In re Garrett instead of Davis),
now dated from the first cite after the overruling word; twin index entries (Torgerson: panel-date entry vs en banc entry)
now resolve to the later one, as build_circuit_citator.py does; Supreme Court reversals of the same case described as
"abrogated by" are left out. Known misses: the citator only sees overrulings that a later opinion on the site notes in its
citation, so every line is a floor; 63 overrulings name no decision the site can place.

## Not checked

No browser in the cloud. Needs a look at `#/survival?court=ca`, `#/survival?court=ca&by=clause&end=odl` and the switch from
`#/survival`, at desktop and phone width, light and dark: chart with the short (≈17-year) time axis, the "Who did it" list,
the tabs row, table scroll on phones.

## Rebuild

`python scripts/build_survival_circuits.py` after `python scripts/build_circuit_citator.py` (PC: it needs the mentions cache
in data/raw/citator_circuit), then `sh scripts/stamp.sh code`. No R2 upload: the data file is small and lives in docs/data.
