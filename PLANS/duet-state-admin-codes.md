# State administrative codes and registers: 50-state inventory (Duet stream duet/state-admin-codes)

Dec 20, 2026. Storyboard: ADMINISTRATIVE LAW EXPANSION, "Higher effort" item 1 (current state administrative codes and
registers: inventory all 50 states, prioritize official reusable structured sources, then state-specific adapters).
Jack's go-ahead: Dec 20, 01:56 UTC ("yes" to starting the bigger admin-law items).

## What is here

`ops/state-admin-codes.csv`: one row per state with

- the code's official name and publisher, and its URL;
- the register (where proposed and adopted rules are published) and its URL, or a note that the state has none;
- format, whether a structured or bulk source is known, reuse terms, coverage dates, a priority and notes;
- `Checked`: how far the row was verified.

## How far it was checked (read this before relying on a row)

The cloud session could not reach any state host: every state site, and law.cornell.edu, is outside the session's allowed
hosts (the proxy refused them on Dec 20). `www.ilga.gov` was added to the allowed hosts on Dec 19 but did not answer from
this session. So **every row comes from the session's own knowledge of these sites, not from a fetch**. URLs can have
moved and the "Reuse" column says "Not reviewed" wherever no terms page was read. The only reuse calls made are the ones
that don't depend on reading terms:

- **Link only** (official text served by a commercial publisher or sold): California and New York codes (official
  compilations on a vendor's free site), New Jersey and Vermont (vendor public-access sites), Massachusetts (official CMR
  sold by the State Bookstore; agency copies on mass.gov are unofficial). The California and New York registers are state
  PDFs and may still be usable.
- Everywhere else the source is a state agency or legislative office. That makes reuse likely but not settled: each state's
  terms page and robots rules still need reading before an adapter runs (the storyboard's provenance rule).

## Priority (how the "High" rows were picked)

Official, structured, same host as a source the site already uses, and useful for constitutional and administrative-law
research. Best first adapters, in order:

1. **Minnesota** (revisor.mn.gov/rules): the Revisor's site already passed review for the Minnesota court rules.
2. **Ohio** (codes.ohio.gov): the same system as the Ohio Revised Code already on the site; Register of Ohio has filings.
3. **Washington** (app.leg.wa.gov/wac, lawfilesext.leg.wa.gov): whole-code files, same host family as the RCW.
4. **Virginia** (law.lis.virginia.gov/admincode) with the Regulatory Town Hall's stage-by-stage history.
5. **Illinois** (ilga.gov JCAR admin code): host already allowed on Dec 19; try again from a fresh session.
6. **Wisconsin** (docs.legis.wisconsin.gov/code): past code editions by register number (historical versions).
7. **Texas** (TAC and Texas Register; historical register on the Portal to Texas History).
8. **Pennsylvania** (pacodeandbulletin.gov), **Florida** (flrules.org), **South Dakota** (sdlegislature.gov API),
   **Nevada** (same layout as the NRS), **Indiana**, **Iowa**, **Montana**, **Oregon**, **Maryland**, **North Carolina**.

## Adapters: not built yet

The coordinator's brief said to build adapters for the best few states if the sources were reachable. None was, so no
adapter code is in this PR: code written blind against sites nobody could load would only look finished. Each adapter
should follow the existing state-statutes pattern (one script per state under `scripts/`, cache under `data/raw/`,
output to R2) and record, per collection: official source, terms URL and review date, coverage start and end, version
date, and stable identifiers (state code citation, register volume and page or document number).

## Hosts to add for the first wave (in priority order)

`www.revisor.mn.gov`, `codes.ohio.gov`, `www.registerofohio.state.oh.us`, `app.leg.wa.gov`, `lawfilesext.leg.wa.gov`,
`law.lis.virginia.gov`, `register.dls.virginia.gov`, `townhall.virginia.gov`, `docs.legis.wisconsin.gov`,
`texreg.sos.state.tx.us`, `www.sos.state.tx.us`, `www.pacodeandbulletin.gov`, `www.flrules.org`, `sdlegislature.gov`,
`www.leg.state.nv.us`, `iar.iga.in.gov`, `www.legis.iowa.gov`, `rules.mt.gov`. `www.ilga.gov` is already on the list.
Alternatively these adapters can run on the PC, where no host list applies.

## Next steps

1. With hosts added (or on the PC): open each High row's site, read its terms and robots rules, and correct the CSV
   (`Checked` becomes the date and what was read).
2. Build Minnesota, Ohio and Washington adapters first; then a "State regulations" tab beside "State codes", reusing the
   state reader. Registers come second (proposed and adopted rules with dates), historical editions third.
3. Keep Codex-owned work separate: state court rules and AG opinions stay in `#/code/materials`.
