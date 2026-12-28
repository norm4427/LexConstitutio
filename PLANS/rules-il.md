# Illinois Supreme Court Rules: civil, criminal, appellate

## Dec 24, 2026 · Kiro (KIRO TASKS item 5)

Source: [illinoiscourts.gov/rules/supreme-court-rules](https://www.illinoiscourts.gov/rules/supreme-court-rules),
listed by article (`?a=<article>`), each rule a signed PDF via a `/resources/<uuid>/file`
redirect. `scripts/fetch_rules_a_il.py` builds three sets (evidence is already on the
site, left alone): civil = Article II, criminal = Articles IV + V,
appellate = Articles III + VI. Other articles left out.

Counts (linked rules + reserved/repealed placeholders): civil 109 (93 + 16),
criminal 71 (51 + 20), appellate 90 (75 + 15). Each date is the rule's own
effective date where the index gives one, else the Dec 24, 2026 snapshot. A
combined SHA-256 over the index pages and every PDF pins it.

**Robots/terms, checked Dec 24, 2026.** [robots.txt](https://www.illinoiscourts.gov/robots.txt)
verbatim: `User-agent: *` / `Allow: /` / `Disallow: /antilles/` /
`Disallow: /App_Code/` / `Disallow: /Bin/`; `/rules/` and `/resources/` allowed.
The rules and home pages' footers link no terms, copyright, privacy or legal page
and show no "All rights reserved" line; the only policies link is the
administrative "Judicial Branch Policies & Standards" list, with no reuse
restriction. Searching the page for commercial, permission, consent, reproduce,
republish, redistribute, copyright and license found only rule titles and policy
names, no limit on reusing the rule text. Only promulgated text is copied, under
the government edicts doctrine (Copyright Office Compendium s. 313.6(C)(2)).
Generic nameless agent, one request per 3.2 s, cached under `data/raw`.

**Left out:** committee comments and commentary (including standalone "Comment"
blocks), the amendment-history line, the Reporter's signature, page numbers, the
"SEE ADMINISTRATIVE ORDER" note, and opinions or orders attached to an amendment
(e.g. Rule 402's dissent). Reserved/repealed numbers kept as labelled entries.
Wrapped titles joined in full (108, 110, 219, 381); a title sharing the body's
first line split at its period (342); a retitled rule keeps its PDF heading
(241, 277). Checked: raw-vs-import diff, contents both ways, split numbers.

Run `fetch_rules_a_il.py`, then `_build_one.py il`, then `tests/test_rules_il.py`.

**Review (Claude Code, Dec 28).** The text of all 219 linked rules matched the court's PDFs, each as one
unbroken run. Fixed: about 90 unlabelled paragraphs that had run into the one before (Rules 101, 402, 341,
604 and others), a history line left on Rules 414 and 432, and "Rules 452" for Rule 452. The index page's
HTML changes on every visit, so the pinned checksum now covers its rows and the PDFs. The court's site resets
a connection now and then; rerun the script and it picks up from its cache.
