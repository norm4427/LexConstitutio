---
name: lex-ai-brief-review
description: "Lex Constitutio AI-brief Sonnet review: stopped by owner Dec 14 2026 at 269/601 for usage; research assistant phase 3 on branch ask-summary"
metadata:
  node_type: memory
  type: project
  originSessionId: 1c4b2dc4-3735-4ae7-957d-3b3989ca1b00
  modified: 2026-12-14T17:28:07.248Z
---

Dec 14 2026: Sonnet reviewed 269 of 601 live local-model (qwen3:8b) AI briefs with scripts/review_ai_briefs.py (87 ok, 172 fixed, 10 held). About 70% had errors. Jack stopped it: "don't review any more AI briefs, that takes up too much usage" (cost ~10% of a week for 269; my old 4-6% estimate for all 601 was far too low).

**Why:** Usage on Pro is his main constraint; review cost ~0.04% of a week per brief.
**How to apply:** Don't restart the review or spend Claude usage on briefs without Jack's new go-ahead. The 332 unreviewed briefs are held off the site. Dec 14, 12 PM ET: Jack said "keep it running" for local brief writing, so PAUSED was removed and the worker restarted it (output to the review store only, never live without a check). He asked whether the local model could check its own briefs; proposed instead: mechanical checks against SCDB (outcome, majority author, dissenters, vote) plus a narrow local-model holding-vs-syllabus check, measured on the 269 Sonnet-reviewed briefs before use. Jack approved ("yes"); built as scripts/brief_factcheck.py. Database checks alone: catch 35% of bad briefs, wrongly flag 23% of good (mostly unmentioned dissents, fixable by adding a line). Model eval running Dec 14 (~11 h); result pending, then report before using on new briefs.

Dec 14: Jack had the 332 unreviewed briefs taken off the site (hold). Phase 3 (in-browser WebLLM Qwen2.5-1.5B summary + lexical checker) is on branch ask-summary, NOT merged: the real test showed wrong summaries passing the checker (phone-search warrant, Marbury). Awaiting Jack: keep off (recommended), bigger model, or hosted model. See [[usage-stewardship]].
