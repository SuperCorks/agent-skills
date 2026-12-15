---
name: monitor-and-snooze
description: 'Park a T3 Code thread while a scheduled check watches for something outside T3, such as a Slack or email reply, a PR review, CI, a deploy or an Asana comment, and wake the thread when it happens. Use when the user asks to snooze, park or wait on a thread until someone replies or something finishes, or to keep an eye on something and come back when it changes. Not for waiting on other T3 threads (snooze untilSettled) or a command this thread started (snooze untilDone).'
---

# Monitor and Snooze

T3 Code lets a thread snooze itself and wake itself. A scheduled task bound to a snoozed thread runs its checks in that thread without waking it, so the check decides when the thread comes back. This needs T3's MCP tools (`schedule_task`, `t3_thread_organize`, `delete_scheduled_task`). Without them, say that snoozing isn't available in this harness and offer the harness's own background monitor instead.

## Pick the wait

- Other T3 threads: `t3_thread_organize` `snooze` with `untilSettled: [threadIds]`. No check needed.
- A background command or Monitor this thread started: `snooze` with `untilDone: true`.
- Anything else: the check below.
- If the source can call a URL (a GitHub webhook, for example), use a `{type: "webhook"}` schedule instead of polling.

## Set it up

1. **Pin down the condition** from the request and the thread: the source (permalink, PR, email thread, task), who or what you're waiting for, and what counts as done. Ask only when you can't tell. Record a baseline now, such as the latest message's timestamp or the current check status, so the check can tell new from old.
2. **Choose the cadence and deadline.** Defaults: every 30 minutes for human replies, every 5–10 minutes for CI or deploys. Deadline: 3 days for a reply, 2 hours for CI, unless the user said otherwise.
3. **Create the check** with `schedule_task`: `schedule: {type: "interval", everyMs}`, `bindToCurrentThread: true`, a short `title` such as "Watch: Dana's reply on Slack". Then call `schedule_task` again with the returned `scheduledTaskId` to put that id into the prompt, so each run can delete its own task.
4. **Snooze** with `t3_thread_organize` `snooze` and `snoozedUntil` set to the deadline. Never use `untilDone` for this: the thread's work is already done, so it would wake at once.
5. **Tell the user** in a few lines: what you're watching, how often, the deadline, and that asking you to stop in this thread deletes the check. Unsnoozing the thread alone leaves the check running.

## The check's prompt

Make it self-contained: a run reads it cold. Include:

- The source link, the baseline and the done condition.
- How to read the source (the skill or CLI to use, read-only).
- Nothing new: answer in one line, such as "No reply yet (checked 14:30)", and end the turn. No other tool calls.
- Done: `delete_scheduled_task` with this task's id, `t3_thread_organize` `unsnooze`, then summarize what arrived with a link. Continue the original work only if the user asked you to; otherwise report and stop.
- Past the deadline: delete the task and report that nothing arrived.
- Can't read the source (expired login, missing access): delete the task, unsnooze, and say what's blocked.
- Never send, post or reply anywhere on the user's behalf.

## Rules

- One check per wait. Before creating one, look for an existing check on this thread with `list_scheduled_tasks` and update it instead.
- Each run is a real turn, so don't check more often than the thing can change.
- If the user wakes the thread or says stop, delete the check.
