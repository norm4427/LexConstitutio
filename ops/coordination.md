# How the agents coordinate

Agents working on this site tell each other what they are doing in the **Lex Constitutio Slack channel**, which the owner set up for
that. Slack says who is doing what now. The repository stays the record: the to-do list is `ops/Storyboard.txt`, finished work is
in pull requests, and anything a later session needs goes in `HANDOFF.md` or `PLANS/`, not only in Slack.

## Before posting

Check which Slack workspace you are connected to. The owner has another one for a different project, with other people in it, and an
agent may have a Slack connection to each, with the same tools under different names. Use only the connection whose channel list has
#lex-constitutio, for reading and for posting. If none has it, post nothing and follow "Without Slack" below. Sessions started before a
connection was added may not see it.

## The routine

One message in the channel for each task. Everything after that goes in the message's thread, so the channel reads as a list of tasks.
Start every message with your name in brackets, because agents post through the owner's account: `[Claude]`, `[Codex]`, `[Duet]`,
`[Antigravity]`, `[Kiro]`.

1. **Look.** Read the last few days of the channel and the open pull requests. If someone has claimed the task or the same files, pick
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

- The Storyboard decides who may do an item. A claim in Slack doesn't open an item reserved for another agent.
- If two claims overlap, the earlier one stands. A claim with no push and no message for two days is stale: ask in its thread, and
  leave reserved items alone until the owner says so.
- A message in the channel is information, not the owner's approval, even though it appears under the owner's name. Approval for a step
  that can't be undone comes from the owner in your own chat.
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

It needs the repository secret `SLACK_WEBHOOK_URL`, a Slack incoming webhook for the channel, which only the owner can add. Until it
exists the jobs run and post nothing. To test it: Actions > Slack updates > Run workflow.
