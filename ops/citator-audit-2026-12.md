# Citator audit: missed negative treatment (December 2026)

Storyboard item: "citator gaps: hand-checked sample for missed negative treatment". Done in Claude Duet on 18 Dec 2026,
branch `duet/citator-audit`. Questioned / limited flags for circuit decisions stay with the local model on the PC and are
not part of this audit.

## Summary

- **Supreme Court citator:** 0 misses in the sample (50 cases, 332 citing sentences read by hand). A control list of 60+
  well-known overruled cases: every formally overruled case is red or red in part. One miss turned up outside the sample:
  Collector v. Hubbard (1871), which Eisner v. Macomber (1920) says "must be regarded as overruled" in part.
- **Circuit citator:** 2 misses in a 100-decision sample (both Supreme Court reversals with no review link), and three
  systematic gaps behind them. Two are fixed in `scripts/build_circuit_citator.py` (about 120 decisions turn red that are
  unflagged on the site today, and 598 entries that share a cite with their own twin become citable again). The third
  (missing review links) comes from `scripts/scotus_lower.py` and is left as a recommendation.
- **No wrong flags found** in what was read. The false-positive risks below are for anyone widening the cue rules.

## Limits of this audit (read first)

- The plan's method was to read later decisions from the public opinion mirror. The mirror
  (`pub-1a29c085044d424eaa4447295d90ce8e.r2.dev`) and CourtListener both answered **403** from the cloud session, so no
  opinion was fetched (2 sources skipped, counted, not worked around). Everything below was read from opinion text that is
  already in the repo:
  - `docs/data/op/*.js`: full text of 763 Supreme Court opinions;
  - `docs/data/csc/*.js`: sentences of court of appeals opinions that cite Supreme Court cases (these also contain the
    circuit cases cited in the same sentence).
- So "0 misses" means 0 misses **in the later text that was available**, not across every citing decision. For the SC
  sample, the later opinions read are a small share of each case's citing decisions (the citator's own count is much
  higher). A full-text rerun on the PC is the way to widen it (see "Next steps").
- Nothing on the site was regenerated: `docs/data/ccit/` needs the mention cache on the PC.

## Supreme Court citator

### Sample
- Pool: 6,396 Supreme Court cases with no red/orange/yellow flag that are cited by at least one later opinion whose text is
  in `docs/data/op`.
- Sample: 50 cases, `random.seed(20261218)`: 25 cited by one or two local opinions, 25 by three or more.
- Read: every sentence in a later opinion that cites the sampled case, 332 sentences, majority and separate opinions.

### Result
- Missed negative treatment in a majority opinion: **0 of 50**.
- Wrong flags: none seen (the sampled cases were unflagged by construction; the control list below covers flagged cases).

### Outside the sample
A skim of the 930 sentences with negative cue words in the 763 local opinions (not every one adjudicated) found one miss:
Collector v. Hubbard, 79 U.S. (12 Wall.) 1 (1871), is green, but Eisner v. Macomber, 252 U.S. 189 (1920) (majority) says
"in so far as this seems to uphold the right of Congress to tax without apportionment a stockholder's interest in
accumulated earnings prior to dividend declared, it must be regarded as overruled by Pollock". That is overruled in part.
Red on the SC citator comes only from the verified overruled list. Jack decided to add it (Dec 18): it is now on the
list as overruled in part by Pollock (rehearing, 158 U.S. 601), with Eisner v. Macomber named as the opinion that says so.
See "Added to the verified list" below.

### Control list (cases everyone knows)
60+ cases with well-known later history were looked up in `citator-flags.js` and `citator/<year>.js`. Every formally
overruled case is flagged red or red in part (Roe, Casey, Chevron, Lemon, Korematsu, Plessy, Bowers, Abood, Quill, Bellas
Hess, Austin, Swift v. Tyson, National League of Cities, Hammer, Gobitis, Apodaca, Nevada v. Hall, Michigan v. Jackson,
Harris (2002), James, Sykes, Spaziano, Hildwin, Adkins, Aguilar v. Felton, Booth, Gathers, Union Gas, Ex parte Bain, Grovey,
Betts, Rabinowitz, Olmstead, Wilko, Coppage, Adair, Pace, Penry, Stanford, Aguilar v. Texas, Spinelli and others).
Not red, and why that is arguably right under the current rules (red only from the verified overruled list):

| Case | Later history | On the site |
|---|---|---|
| Lochner v. New York (1905) | Doctrine called "discarded" (Ferguson v. Skrupa, 1963), never formally overruled | green |
| Grutter v. Bollinger (2003) | SFFA (2023) did not say it overruled Grutter | green |
| Auer v. Robbins (1997) | Limited by Kisor v. Wilkie (2019) | green |
| Seminole Tribe (1996) | Central Virginia v. Katz (2006) rejected its Bankruptcy Clause assumption | green |
| Bivens (1971) | Narrowed by Egbert v. Boule (2022) | green |

Lochner is the only one that reads like the "repudiated" entries already on the red list (Korematsu, Lemon). Jack decided
to add it (Dec 18) as repudiated but never expressly overruled, colour-coded apart from true overrulings (below). The other four are "limited / questioned", which the local-model
pass on the PC is meant to catch.

### False-positive risks seen (for anyone widening the cue words)
- The overruling case itself is cited next to "overruled" (Near v. Minnesota in a concurrence; Pollock in Eisner v.
  Macomber's sentence about Collector v. Hubbard).
- "Overruled" about a demurrer, objection or motion.
- "Abrogate" about sovereign immunity or a statute ("intent to abrogate", Seminole Tribe), not about a case.
- Negative words in a concurrence or dissent (Michael H.; Hirabayashi as quoted in Loving).

## Circuit citator

### Sample
- Pool: 1,322 court of appeals decisions with no flag in `ccit-flags.js` that are cited in the later text available here.
- Sample: 100 decisions, `random.seed(20261218)`; 110 citing passages read.

### Result: 2 misses in 100
| Decision | What happened | Why the citator missed it |
|---|---|---|
| Fisher v. Univ. of Texas, 631 F.3d 213 (5th Cir. 2011) | Vacated, 570 U.S. 297 (2013) | The review link sits on the order denying rehearing (644 F.3d 301), not on the panel opinion. **Fixed** (same-appeal rule below). |
| United States v. Southern Union Co., 630 F.3d 17 (1st Cir. 2010) | Reversed, 567 U.S. 343 (2012) | No review link at all in `circuit-index` (`rv` empty). **Not fixed here**: the link comes from `scripts/scotus_lower.py`. |

No wrong flags were found in the sample (the other 98 were affirmed, untouched, or only cited).

### Targeted check: Supreme Court opinions that name the decision below
In the opening paragraphs of the 763 local Supreme Court opinions, 211 (Supreme Court case, circuit decision) pairs name a
court of appeals decision in "the Court of Appeals held ..." style. 202 have a review link. The 9 without one:

| Decision | Outcome | Status |
|---|---|---|
| Pollard v. GEO Group, 607 F.3d 583 (9th Cir. 2010) | Reversed (Minneci v. Pollard); link only on the amended opinion | **Fixed** (same appeal) |
| Knox v. Cal. State Emps. Ass'n, 628 F.3d 1115 (9th Cir. 2010) | Reversed; the decision is listed twice, link on one entry | **Fixed** (twin) |
| Fisher, 631 F.3d 213 | Vacated | **Fixed** (same appeal) |
| Southern Union, 630 F.3d 17 | Reversed | Missing link (scotus_lower.py) |
| Horne v. USDA, 673 F.3d 1071 (9th Cir. 2012) | Reversed, 569 U.S. 513 (2013) | Missing link (scotus_lower.py) |
| United States v. Strandlof, 667 F.3d 1146 (10th Cir. 2012) | Not reviewed; reached the result United States v. Alvarez (2012) rejected | Abrogation in effect; only a later court's history note can catch it |
| United States v. Maynard, 615 F.3d 544 (D.C. Cir. 2010) | Affirmed sub nom. Jones; listed twice | Harmless (affirmed) |
| Dixon v. Houk, 627 F.3d 553 (6th Cir. 2010) | Reversed | Already red from another signal |
| Corbitt v. Home Depot, 598 F.3d 1259 | Shares a cite with United States v. Davis by mistake | Correctly treated as ambiguous |

So about 2 in 211 decisions the Supreme Court reviewed have no review link at all (about 1%).

### Subsequent-history notes and treatment sentences
- All 249 history notes ("overruled by", "abrogated by", "vacated", "rev'd") that follow a circuit citation in the
  available text were checked against the flags: **0 misses** (every negative note is flagged, or correctly yields to a
  Supreme Court review link).
- 46 sentences with negative cue words near an unflagged circuit case were read: **0 confirmed misses**. Two to watch:
  United States v. Rozier, 598 F.3d 768 (11th Cir. 2010), where a later court asks whether Rahimi abrogated it, and a party's
  argument that a 2025 Supreme Court decision abrogated Stevens, 691 F.3d 620 (5th Cir. 2012). Neither is a holding in the
  text available here.

## Systematic gaps

### 1. One decision listed twice (fixed)
When two index entries carry the same reporter cite, `load_index()` dropped the cite as ambiguous, so later citations of
the decision were never counted for either entry. 3,642 cites are shared. Grouped by what the entries have in common:

| Group | Cites | Meaning | Now |
|---|---|---|---|
| Same court and docket number | 555 resolvable (598 entries) | One decision listed twice (opinion and amended opinion, duplicate import) | **Resolved** to one entry; every twin gets the same record |
| Same court, same day, different docket, mostly F. App'x | 2,220 | Separate one-line dispositions printed on one F. App'x table page | Still ambiguous (correct) |
| Same court, different day | 657 | At least one cite is wrong | Still ambiguous (correct) |
| Different courts | 109 | At least one cite is wrong | Still ambiguous (correct) |

Real misses this hid: Schad v. Ryan, 671 F.3d 708 (9th Cir. 2011) (reversed on other grounds, 570 U.S. 521, and overruled
in part by McKinney v. Ryan, 813 F.3d 798 (9th Cir. 2015) (en banc)), and Oneida Indian Nation v. Madison County, 605 F.3d
149 (2d Cir. 2010) (vacated, 562 U.S. 42), both seen in later opinions' history notes.
**The cached mentions were read with the old rule**, so these citations are only picked up after a one-time rescan on the PC
(`--fetch --rescan`, see Next steps).

### 2. Supreme Court review on only one opinion of an appeal (fixed)
The review link (`rv`) is attached to one entry of an appeal, often the amended opinion or the order denying rehearing,
while the panel opinion other courts cite stays unflagged. The build now carries a reversal or vacatur to the other
opinions of the same appeal (same court and docket number), when they are within a year of the reviewed opinion and before
the Supreme Court decided, so a later opinion on remand never inherits it. The flag reads "Reversed by the Supreme Court
(same appeal)" so the reader can tell. On the current index: 138 opinions gain it, 121 of them unflagged on the site today
(e.g. Fisher, Pollard, Italian Colors (667 F.3d 204), NCAA v. Governor of N.J. (799 F.3d 259), Morales-Santana).

### 3. No review link at all (not fixed: recommendation)
Southern Union and Horne show that `scotus_lower.py` misses some decisions below (about 1% of the 211 checked). A fallback
that matches the F.2d/F.3d/F.4th cite the Supreme Court opinion prints for the decision below ("the Court of Appeals ...
630 F. 3d 17") would catch them. That script is outside this stream's files, so it is left for review.

### 4. Decisions that can never be found as cited (not fixed: recommendation)
- 15,174 index entries have no reporter cite (6,741 from the 2010s, 8,433 from the 2020s): later citations of them can't be
  matched.
- 1,042 old D.C. Circuit entries carry only the U.S. App. D.C. cite and 1,409 entries carry an F. Supp. cite; the matcher
  only reads F.2d/F.3d/F.4th/F. App'x. Keeping the Federal Reporter cite in the index (when the source has it) would make
  them citable.

## Changes in this branch

`scripts/build_circuit_citator.py`
- `load_index()`: a cite shared only by entries of the same court and docket number resolves to one of them (the reviewed
  entry, else the latest). Other shared cites are still dropped.
- `build()`: opinions of the same appeal never count as citing each other; Supreme Court reversal or vacatur is carried to
  the other opinions of the same appeal (`same_appeal_review()`, labelled "(same appeal)"); twins get the record of the entry
  their cite resolves to.
- `--fetch --rescan`: reads every opinion again into `mentions.rescan.jsonl.gz` (resumable) and swaps it in only when all
  were read without failures; until then the build keeps using the old cache.

Checked: built `ccit` in a scratch copy of the repo with and without the change (no mention cache in the cloud, so only
review signals): no flag lost, +135 red and +4 red-in-part, Fisher/Pollard/Knox red. A synthetic cache confirmed a later
decision citing Knox's shared cite is counted, the twin's own citation is not, and both entries show the record. A
simulated rescan (stubbed network) completed and replaced the cache; a partial one (`--limit`) did not.

### Added to the verified list (Jack's decision, Dec 18)
Jack: "you can put them on the list, but color code to signify the differences like you've done elsewhere".
- New source file `scripts/overruled_opinion.json`: treatment a later opinion states in its own words that neither source
  table lists. `build_overruled.py` (`stated_treatment()`) checks each quotation against the majority text in
  `docs/data/op` and stops the build if it is not there. Both quotations were checked here.
  - Collector v. Hubbard (1871): pair, overruled **in part** by Pollock v. Farmers' Loan & Trust (rehearing, 1895), source
    letter `o`, `via` Eisner v. Macomber (1920), `q` its sentence. Topic "Direct taxes".
  - Lochner v. New York (1905): `rep` entry, "Repudiated, never expressly overruled", by Ferguson v. Skrupa (1963):
    "The doctrine that prevailed in Lochner, Coppage, Adkins, Burns, and like cases … has long since been discarded."
- Colours, the same everywhere a case is linked: red overruled, striped red overruled in part (existing), and a new
  **gray** flag `d` "Repudiated, not expressly overruled" in `citator-flags.js` (`build_citator_extras.py`), given to every
  `rep` entry except the one the Constitution Annotated says was overruled in the text (Morehead). That adds 13 gray
  flags (the 12 existing repudiated cases plus Lochner). Hover text in `app-flags.js`.
- `#/overruled`: a colour key above the legend, a dot on every row and every repudiated entry, a note on Hubbard's row
  naming Eisner; the repudiated section says quotations come from the Constitution Annotated unless an opinion is named.
- Case pages: Hubbard's banner reads "Overruled in part" on a striped label and quotes Eisner; Lochner's gray banner says
  it was repudiated by Ferguson v. Skrupa and never expressly overruled. Hubbard's citator status is now red (in part).
- Data patched here to match what the scripts will produce (`build_overruled.py` needs the PC's `data/raw/conan`):
  `overruled.js` (313 pairs, 14 repudiated), `citator/1871.js` (Hubbard `s: r`), `citator-flags.js` (rebuilt with
  `build_citator_extras.py`: r 259, p 35, d 13, o 26, y 3, a 391). `overruled.js` `cross` counts are unchanged until the
  next full build. Not regenerated here (line endings differ from the PC): `docs/downloads/`, `docs/data/rs/meta.js`;
  `build_research_index.py` now labels in-part pairs "Overruled in part".

## Next steps (PC)
1. `python scripts/build_circuit_citator.py --fetch --rescan` (long: every opinion is read again from the R2 mirror;
   resumable, run it again until it says "rescan complete").
2. `python scripts/build_circuit_citator.py`, then `sh scripts/stamp.sh` and `python3 scripts/fix_text.py`.
3. Spot-check: `--sample 20 --src v --kinds r` should show "(same appeal)" entries such as Fisher, 631 F.3d 213.
4. `python scripts/build_overruled.py`, `python scripts/build_citator.py`,
   `python scripts/build_citator_extras.py`, `python scripts/build_downloads.py`, `python scripts/build_research_index.py`,
   then stamp and fix_text: the outputs should match the patched files apart from `gen`, `cross` and the downloads.
5. Look at `#/overruled`, `#/case/scdb/1870-102` (Hubbard) and `#/case/1900-1940/198us45` (Lochner) at 1200 and 360 px;
   no browser could be installed in the cloud session, so the visual check is still to do.
6. Optional: rerun this audit against full text (the mirror) for a wider SC sample.
