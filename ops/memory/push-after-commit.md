---
name: push-after-commit
description: "Lex Constitutio: push commits to GitHub right after committing, no need to ask"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 8848dcfa-444f-4ddb-a7f0-914035ff5613
  modified: 2026-11-17T02:31:49.905Z
---

For the Lex Constitutio repo (norm4427/LexConstitutio, branch main), push to GitHub as soon as changes are committed; don't wait to be asked.

**Why:** On 2026-11-16 the user said they are the only one looking at the site for now, so live updates carry no risk and they want changes visible immediately.

**How to apply:** After each commit, run `git push origin main` (credentials are cached via Git Credential Manager). Tell sub-sessions working in the repo to push too. Revisit if the user says others are using the site.
