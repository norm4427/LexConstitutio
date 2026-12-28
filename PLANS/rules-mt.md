# Montana court rules

## Dec 24, 2026 · Civil, appellate and evidence

The Montana Supreme Court promulgates the rules; the State Law Library of Montana
posts each set as one PDF under `/external/rules/`, linked from the
[Court Rules page](https://courts.mt.gov/Courts/rules/). Imported: Civil
Procedure (`civ_proc.pdf`, 28JUN2022, **89**, 1–86 with the decimal/lettered
rules); Appellate Procedure (`mtr_app_pro.pdf`, 12OCT2021, **30**, 1–30);
Evidence (`mtr_evid.pdf`, 20JUN2007, **64**, 100–1008). **183** total. No
separate criminal set exists (criminal procedure is in the Montana Code
Annotated). The attorney general opinions (`mt-ag`) were not touched.

Source check. `courts.mt.gov/robots.txt` returns **HTTP 404** (no restriction).
The only footer policy is the State of Montana
[Internet Privacy and Security Policy](https://mt.gov/1240-X06.pdf), read in
full: a privacy policy whose Requirements say *"Any personal information that is
collected will not be disclosed to any third party except as required by
applicable law, unless the website user has expressly permitted the
disclosure"* — nothing on copying, reproducing, republishing or licensing, and
no copyright claim. The `mt.gov` portal has no terms-of-use or copyright notice.
The PDFs are the "(no notes)" compilations: no comments, notes or history.

Only the rule text and title are imported, under the government edicts doctrine
(Compendium s. 313.6(C)(2)). Left out: the cover sheet, the Appendix of Forms,
the `***No Montana Rules N–M***` gap markers, the TITLE/Article group headings
(and wrapped subtitles), running heads and page numbers. Rule 23 (printed
"RULE 23.") and Rule 4.2 (mid-line in extraction) are kept.

Independent check (git-ignored): every raw line ≥25 chars is in the import; rule
heads match both ways; only Rule 2 is under 60 chars ("There is one form of
action -- the civil action.", complete). The PDFs have no table of contents.

Review (Claude Code, Dec 28): each rule was compared with its PDF as one unbroken run
of text, which found two slips, both fixed: evidence Rule 404(a)(3) had lost "Article
VI." (read as a group heading), and civil Rule 26(g) had its last "(2)" one line late.

Run the fetcher (PyMuPDF), the common builder, then `tests.test_rules_mt`. A
combined SHA-256 pins the index page and the three PDFs. Generic nameless user
agent, one request per 3 s.
