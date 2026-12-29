# ops/: working notes that used to live only on the owner's PC

Copied into the repo on Dec 15, 2026 so that sessions working away from the PC (cloud sessions, another computer) have them.
Nothing here is served by the site (only `docs/` is) and nothing here is secret: API keys stay in the gitignored `.keys.env`.

| File | What it is | Where the PC copy lives |
|---|---|---|
| `Storyboard.txt` | The owner's to-do list. **This repo copy is now the one to edit** (the PC file points here). | `../Storyboard.txt` |
| `coordination.md` | Who coordinates (Claude, with Codex as stand-in), the work queue, claims and handovers in the Slack channel, and what GitHub posts there. | none |
| `skill/SKILL.md`, `skill/briefing.md` | The owner's standing rules (the `lex-constitutio` skill). Read SKILL.md before any work. | `../.claude/skills/lex-constitutio/` |
| `Research Features Roadmap.md` | Research features still to build (Storyboard's RESEARCH FEATURES list in detail). | `../` |
| `memory/*.md` | Claude's project memory from the PC (decisions, scope, setup facts). | `~/.claude/projects/.../memory/` |
| `workspace-CLAUDE.md`, `workspace-launch.json` | The workspace CLAUDE.md and preview config (port 8090). | `../` and `../.claude/` |
| `State-statute-downloads.csv` | State statute download sources list. | `../` |
| `westlaw-free-sources.csv` | Dec 18 check of Westlaw's 4,278 legal titles: whether each has a free, reusable source. | none |

## Rules for sessions away from the PC

- Read `coordination.md`, `skill/SKILL.md`, `../HANDOFF.md` and `../ROADMAP.md` first (`../AGENTS.md` is the short starting page). The rules are the same; paths in them that start with
  `C:\Users\jakbe\...` or `%LOCALAPPDATA%` are on the PC and do not exist in a cloud container.
- Edit `ops/Storyboard.txt` (not a PC path) and commit it. If you change a standing rule, edit `ops/skill/SKILL.md`; the PC
  sessions copy it back into `.claude/skills/lex-constitutio/` when they next start.
- `data/raw/` (caches, local-model review stores, logs) is gitignored and exists only on the PC. A cloud session can't see
  job progress; it can only see what the PC's jobs commit.
- The PC keeps running unattended (Windows Task Scheduler, no Claude usage):
  - "Lex Constitutio local job watchdog", every 30 min and at sign-in: `scripts/local_llm_worker.ps1` restarts dead jobs.
    Local-model order: article abstracts, then article tags, then AI case briefs (review store only, never published unreviewed).
  - "Lex Constitutio daily media", 7:00 AM: `scripts/run_scheduled.ps1 media` (commits and pushes itself).
  - "Lex Constitutio Supreme Court refresh", weekdays 10:20 AM and 4:20 PM Eastern: `scripts/run_scheduled.ps1 scotus`.
  Their commits arrive on `main`: always `git pull --rebase` before pushing.
- Don't run `media_fetch.py` / `media_daily.ps1` elsewhere (the PC task owns the news API quotas), and don't run the PC's
  scheduled jobs from a second machine.
