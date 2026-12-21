# Clause pages as hubs (brainstorm idea 9)

Built by Duet, Dec 20, 2026, branch `duet/clause-hubs`, stacked on `duet/usc-splits` (#79), `duet/split-clauses` (#77)
and `duet/clause-xwalk` (#75).

## What changed

Each Annotated Constitution clause panel (`#/corner/constitution?c=<clause>`) gets a "Connected" section and nav link,
placed after the scholarship and before the drafting history, from `docs/app-clause-hub.js` (loaded when a panel opens,
like the drafting history):
- Doctrines that rest on the clause (clause-xwalk.js), linking the doctrine pages.
- Originalist's Corner topics (clause-xwalk.js).
- Circuit splits whose question or sides name the clause (split-links.js), unresolved first, up to five, with a link to
  `#/splits?cl=<clause>`. A split tagged only with a whole amendment (Amendment I) shows on that key's clause only when
  the key has one clause, so Amendment I splits don't land on all five First Amendment panels.
- Cases pending at the Supreme Court on those doctrines (pending.js), one row per docket, argued and granted first.
- Early federal laws: the historical analogue finder's subjects sorted under the clause.
Any part with nothing behind it is left out; a clause with nothing connected gets no section.

Also here: the split rows on doctrine pages (#77) and Code pages (#79) now read "circuits split 3 to 2" instead of
"3 to 2 circuits".

## Left for later

- Circuit decisions that turn on the clause: the circuit index is split into 1,045 court-year files and the court pages
  filter one court and year at a time, so a cross-court list needs a small per-clause count file built on the PC
  (from circuit-index/) or a new filtered view. Not done here.
- State counterparts: waits on brainstorm idea 14 (state provisions mapped to federal clauses) and the state PRs.

## Checks

- `node tests/clause-hub.cjs` (renders the section from the real data for the Fourth and Second Amendments and Equal
  Protection; Amendment I splits stay off single-clause panels; an unconnected clause gets nothing),
  `node tests/split-links.cjs`, `node tests/clause-xwalk.cjs`.
- No browser in the cloud session: on the PC preview open `#/corner/constitution?c=fourth-amendment`, `?c=equal-protection`
  and `?c=twentieth-effective` (no section) at desktop and phone width; check the nav link scrolls to the section.
- Stamp changes reverted; re-run `sh scripts/stamp.sh` when merging (it stamps the new script's URL via LC_VER).
