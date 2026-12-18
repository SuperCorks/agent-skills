# Agent time share

Bill a share of agent run time on top of attention only when the user has a private policy at
`~/.agents/skills/kernel-time-drafts/billing.local.json`, or another file they name (pass it with
`--policy`). Without one, or when it can't be read, use attention time and the
usual minimum. The file is private: never commit it, and never put the share in a work note.

```json
{"agentShare": 0.2, "roundUpMinutes": 5, "minimumMinutes": 0}
```

A task's time for the day is `attention + agentShare × agent run time`, rounded up once to the next
`roundUpMinutes`, then raised to `minimumMinutes`. These replace the 15-minute minimum. This applies
to new drafts: don't recalculate an existing draft unless the user asks.

## Calculate it

1. Export the run intervals of every T3 environment for the same window. On a remote environment,
   pipe the script to `python3 -`, as for the attention log.

   ```bash
   python3 scripts/agent_time.py runs --db ~/.t3-fork/userdata/statev2.sqlite \
     --start 2026-11-05T00:00:00-05:00 --end 2026-11-06T00:00:00-05:00 > /private/path/runs-local.json
   ```

2. Write the task file after attributing the work and estimating attention:

   ```json
   {"tasks": [
     {"ref": "abc-1", "key": "ABC-1", "attentionMinutes": 11.4, "threads": ["<thread id>"],
      "recorded": [["2026-11-05T09:00:00-05:00", "2026-11-05T09:30:00-05:00"]]},
     {"ref": "abc-2", "key": "ABC-2", "attentionMinutes": 3,
      "threads": [{"threadId": "<shared thread id>", "from": "2026-11-05T13:00:00-05:00"}]}],
    "ignoreThreads": ["<scheduled or internal thread id>"]}
   ```

   - `attentionMinutes` is the estimate before any rounding or minimum. Leave out attention already
     covered by the task's recorded entries or another open draft.
   - List only the workstream's top thread. Delegated child threads follow their parent. List a
     child on its own when it worked on a different task, unless its title starts with that task's key.
   - Use `from` and `to` when a thread moved from one task to another.
   - `recorded` holds the task's recorded entries for the day, and `drafted` its blocks in other open
     drafts. Include every task a thread worked on, even one fully covered, so its runs aren't billed
     to another task.
   - Include tasks that agents worked on for the user without attention that day. Put threads marked
     `scheduledOnly` in the runs output in `ignoreThreads`, along with any thread the user leaves out.

3. Allocate, using `durationMinutes` as each task's block for the day. Create no block when it is 0:

   ```bash
   python3 scripts/agent_time.py allocate --runs /private/path/runs-local.json \
     --runs /private/path/runs-remote.json --tasks /private/path/tasks.json > /private/path/agent-time.json
   ```

## What the script counts

- A thread and its delegated children are one workstream, and each clock minute in it counts once,
  however many agents were running. Separate workstreams each count in full.
- A child linked to its own task, or whose title starts with a task key, takes the minutes it runs.
  Other minutes are split evenly between the tasks sharing the thread.
- Runs that never started, or were cancelled with no activity, are left out. Interrupted, failed
  and cancelled runs count until they stopped: T3 marks runs cut off by a restart as cancelled. A
  silence over 15 minutes inside a run counts as 15.
- Runs during time already recorded or drafted on a task the thread was covering are left out, and
  never move to another task. A task with recorded time that day gets a top-up rounded to the next
  minute, or nothing under 5 minutes.

## Before creating the draft

- Resolve `unmappedThreads`, which lists minutes no task claimed, by workstream: map them, ignore the
  thread for a reason, or report them as a gap.
- Resolve `unknownThreads`: the environment wasn't read, or the thread didn't run that day.
- Put the calculation in each draft note: attention, agent minutes, the share, the rounding and any
  recorded time excluded. A task with no attention starts at its own agents' first run.
- Report the day's totals alongside the review link: attention + agent share − dropped top-ups +
  rounding = drafted minutes.
