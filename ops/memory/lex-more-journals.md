---
name: lex-more-journals
description: "Lex Constitutio \"more journals\" Major Project: plan, state, open decision (Dec 14, 2026)"
metadata:
  node_type: memory
  type: project
  originSessionId: a0f70aa7-94b4-480c-9376-86ed8c7257dc
  modified: 2026-12-14T23:06:19.286Z
---

Owner gave GO on Dec 14, 2026 for adding con-law articles from more journals with every feature (counts, cited-by, case/doctrine links, summaries, free copies, author pages, search). Plan: LexConstitutio/PLANS/more-journals.md.

- Wave 1 = the 39 journals in scripts/sources_new.tsv, harvested Nov 13 (13,879 con-law candidates in data/raw/new_articles.js) but held back by merge_new.py's high-impact rule; only ~750 live.
- Codex's import_journals.py / data/journal-expansion.json is a hand-reviewed path for CC BY open-access journals (6 Cambridge articles live).
- cite_lookup.py rerun with the OpenAlex key Dec 14 (log data/raw/lrc/cite_lookup_dec14.log); key gives ~1 credit per 20-title request.
- Owner decided Dec 14: add ALL con-law articles (not high-impact only). 11,246 merged and pushed Dec 14 (commit fb0c49cb).
- Dec 15: relevance check finished (1,831 yes, 918 no, 229 unsure); merged and pushed (4f07c578): 13,036 articles from the 39 journals, site 40,172 / 68 journals. Briefs resumed automatically. merge_authors.py now keeps earlier authorAliases (it used to overwrite them).
- Left: AI summaries for missing abstracts (job 17 after briefs), cut-off DC abstracts, wave 2 journals (plan file).

**Why:** a new thread should not re-derive why most new journals show 0-1 articles.
**How to apply:** check the plan file and the owner's answer before merging; CORE key expires ~Dec 29, so fetch CORE texts for these journals first. See [[lex-r2-storage]] (never re-host articles).
