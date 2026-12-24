# Nevada court rules

## Dec 24, 2026 · Nevada civil, criminal and appellate

Reviewed and built by Kiro for KIRO TASKS item 5 (branch `kiro/rules-nv`).

**Source.** The Legislative Counsel Bureau publishes the Supreme Court of
Nevada's adopted rules as windows-1252 HTML at
`https://www.leg.state.nv.us/CourtRules/`: `NRCP.html` (civil, 102 rules),
`NRCrP.html` (criminal practice, 18), `NRAP.html` (appellate, 62) — 182 total,
each page "Amendments Through October 31, 2025". A rule begins at an
`<a name=NRCPRule4_1>`-style anchor. Dropped: part dividers (`p.DocHeading`),
bracketed history notes (`p.SourceNote`, e.g. `[Added; effective March 1,
2019.]`), front matter and the appendix of forms. Bracketed text that is part of
a rule is kept (civil Rule 71.1); reserved and repealed rules kept as labelled
entries. Each entry's date is the latest effective date in its own notes, else
the edition date 2025-10-31.

**robots.txt** (read Dec 24, 2026), `User-agent: *` disallows only `/*.axd`, two
FiscalNote paths, `*/Reports/*`, `/App/Lobbyist/Paytest`, `/App/Opinions/*` and
`*/ExhibitDocument/*`; `/CourtRules/` is not restricted.

**Terms.** The rules-page footer reads `© [year] Nevada Legislative Counsel
Bureau` — no rights reservation. Its only policy link is the state portal Privacy
Policy (`nv.gov/privacy-policy/`), read in full: it governs data collection only;
the words commercial, permission, consent, reproduce, republish, redistribute,
license and copyright do not appear, and its one use of "copying" permits it
("subject to public inspection and copying"). The nv.gov portal's own footer
carries `Copyright © 2026 State of Nevada - All Rights Reserved`, but that is a
different host, reached only for the privacy policy, and a generic site notice
does not reach government edicts (U.S. Copyright Office Compendium §313.6(C)(2)).

**Left out.** Evidence is statutory (NRS chapters 47–56), not a court-adopted
rule set, so no evidence set is built. No tables appear in any set.

Generic nameless user agent, one request per 3 s, cached under
`data/raw/rules-z/nv`; a combined SHA-256 pins the three pages. An independent
raw-text check confirmed the rule lists match the source both ways and no rule
body text is missing. Run `python scripts/fetch_rules_z_nv.py`, the common
builder, then `python -m unittest tests.test_rules_nv`.
