---
name: lex-statutes
description: "Lex Constitutio statutes section (#/code): U.S. Code, court rules, D.C. Code, citing decisions; build order, sources and license decisions"
metadata:
  node_type: memory
  type: project
  originSessionId: f9cc6386-7185-47b0-ac86-723e5af9cbfe
  modified: 2026-12-09T22:34:37.119Z
---

Statutes section built Dec 7, 2026 (plan and status: LexConstitutio/PLANS/statutes.md). Header menu "Statutes" -> #/code
(app-code.js, styles-code.css). Owner asked for the design and the build in one message, so it went ahead without waiting.

- Sources: OLRC USLM XML (uscode.house.gov/download.html; the site runs in a "temporary format" so the old download.shtml
  404s), Parallel Table of Authorities (GovInfo CFR Index HTML, 2025 edition), D.C. Council codified XML (git clone of the
  latest `publication/*` branch of DCCouncil/law-xml-codified; drop the UCC official comments, ALI/ULC copyright).
- Build order: build_state_codes.py -> build_uscode.py -> build_usc_regs.py -> build_usc_cites.py -> `--upload` on
  build_uscode.py and build_usc_cites.py (R2 usc/text, usc/cites, usc/bycase) -> stamp, fix_text, commit docs/data/usc.
- Citation matching is strict (full cites; short forms only when the same opinion gives the full cite; titles skipped for
  opinions older than their positive-law renumbering; D.C. Code only from 2002). Sample check: 60/60 correct.
- Virginia (Dec 7): Law Library per-title CSVs (law.lis.virginia.gov/law-library/); the LIS API terms say personal and
  non-commercial use only, so the APIs are not used. Cite matcher excludes "W. Va. Code" (an early pass matched it).
- California (Dec 7): Legislative Counsel pubinfo zip (public domain by statute); 29 codes + constitution as titles
  `ca<code>`; no official section headings (first words stand in; kept out of word search); cites from 1995 only.
- Michigan (Dec 7): legislature.mi.gov/documents/mcl/ chapter XML; its Automated Data Collection Policy allows bots at
  <=1 request/second. Utah live Dec 7: owner made a developer token (UTAH_CODE_TOKEN in .keys.env); scripts/fetch_utah_code.py
  (service asks for at most one check a day; const articles are A<n>, Preamble times out). Citations from 1990 on.
- Owner wants Statutes as its own top-level section (Dec 7): #/statutes is "Major federal statutes" under the Statutes
  menu/tabs/crumbs, not under Supreme Court.
- Iowa (Dec 7): legis.iowa.gov per-chapter *_slim.xml (2026 edition), titles keyed ia<roman>.
- Texas (Dec 8): Texas Legislative Council per-code HTML zips (tcss.legis.texas.gov), named codes like CA (`txpe`;
  Code of Criminal Procedure uses articles, `art: 1`).
- Washington (Dec 8): lawfilesext.leg.wa.gov COMBINEDCHAPTER PDFs (app.leg.wa.gov robots disallows all: never fetch it).
- Oregon (Dec 8): oregonlegislature.gov per-chapter ORS HTML (2025 ed.), titles keyed or<title> via chmap.
  Skipped: Ohio (robots disallows all); Illinois possible but ftp.ilga.gov is one file per section with a 10 s crawl
  delay; owner said yes Dec 8, fetch_illinois_code.py running detached (~8 days, worker job restarts it until il/DONE).
  Owner asked to lean harder on the local model: use it for citation spot-checks of new states.
- Florida (Dec 9): leg.state.fl.us whole-chapter pages; constitution from flsenate.gov (10 s crawl delay); keys fl<roman title>.
  `scripts/check_state_cites.py <st> --n 30` = local-model first pass on citation checks (qwen over-flags multi-cite passages).
- find.js is 31.6 MB (Dec 9) and grows per state: split it by jurisdiction before it nears GitHub's 50 MB warning.
- Session starts are refused over Remote Control; use background Sonnet subagents instead.
- Each state costs about 5% of the weekly limit (Sonnet build + Opus review).
- States with a per-section official URL carry `sec` in states.js (dc, va, wa); others link to home.
- Research features (Dec 8): unconstitutional flags from CONAN's table (build_usc_unconst.py), Supreme Court holdings box
  (build_usc_holdings.py); rerun both after adding a state.
- Pattern that works on usage: a Sonnet sub-agent builds each state adapter (~270k tokens), Opus reviews and uploads.
- Next: other states with official bulk files, one at a time, license check in the plan.

**Why:** a later thread needs the build order and the license decisions without re-deriving them.
**How to apply:** follow the plan file; rerun the chain after a new OLRC release point or a circuit index rebuild.
Related: [[lex-circuit-courts-scope]], [[usage-stewardship]].

Dec 13, 2026: owner paused state statute work after Wisconsin and Nevada. Already downloaded and waiting (not built):
Minnesota, Connecticut, Pennsylvania (DONE); Kentucky and Missouri partial (fetchers stopped mid-run, resumable via
scripts/fetch_<state>_code.py). New York built and live Dec 12. Illinois download still running (build when owner resumes).
Dec 13 01:00 UTC update: owner said to finish those five too (MN, CT, PA, KY, MO). KY/MO fetchers restarted detached
(~9 h / ~6.5 h left at 1 req/s); build all five after WI/NV are pushed, then pause.

Dec 14, 2026: Codex gathered every state's statutes in `ConLawReview/Statutes Data/` (7.4 GB). `Tocqueville/us-<st>.sqlite`
are the Tocqueville Project's databases (Hugging Face, CC BY 4.0 / CC0; credit it plus the official source); uniform schema
codes/nodes incl. constitutions. Inventory: ConLawReview/State-statute-downloads.csv. Excluded: AR, MS, TN (FindLaw copies),
AZ (volunteer mirror), GA, CO (copyright questions; owner to decide). Built via one generic scripts/tocqueville_adapter.py.
Live after Dec 14: Codex's KY, MO, WY, NE, ME (text-only adapters). State codes page has a tile map + A-Z list.
Dec 14 evening: 49 states + D.C. live. Codex added CO (OLLS data export, labeled unofficial), GA (2025 edition from
General Assembly PDFs, historical), AR/MS/TN (2020-21 Public.Resource.Org releases, labeled historical). Only Arizona
missing (azleg.gov 403s bots; route = Legislative Council records request; drafts in Statutes Data/Review 2026-12-14,
not sent). Cite files for keys with ':' are stored with '~3A' (build_usc_cites.cite_path; app-code.js citeFile).
