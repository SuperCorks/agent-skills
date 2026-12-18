---
name: catch-me-up
description: Get the user back into an old agent thread without rereading it. Reads the thread, its Kernel task or Track, and whatever happened since, then says in 15 seconds what this was, where it stands, and the one next step, or that it is finished and ready to clean up. Read-only. Use when the user says "catch me up" or "catch up" on its own in a thread, or names one thread, task, or PR to pick back up. Not for "what's next?" while work is under way, catching up on a client or updating Kernel (kernel-catchup), recaps over a period (work-report), or catching up on Slack or email (their reader skills).
---

# Catch Me Up

The user is back in a thread they no longer remember. Tell them where it stands today and give them one thing to say yes to.

This is read-only. Don't push, comment, clean up, settle, send, or write to Kernel, work summaries and thread links included, until the user answers. Their usual answers are "Ok proceed", "Cleanup", and "Settle this thread", so end on something those answer.

## 1. Rebuild the thread

Read the current thread. If it was compacted, or the user named another one, read the original messages with `t3_thread_read` or `agent-thread-reader`. In a long thread, read the launch, the user's messages, your replies to their last few, and the end, and use Kernel work notes for the rest. Take from it:

- the goal, the user's later corrections, and the answers they picked in question cards, which `t3_thread_read` shows only with `view: "activity"`;
- what it belongs to: one Kernel task, a Track, several tasks, or none. The launch message's YAML has the task `id` and handoff ID, but its description is frozen at launch; otherwise look for task keys in the title, messages, and links. `GET /tasks/{key}` accepts a key. Keys change when a task moves, so use the one it returns;
- what was left hanging: a question to the user, a draft not sent, an approval not given, a check still scheduled.

## 2. Check what is true today

The thread's last message describes the day it was written. Check each thing it depends on, in parallel, and only what applies.

**Kernel first** (`kernel`), when there is a task:

- The task now: lifecycle, blocked reason, dates, and description edits.
- Since the thread went quiet: comments (`?order=desc`), work notes, attachments, and reader feedback on report links.
- Its [review packs](../kernel/references/review-packs.md): `changes_requested` means the user already reviewed this and it is the next step. `waiting` means the next step is their review: give the `/t/KEY/review` link.
- Later threads that may have finished or replaced this one: the task's other Codex and T3 Code handoffs with the `outcome` each reports (`data.handoffs` from `GET /integrations/t3code/tasks/{taskId}` and `/integrations/codex/tasks/{taskId}`), and others `t3_thread_search` finds by key, repo, or PR, since not all are linked.
- For a Track: the live Track's open tasks in `items` order, not the list in the launch message.
- For several tasks: the status of each, then depth only on those that changed or were left open.

**Then the sources it points to:**

- Slack, email, Asana, and Linear threads the task or the thread links. Read to the end: a reply may have answered the question, and the user may have sent the draft themselves.
- Meetings since then, when the work was waiting for one.
- Anything shipped or configured: whether it is live and working, when a read-only look is cheap. Otherwise say when it was last verified.
- Code: `git fetch`, the PR if there is one, and uncommitted or unpushed work in the worktree. If the branch is behind, look for changes on the base that break its idea, and for conflicts with `git merge-tree --write-tree HEAD origin/<base>`, which sees committed work only. Don't update it: `full-send` and `full-stop` do that.
- Scheduled checks bound to this thread (`list_scheduled_tasks`, matched on the thread ID): what the past ones found, and what the next ones are for.

If a source that could change the verdict can't be read, say so in one line and don't call the work finished.

## 3. Decide

Judge by the main goal. Loose ends, such as a merged worktree or an unpushed note, go in the next step and don't change the verdict.

- **Finished:** everything the user asked for was delivered, no one is waiting on the user about it, and no review or scheduled check is still to come. Follow-ups that Kernel already tracks elsewhere don't count.
- **No longer needed:** replaced, cancelled, or solved elsewhere. Point to the evidence, such as a message, a later thread, or a merged PR.
- **Waiting on someone:** the next move belongs to a client, a teammate, or a date, such as a scheduled check. Say when that is.
- **Yours to move:** everything else, and every close call. Say what the doubt is. A newer unanswered message on the same subject belongs here, even when the task is Done.

A merged PR or a Done task does not prove the work is finished, and an open task does not prove it isn't. Work that exists only in a worktree is never finished.

## 4. Tell them

Write for someone who remembers nothing and has 15 seconds: under about 150 words before any draft. Plain words, no commit logs, no account of how you checked, no names that were only invented in the thread. Link tasks as `[KEY](https://app.krnl.work/t/KEY)`.

1. **The verdict**, in one line.
2. **What this is:** one sentence on who wanted what, and why.
3. **Where it stands:** what exists now, with the links to open, and anything still unverified.
4. **Since you left:** replies, comments, decisions, or results that matter. Leave it out if there are none.
5. **Next step:** one recommendation, worded so "Ok proceed" is a complete answer. Lead with whatever is broken or overdue. A decision only the user can make, or a message only they can send, goes on its own line, outside what the yes covers.

When the thread covers several tasks, add one line to 3 for each that needs the user, at most five, and sum up the rest together.

The next step depends on the verdict:

- **Finished:** offer to clean up and settle, and list what that covers: the worktrees and branches this thread made or finished the work of, once that work is confirmed on the base branch; its dev servers and temporary files, and scheduled checks whose purpose has ended; and the Kernel task's move to Done when its full scope is met. Name anything you would keep. If it is already settled, offer only what is left, such as the task's move to Done. With nothing left, say so and stop: no next step is needed.
- **No longer needed:** the same, plus any PR or issue of ours to close. Closing posts no comment. If one is worth leaving, show it as a draft with its link. Say that the Kernel task is still open. Don't offer to drop it.
- **Waiting on someone:** who, for what, and since when. If a check is already scheduled, say when it runs next. Otherwise offer `monitor-and-snooze`, or a follow-up draft if it has been too long.
- **Yours to move:** do the work, or make the decision it needs. Name `full-stop` or `full-send` when the rest is a code change. When the work shipped and only its review pack is waiting, lead with that: the next step is to open the review, and "Ok proceed" then means they are satisfied and you mark the task Done. Put a question the thread left open here again, with its context and your recommendation.

Put any message owed to someone below the summary as a draft (`my-voice`), with the link to where it goes.

If Kernel disagrees with what you found, such as a task still Blocked after the client answered or a description that is out of date, say so in one line. Offer a lifecycle change only where the Kernel skill's rules allow it, and a description fix under `task_metadata`. When the whole client looks out of date, suggest `kernel-catchup`.

## After the answer

A yes covers what you listed and nothing else, and never sends a message or creates a public link unless that was the thing listed. If the user named another thread, act on that thread's ID, project, and worktree, not the current one's. Follow the Kernel presets, or the organization's autonomy contract when it has one. Remove a worktree or branch only after checking that it has no uncommitted work and that its changes are on the fetched base; stop processes by recorded handle, never by port, name, or pattern. Leave anything another thread is still using. Settle last with `t3_thread_organize`, and leave the thread unsettled if a step failed.
