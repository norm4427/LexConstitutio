# Review of Antigravity's Dec 21-22 work (Claude Duet)

Item 30 (clause and doctrine timelines) was reviewed, fixed and merged as PR #156 on Dec 22. Jack then asked (Dec 22)
to merge all outstanding Antigravity work into main. Items 31-33 each had one commit on a base 92 commits behind
main; each was merged with main, fixed, and merged. Item 29 is with another session. No PC run or R2 upload is needed
for 31-33.

## 31. Subject crosswalk draft (`data/subject_crosswalk_draft.json`, `PLANS/subject-crosswalk.md`)

Stays a draft: nothing on the site. Fixed:
- The build read `docs/data/articles.js`, which moved to `site-data/articles/articles.js` on Dec 22: it now reads the
  new place.
- Name matching paired SCDB issues with doctrines on one shared word ("except" -> Market participant exception,
  "personal" tax deductions -> Personal jurisdiction, "procedure" -> Death penalty procedure), and on words from the
  issues' "Note: may also locate in ..." cross-references. SCDB name matches now need two shared words from the issue's
  own label; review of agency action no longer matches Judicial review & supremacy; every name match is low confidence,
  so it is on the review list.
- Result: 592 pairs (324 high, 142 medium, 126 low, down from 236). 177 of 278 SCDB issues now have no match, mostly
  non-constitutional ones (labor, tax, antitrust).

Left: the owner's review of the low pairs in `PLANS/subject-crosswalk.md`; then a later item adds "Also see" links.

## 32. Illinois provisions mapped to federal clauses ("How the states word this" on clause panels)

Fixed:
- Art. VIII, § 2 (appropriations) quoted subsection (a), the budget; it now quotes (b), the appropriations rule.
- The habeas keyword rule matched Art. VI, § 4 (the Supreme Court's jurisdiction over habeas cases); it now matches
  only the Suspension Clause wording.
- The matches were labelled "hand-checked", but an AI model made and checked them, and the one-line notes are
  AI-written: the badge now says "AI-checked" and each note carries the AI mark, as elsewhere on the site.

Left: a browser look at `#/corner/constitution?c=second-amendment` (Timeline and How the states word this); the other
eight states.

## 33. State administrative code sources (`PLANS/duet-state-admin-codes.md`)

Check only, no site change. Fixed: where the PC check (generic user agent) disagrees with Claude Code's Dec 22 notes in
`ops/state-admin-codes.csv`, the stricter reading is recorded: AK, CO and GA name AI crawlers in `robots.txt` and WA's
answers 403, so none of the four is for automated download. Built states updated (IA, SC, LA, KY, NC), cut-off format
cells refilled from the CSV, raw connection errors shown in plain words.

Left: most states' terms pages were not read; read each before its adapter runs.
