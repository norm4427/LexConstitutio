# Argument-calendar case names: GitHub job vs PC (Duet, Dec 20 2026)

## The problem

Claude Code reported that the new GitHub Actions Supreme Court refresh (`.github/workflows/scotus-refresh.yml`) gives two
argument-calendar case names differently from the PC, one with a stray "(4)".

Both come from `scripts/build_docket.pl`, which names a case from the Court's monthly argument calendar when Oyez does not list
it yet. The calendar PDF is turned into text by `pdftotext -layout` in `scripts/docket.sh`: poppler 24.02 on GitHub's Ubuntu
runner, xpdf in Git Bash on the PC. The two place the order-of-argument number above each case ("(4)") and the page footer
("Court convenes at 10 a.m.") on different lines, and the parser added whatever followed a docket number to that case's name.

Reproduced with the live December 2026 calendar (session beginning November 30) and poppler 24.02:

| Docket | PC (main, Dec 18) | GitHub job (before) | Both now |
|---|---|---|---|
| 26-426 | Dept. of Homeland Security v. D. v. D. | Dept. of Homeland Security v. D. v. D. (4) | Dept. of Homeland Security v. D. v. D. |
| 25-566 | Khaya v. Cook County Grant v. Higgins Court Convenes at 10 A.M. | Grant v. Higgins Court Convenes at 10 A.M. | Grant v. Higgins |

So the PC's name for 25-566 was also wrong (the footer, and the consolidated case's calendar name run in front).

## The fix (scripts/build_docket.pl)

- Calendar lines that are only an argument-order number ("(4)"), the "Court convenes" footer and the "Revised" footer are
  skipped wherever they land; any "(n)" or "Court convenes ..." left in a name is removed.
- Consolidated calendar lines: another case's name is dropped from the front of a name when it matches either that case's
  Oyez name (as before) or the name the calendar gives it (new: the calendar calls 25-238 "Khaya v. Cook County", Oyez calls
  it "Viramontes v. Cook County, Illinois"). The calendar name is only used for this and is not written to docket.js.

Every other case and the sittings come out the same as main's docket.js (checked by rebuilding from the live calendars with
main's names standing in for Oyez).

## Test

`python -m unittest tests.test_docket_calendar` runs build_docket.pl on the December calendar in two layouts (poppler's, and a
tighter one like the PC's) and checks that both give the same names with no "(n)" or footer text. It fails on the old parser
(it reproduces the PC's "Khaya v. Cook County Grant v. Higgins Court Convenes at 10 A.M." exactly). Needs perl only.

## PC step

None. The next refresh, on either machine, rewrites docs/data/docket.js with the fixed names.
