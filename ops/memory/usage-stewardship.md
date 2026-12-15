---
name: usage-stewardship
description: "Lex Constitutio: user is on Pro and wants Claude usage conserved; bulk work goes to the local Ollama model"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 8241f975-8148-4a69-bd31-9a99692a806d
  modified: 2026-11-30T01:53:51.509Z
---

User (Pro plan) wants Claude usage conserved: big batches must not use up the weekly limit. Bulk reading/writing (PDFs, opinions, summaries, tags, sorting) goes to the local model (Ollama qwen3:8b, see LexConstitutio/scripts/local_llm_*.py) even if much slower; Claude writes scripts and spot-checks samples. Cheaper Claude models (Sonnet runner, Haiku subagents) for routine work.

**Why:** user hit 99% weekly in Nov 2026 and said a delegated batch should not consume the whole limit, while still wanting flawless output.

**How to apply:** set budgets (ROADMAP.md "Usage stewardship": batch ≤80% weekly, raised from 70% on Dec 3 2026), read files narrowly, verify model output by script rather than by reading it all. Related: [[push-after-commit]].
