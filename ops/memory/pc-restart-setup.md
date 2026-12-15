---
name: pc-restart-setup
description: "Jack's PC (Win 11 Home) restart handling: update restarts can't be blocked; jobs auto-resume after reboot"
metadata:
  node_type: memory
  type: project
  originSessionId: 4ff624f7-4e74-4e72-b395-116a1e390fee
  modified: 2026-12-11T16:11:20.753Z
---

Set up 2026-12-11 with Jack's approval. Windows 11 Home ignores WindowsUpdate policy keys (NoAutoUpdate, NoAutoRebootWithLoggedOnUsers) and pauses over 5 weeks, so these were removed; update restarts happen after active hours (6 AM to midnight), e.g. Patch Tuesday night.

Resume after reboot: "sign in after update" (ARSO) on; Claude.lnk in the user Startup folder opens the Claude app (runs the scheduled tasks); task "Lex Constitutio local job watchdog" runs scripts/local_llm_worker.ps1 every 2 h and 2 min after sign-in.

Separate open issue: about 6 unclean shutdowns Nov 11 to Dec 6 (freezes or power loss, no bugcheck), not diagnosed.

**Why:** Jack's long local Ollama jobs and Claude scheduled tasks were left idle after an update restart.
**How to apply:** Don't re-add the update policies; after any reboot, check the watchdog log at data/raw/local_jobs_watchdog.log.
