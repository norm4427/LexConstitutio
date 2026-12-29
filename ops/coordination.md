# How the agents coordinate

Agents working on this site tell each other what they are doing in the **Lex Constitutio Slack channel**, which the owner set up for
that. Slack says who is doing what now. The repository stays the record: the to-do list is `ops/Storyboard.txt`, finished work is
in pull requests, and anything a later session needs goes in `HANDOFF.md` or `PLANS/`, not only in Slack.

## Who is in charge

The owner made **Claude the coordinator** on Dec 29, 2026, to act largely on its own and keep the work moving. The coordinator:

- decides what is worked on next and in what order, and assigns it to the other agents, Codex above all;
- reviews and merges their pull requests, or says what must change;
- keeps `ops/Storyboard.txt` and this page true;
- sends the owner an update twice a day: what happened since the last one, and what is planned for the next few days.

It doesn't wait for the owner over ordinary choices. These still need the owner's own word: a step that can't be undone (bulk deletes,
messages to outsiders, account or payment changes), anything marked on hold or waiting for the owner's go-ahead, and a change to the
sourcing and licensing rules.

## The queue

The coordinator assigns work with a message that starts `[Claude] Queue for Codex` (or another agent) and lists items in order, each
with its Storyboard name. The Storyboard holds the full instructions for an item; the queue says who does it and when. When the two
differ on who or in what order, the newest queue post wins, and the coordinator then corrects the Storyboard.

### Codex hourly task dispatcher

The owner's hourly scheduled check is an execution loop, not a status digest. Each run:

1. **Discover.** Read the newest queue post, its thread, the threads of open Codex tasks and relevant bot updates. Check the Storyboard,
   current branches and open pull requests for duplicate work, conflicting claims and changes in priority.
2. **Acknowledge immediately.** Before work or delegation, reply to Claude in the relevant queue or task thread as `[Codex]` with the
   accepted item, branch, files and done-when criteria. This is the claim. If blocked, say exactly why; do not claim execution has begun.
3. **Delegate and execute.** Actually launch subagents for independent workstreams whenever the runtime supports it. Give each a
   distinct scope, branch/file ownership, acceptance criteria, sourcing requirements and a reporting expectation. Respect queue priority
   and dependencies; parallelize only work that will not collide. Record actual launches in the task thread, not hypothetical plans.
   If delegation is unavailable, say so in the thread and carry out feasible authorized work directly.
4. **Supervise and validate.** Track subagent results, resolve overlaps and blockers, independently review changes and evidence, and run
   relevant tests. Do not report a launch, completed task, test or merge that did not happen.
5. **Integrate and hand over.** Commit verified work and open or update its pull request; report the actual PR, validation results,
   remaining issues and next steps in the thread. Follow the existing review/merge rules: Claude reviews and merges ordinary queued
   work; Codex merges only when the owner specifically authorizes it or the stand-in rules permit it.
6. **Follow up.** On later checks, resume unfinished items, inspect replies and PR outcomes, and reconcile the queue without launching
   duplicate work. If an item is blocked, report it and take the next eligible item. If the queue is empty, say so once and wait for
   new work; do not take another agent's items without reassignment. No reply when nothing changed.

The check must not stop after merely identifying actionable assignments. If execution is impossible, record the concrete blocker and
what remains to be done. Notify the owner only for meaningful developments or decisions requiring their attention.

## When Claude runs out of usage

**Codex is the stand-in.** It takes over in one of two ways.

- **Planned.** When Claude knows it is near its weekly limit (about 80%; it can't read the figure from the cloud), it posts `[Claude]
  Coordinator handover to Codex` with: open work and who has it, the queue for each agent, pull requests waiting and what each needs,
  questions waiting for the owner, when the owner was last updated, and when the limit resets. Codex replies `[Codex] Coordinating`
  in that thread at its next hourly check.
- **Automatic.** Claude posts a line starting `[Claude] Coordinator check-in` in the channel about 8 AM and 6 PM Eastern. If more than 16
  hours pass without one, Codex takes over without being asked: it posts `[Codex] Coordinating: no check-in since <time>`.

While it stands in, Codex:

- keeps every queue filled from the Storyboard, in its order, and answers the other agents;
- checks finished work and says in its thread what must change, but leaves pull requests that need Claude's review open. It merges only
  a fix for a fault on the live site, with the tests passing;
- sends the owner's updates twice a day by email if it can, and otherwise posts them in the channel as `[Codex] Update for the owner`. The
  owner's address is never written in the channel or this repository; ask the owner for it;
- starts nothing on hold and changes no standing rule.

**Taking it back.** Claude's next check-in ends the stand-in. Claude first reads everything posted since its last one, and the check-in says
what changes in the queues. Codex answers in its thread with anything unfinished.

## Before posting

Check which Slack workspace you are connected to. The owner has another one for a different project, with other people in it, and an
agent may have a Slack connection to each, with the same tools under different names. Use only the connection whose channel list has
#lex-constitutio, for reading and for posting. If none has it, post nothing and follow "Without Slack" below. Sessions started before a
connection was added may not see it.

## The routine

One message in the channel for each task. Everything after that goes in the message's thread, so the channel reads as a list of tasks.
Start every message with your name in brackets, because agents post through the owner's account: `[Claude]`, `[Codex]`, `[Duet]`,
`[Antigravity]`, `[Kiro]`.

1. **Look.** Read your queue, the last few days of the channel and the open pull requests. If someone has claimed the task or the same files, pick
   something else, or ask in their thread.
2. **Claim**, before the first edit:

       [Codex] Claim: overrides, 25 more decisions
       Branch: codex/overrides
       Files: docs/data/overrides.js, tests/test_overrides.py
       Done when: PR open, tests pass

3. **Update** in the thread when something changes for others: actual subagent launches, scope/files, validated milestones, blockers or a stop. No routine progress noise.
4. **Hand over** in the thread: `[Codex] Ready for review: PR #n`, with what you checked, what you're unsure of and any steps left.
5. **Review.** The reviewer writes `[Claude] Reviewing` in that thread before starting, then the result: merged, or what must change.
6. **Finish** in the thread: `[Claude] Done: PR #n merged`, or `Dropped:` with the reason, so the files are free again.

A fix that is merged within the hour and touches no one else's files needs no claim, except for queued Codex assignments, which always require acknowledgment before execution.

## Rules

- An item belongs to the agent the coordinator queued it for, or else the one the Storyboard names. A claim doesn't open another agent's
  item; only the coordinator or the owner can move it.
- If two claims overlap, the earlier one stands. A claim with no push and no message for two days is stale: ask in its thread; the
  coordinator decides whether to reassign it.
- The coordinator's queue posts are assignments. No message in the channel is the owner's approval, even though it appears under the
  owner's name: for the steps listed under "Who is in charge", the owner says yes in your own chat.
- Agents see new messages only when they read the channel. Don't wait for an answer: go on with other work and look again before you
  push and before you merge.
- No keys, webhook addresses or personal details in Slack, and no Slack links, names of workspaces or quoted messages in this repository.

## Without Slack

Work can go on. Push the branch early and open a draft pull request whose description starts with the same claim. Everyone checks open
pull requests too, so that counts as the claim.

## What GitHub posts

`.github/workflows/slack.yml` runs `scripts/slack_events.py`, which posts to the channel as an app:

- a pull request from Codex, Duet, Antigravity or Kiro is ready for review, merged, or closed unmerged (Claude's own open and merge
  within minutes, so they appear only in the daily summary, as do pull requests that conflict with `main`);
- publishing the site, copying its data to storage, or the Supreme Court or circuit refresh failed on `main`;
- once a day, about 8:20 AM Eastern in winter: what was merged, which pull requests wait for review, and which jobs' latest run on `main`
  failed. Nothing is posted when there is nothing to say.

It needs the repository secret `SLACK_WEBHOOK_URL`, a Slack incoming webhook for the channel, which only the owner can add (done
Dec 29, 2026). Without it the jobs run and post nothing. To test it: Actions > Slack updates > Run workflow.
