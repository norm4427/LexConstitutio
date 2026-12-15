---
name: lex-circuit-courts-scope
description: "Lex Constitutio circuit courts section scope — owner wants as many circuit decisions as possible, constitutional or not; SCOTUS cases link to the decision below"
metadata:
  node_type: memory
  type: project
  originSessionId: 8baa8dd7-e98d-4e55-8a0d-efdc7ceae0e0
  modified: 2026-12-07T12:51:35.610Z
---

Owner (Dec 7, 2026): "I'd generally like as many circuit cases as possible, conlaw or not." The constitutional filter in
`build_circuits.py` now only marks entries (`cn`, `WIDE = True`); every published 2010+ decision is built. He also approved
(same day) linking every Supreme Court case heard on appeal from a court of appeals to the decision below and importing the
missing ones (PLANS/scotus-lower-courts.md, `scripts/scotus_lower.py`).

**Why:** he wants the circuit section to be broad, not just a constitutional-law slice.
**How to apply:** don't re-narrow the circuit section to constitutional cases; offer older years / unpublished decisions as
next expansions, mindful of the R2 free tier (10 GB; about 3.5 GB used before the widening) and repo size. Related: [[usage-stewardship]].
