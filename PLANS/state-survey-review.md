# 50-state surveys · review progress

## December 21, 2026

The public dataset still contains six issues. Seven topics are queued for the PC review. The report covers 357 jurisdiction and issue combinations, including D.C. A row marked “not run” is missing model output.

[Duty to retreat](../data/state_issue_review/stand-your-ground.json) is the first independent research pass. It has one linked lead per state and D.C., 39 short excerpts, and two related Supreme Court cases checked against the case index. Twenty-seven rows suggest a statutory exception to retreat in public, seven suggest a safe-retreat requirement and 17 remain on hold. These numbers describe the research file, not the state of the law. Court opinions, instructions, legislative materials and secondary reproductions can point to relevant provisions but cannot substitute for the current section. The local code and quote checks are outstanding.

### Review priorities

- Read [Pennsylvania § 505](https://www.legis.state.pa.us/WU01/LI/LI/CT/HTM/18/00.005.005.000..HTM) as a whole. Review the limited circumstances in subsection (b)(2.3) before assigning either public-place category. Check the omitted portions of the Pennsylvania code.
- Read the lead-in and numbered exceptions together for [Missouri § 563.031](https://revisor.mo.gov/main/OneSection.aspx?section=563.031). Confirm the current text for [Louisiana § 14:20](https://legis.la.gov/legis/LawPrint.aspx?d=149987). These codes have coverage gaps.
- Check changes since the available editions for [Colorado](https://www.coloradojudicial.gov/sites/default/files/2024-05/18SC708.pdf) and [Rhode Island](https://webserver.rilegislature.gov/Statutes/TITLE11/11-8/11-8-8.htm). A dwelling exception alone cannot establish what applies elsewhere.
- Keep Arizona unclassified until the site has the relevant code. Check mixed provisions and common-law jurisdictions individually. Use the case links for context only.
- [Vermont carry](../data/state_issue_review/permitless-carry.json) has a separate legislative research lead. Verify later enactments and restrictions manually. The carry survey has no absence category.

## Reproducing the review

The worker's item 17b still owns the model run. The local service was unavailable in the development checkout, the review store was empty and the statute host returned HTTP 403. No request was retried after that denial. No local-model results or live classifications were manufactured.

1. Run `python scripts/local_llm_state_issues.py --report` for an offline inventory. It combines existing results and independent leads in `data/raw/state_issues_llm/review.md` without changing any model answers.
2. On a PC with the cached state index and corpus, run `python scripts/local_llm_state_issues.py --report --corpus-dir data/raw/state_issues_llm/corpus`. This compares the research excerpts with all matching sections before the six-section model cutoff. It does not download files or invoke the model.
3. For a completed run, inspect every missing, ambiguous, absent and flagged row. Check at least ten jurisdictions per issue against the full sections. Keep unresolved jurisdictions in `u` with a reason. An excerpt match only locates a section.
4. Move one checked issue at a time into `data/state_issues.json`. Verify section identity, wording, exceptions, effective dates and case references. Run `python scripts/build_state_issues.py --check`, then the build without `--check`. A failed check preserves the last published map. Stamp, run the text repair script and preview both map and table at desktop and phone widths before release.

Run `python -m unittest discover -s tests -p test_state_survey.py` for the offline tests. Synthetic excerpt tests check retrieval only. They do not verify the remote corpus.
