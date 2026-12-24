# Utah court rules

## Dec 24, 2026 · Utah civil, criminal, appellate and evidence

Reviewed by Kiro for KIRO TASKS item 5 (`kiro/rules-ut`). The Supreme Court of Utah
promulgates the Rules of Civil (URCP), Criminal (URCrP), Appellate Procedure (URAP)
and Evidence (URE); the Administrative Office of the Courts publishes the current
text at [legacy.utcourts.gov/rules/](https://legacy.utcourts.gov/rules/). Each set
has a "view all" page, `viewall.php?type=<set>`.

Source review. robots.txt (read Dec 24, 2026): its `User-agent: *` group names only
`Disallow: /resources/rules/comments/` and `Disallow: /resources/rules/approved/`
for rules, closing neither `/rules/` nor `viewall.php`, and sets no `Crawl-delay`.
The footer reads exactly `© 2017-2026 Utah Courts` and links only a Privacy Policy,
Contact Information and Website Comments — no "All rights reserved" and no terms
page. The Privacy Policy, read to the end and searched for commercial/permission/
consent/reproduce/republish/redistribute/copyright/license, governs only personal
and device data and sets no limit on copying or reusing rule text. Only the
promulgated text and heading are copied, under the government edicts doctrine
(Compendium § 313.6(C)(2)). One request per set, three seconds apart, a generic
nameless agent; a combined SHA-256 pins the four cached pages, leaving out the
time each was opened.

Counts: civil 115, criminal 55, appellate 68, evidence 80 (318). The pages show
"Only currently active rules," so every rule is in force; no reserved/repealed
placeholders. Effective dates run 1989 (URCrP 1) to 2026; where a rule shows none,
the Dec 24, 2026 snapshot date is used, and the reader labels it "read".
 URCP 26 is listed twice (a one-digit fee-
table typo in the second); the correct first copy is kept.

Left out: advisory committee notes, amendment/effective-date history, the "Rule
printed on …" line, navigation. Kept: inline bracketed notes (e.g. URE 803's
"[Transferred to Rule 807.]") and tables.

Run `python scripts/fetch_rules_z_ut.py`, the builder (or `_build_one.py ut`), then
`python -m unittest tests.test_rules_ut`. An independent re-extraction confirmed the
heading list matches both ways and that every omitted 25+-character line is a note,
header or history line. Recheck source, terms and digest before refreshing.

Claude's review (Dec 24): compared all 318 rules with the full text of the saved pages, apart from Kiro's filters; nothing
between a rule's heading and its notes is missing. Fixed list items that ran together (URE 402, 407), about 85 places where
the page's own markup leaves out a space, and links that opened the set's index instead of the rule.
