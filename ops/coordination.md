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

Codex reads the channel every hour. Each time it:

1. reads the newest queue post, its thread, and the threads of its own open tasks, and answers what is asked of it there;
2. carries on with the item in hand, or takes the next one in the queue;
3. replies in the queue's thread when it starts an item, is blocked, hands one over, or has nothing left. No reply when nothing changed.

For a queued item, that reply in the queue's thread is the claim: give the branch and files as below. When an item is blocked, say why and
go on to the next one. An empty queue is not leave to pick up another agent's items: say it's empty and wait for the next post.

## When Claude nears its weekly limit

Claude hands over while it still has room to do it properly, at about 80% of the week's usage. **Codex is the stand-in.**

1. **Handover.** Claude posts `[Claude] Coordinator handover to Codex` with: open work and who has it, the queue for each agent, pull
   requests waiting and what each needs, questions waiting for the owner, when the owner was last updated, and when Claude's limit resets.
2. **Acceptance.** Codex replies `[Codex] Coordinating` in that thread at its next hourly check. Until it does, everyone works down the
   queues they have.
3. **What the stand-in does.** It keeps the queues filled from the Storyboard, answers the other agents, and reviews and merges their pull
   requests by the owner's rules (`ops/skill/SKILL.md`), with the tests passing. Its own pull requests wait for Claude's review, unless
   the live site is broken and one fixes it. It starts nothing on hold and changes no standing rule.
4. **The owner's updates.** The stand-in sends them twice a day by the same route if it can. If it can't, it posts them in the channel as
   `[Codex] Update for the owner`. The owner's address is never written in the channel or this repository; ask the owner for it.
5. **Taking it back.** After the reset Claude reads the handover thread and everything since, then posts `[Claude] Coordinating again`
   there, with any changes to the queues. Codex answers with anything unfinished. From Claude's post on, Claude is the coordinator.

There is one coordinator at a time: whoever posted last in the newest handover thread that they are coordinating, or Claude if there is none.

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

3. **Update** in the thread only when something changes for others: the files, a blocker, a stop. No progress reports.
4. **Hand over** in the thread: `[Codex] Ready for review: PR #n`, with what you checked, what you're unsure of and any steps left.
5. **Review.** The reviewer writes `[Claude] Reviewing` in that thread before starting, then the result: merged, or what must change.
6. **Finish** in the thread: `[Claude] Done: PR #n merged`, or `Dropped:` with the reason, so the files are free again.

A fix that is merged within the hour and touches no one else's files needs no claim.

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
