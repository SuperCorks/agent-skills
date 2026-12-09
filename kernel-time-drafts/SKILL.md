---
name: kernel-time-drafts
description: Reconstruct past work into Kernel bulk time drafts with verified thread and tracker associations, or consolidate fragmented draft entries into reviewable blocks while preserving reviewed dates and staged links. Use for catching up time entries and their links and for regrouping drafts, not invoices, task effort estimates, accepting drafts, or catching up a client's tasks and Inbox (kernel-catchup).
---

# Kernel Time Drafts

Produce a private Kernel review link with useful work blocks and the supporting entities staged on the right tasks. Default to a **15-minute minimum per consolidated block**, unless the user specifies otherwise. Minute-by-minute activity is evidence for grouping, not a useful final draft.

Use the sibling [Kernel skill](../kernel/SKILL.md) for authentication, current API documentation, versions, and idempotency. This skill adds reconstruction and grouping decisions, without replacing the live API contract.

## Scope and current state

- Resolve dates in the user's timezone, including different ranges per client. Determine each entry's date after timezone conversion; UTC date prefixes are insufficient.
- Read the current draft, including removed entries and task links, and save a private before snapshot. The user may have edited it since creation. If asked to adjust one date, preserve all other dates exactly, including removed entries. Preserve task definitions, staged changes, task assignments, integration links (including removed history), and billing flags unless explicitly asked to change them.
- A request to prepare or adjust a draft authorizes that draft work. It does not authorize acceptance, changes to recorded time, task completion, or changing task Duration estimates. Do not add an approval step to work already authorized.

## Review link

Build the link you report from the API's actual `reviewUrl`, never from a path you assemble. When the draft covers a single local date (`startsOn` equals `endsOn`), add `view=day`, `date=<that date>` and `planner=1`, for example `https://app.krnl.work/time/drafts/<draftId>?view=day&date=2026-11-09&planner=1`. If `reviewUrl` already has a query string, append them with `&`. Report a multi-day draft's `reviewUrl` unchanged.

## Reconstruct work when needed

Start with Kernel's portfolio, tasks, recorded time, and open drafts. Reuse existing tasks by UUID and preserve billing settings. Search before proposing tasks; proposed tasks stay inside the draft until acceptance.

Use relevant available evidence: dated agent conversations, task work notes, authored Slack or email, meetings, and version history. Follow the relevant reader skills. Reading history does not authorize messages or changes in those sources.

- Exclude work already covered on the same task: add no block when a recorded entry, another open draft, or another block in this draft already spans that task's work around the same time. Never alter recorded time.
- Agent execution is not a human timesheet. Do not charge an entire background run, overnight wait, deployment queue, or thread lifespan. Deduplicate inherited messages and child-agent work against the parent assignment.
- Messages and commits establish work, rarely its precise duration. Label reconstructed durations and placement as estimates in the entry's **draft note**, never its work note (see [Work note and draft note](#work-note-and-draft-note)). Retain useful source links, and leave uncertain client attribution unresolved.
- Do not manufacture work for a client merely because it exists in the portfolio. Mention meaningful coverage gaps.

### Attention evidence from T3 and Kernel

Read both attention logs before estimating durations. Keep every output private, like other
source history.

1. **T3:** [scripts/t3_attention.py](scripts/t3_attention.py) opens an environment's
   `userdata/statev2.sqlite` read-only and prints, per thread, the user's views, read aloud
   listens, messages, approvals and other touches in the window. Run it for every environment
   with threads in the window: a remote environment keeps its own database, so run it there
   read-only.

   ```bash
   python3 scripts/t3_attention.py --db ~/.t3-fork/userdata/statev2.sqlite \
     --start 2026-11-05T00:00:00-05:00 --end 2026-11-06T00:00:00-05:00 \
     --read-aloud-dir ~/.t3-fork/userdata/read-aloud > /private/path/t3-local.json
   ```

2. **Kernel:** [scripts/kernel_attention.py](scripts/kernel_attention.py) reads Kernel's
   attention ledger for the same window (`GET /attention/observations` and the weeks' coverage,
   owner-only, `attention:read`) and combines it with every T3 output you pass. It reads
   `KERNEL_AGENT_API_KEY`, so run it through `zsh -lic` when the key isn't in the environment.

   ```bash
   python3 scripts/kernel_attention.py \
     --start 2026-11-05T00:00:00-05:00 --end 2026-11-06T00:00:00-05:00 \
     --t3 /private/path/t3-local.json --t3 /private/path/t3-remote.json > /private/path/attention.json
   ```

Estimate from the combined output. Its `threads` keep each T3 thread's messages, touches,
switches and first plays, and replace `attended` with the union of both logs, so time seen by
both counts once:

- `t3Minutes` and `kernelMinutes` give each log's own total. `kernelOnly` lists the attended time
  only Kernel saw, for example from an environment whose database you could not read. A thread
  with `t3Minutes: null` came only from Kernel: it has no messages or touches, so find its title
  and messages through the thread reader before using it.
- `kernelUncountedListenMinutes` is autoplay with no sign of the user nearby. It is not attended
  time.
- `outsideT3` holds the ledger's other lanes, each with its organization, project or task hint:
  - `meeting`: calendar meetings. `measured: false` means the scheduled length, not the actual
    one. Check recorded time first: a meeting is often already tracked.
  - `kernel_ui`: time on Kernel pages, by `area`. Planning in Kernel is rarely client work: count
    it only when the area or entity ties it to a client task.
  - `send_estimate`: estimated composing time for sent Slack or email messages
    (`measured: false`). Treat it like the composing allowance around T3 messages, and don't add
    it again for messages already counted that way.
  - `foreground`: the app in front, such as a browser, with any hint. Use it for work outside T3,
    such as browser work during a handoff.
- `coverage` lists, per local day, the lanes that had time and the standing gaps that apply, such
  as CLI turns or phone reading that is never collected. Missing time in an uncovered lane is a
  gap to report, not evidence of no work.

For T3 threads:

- `attended` is the strongest evidence of the user's own time on a thread. It merges two kinds of
  entry from the attention logs:
  - Views: the thread on screen in the app in front while the user used it.
  - Listens: read aloud that the user started, or that autoplay started with other signs of the
    user nearby.
- A desktop or web view that ends `idle` stops at the last input. Allow a few minutes of reading
  after it, never the whole gap.
- Base each task on its threads' attended time plus composing time around the user's messages,
  then apply the grouping minimum. Agent run time between touches is not the user's time.
- Listening to one thread while another is on screen is parallel work: count both.
- Messages, approvals, and listens show when the work happened. Place blocks at those times.
- `fallbackUntil` marks the part of the window before the environment kept an attention log.
  There, estimate from messages and touches as before, helped by:
  - `switches`: navigating to the thread.
  - `firstPlays`: the first play of a cached read aloud recording of one of its answers, matched
    by transcript. Replays and listening time are not recorded.
- `unmatchedFirstPlays` counts recordings tied to no thread, such as pronunciation previews.
- Put the basis in the draft note: attended minutes and which log they came from (T3, Kernel or
  both), plus any lane outside T3 that you used.

## Work note and draft note

Every draft entry has two text fields, and acceptance treats them differently:

- **`note` (work note)** becomes the time entry's note, so it may reach a client. Write only what
  changed, what was decided, and what remains. Keep out how long the block really took, that it
  was estimated or raised to a minimum, which evidence it came from, agent or tool names used as
  evidence, run time or waiting, and overlaps with other time. References a client would
  recognize, such as a pull request or a shared document, can stay.
- **`draftNote`** stays in the draft and its history; acceptance never copies it. Put the estimate
  basis here: the original minutes and the minimum applied, the evidence window and sources
  (agent threads, Slack, commits, with their links), what was excluded (agent run time, waiting),
  and placement caveats.

Send `draftNote` on entry creation (`entry.draftNote`, including the atomic `assignment` form) and
on `PATCH`. Reads return it for every entry. Before reporting the review link, read the final
aggregate and check that no entry's `note` carries estimate rationale, and that each estimated or
minimum-raised block has its basis in `draftNote`.

Existing drafts keep any estimate text already in a work note: do not move or rewrite it unless
the user asks, and preserve both fields exactly on dates you are not asked to change.

## Stage the supporting entities

When reconstructing work, stage the actual supporting Codex/T3 Code threads, Asana tasks, Linear
issues, GitHub issues and pull requests, and relevant HTTP(S) resources on each draft task. A
source merely mentioned in a conversation is not necessarily work for that task. Confirm the
relationship from the evidence and preserve unresolved attribution as a gap.

Use the Kernel skill's [Bulk time drafts and staged links](../kernel/SKILL.md#bulk-time-drafts-and-staged-links)
workflow and the current API guide:

- Save the draft's task and entry rows first. Stage links through
  `POST /bulk-time-drafts/{draftId}/tasks/{taskRef}/links` with `{version, link}` and
  `Idempotency-Key`; do not create placeholder live tasks or attach directly to an existing task
  while the work is awaiting review. Link staging requires `time:write` and `tasks:write`.
- For thread lookups, use **`draft.tasks[].id` as `taskId`**, including for an existing-task row.
  The row's `ref`, the parent draft ID, and the live task ID are different identities. Resolve the
  exact source thread and machine/environment through trusted thread metadata or the relevant
  reader, then stage the verified `{provider, machineId, lookupId, threadId}` result within its
  two-minute expiry. T3 threads use `provider:"t3code"` even when their model is Codex; native
  Codex sessions use `provider:"codex"`. Never select a thread or host by recency alone.
- Use the native Asana, Linear, GitHub issue, or pull request provider when available; a URL in an
  entry note does not create that association. Send provider identities and let Kernel resolve
  metadata. If a source is inaccessible or unverified, retain useful references in notes and
  report the missing association. Staging starts no agent turn or external task creation.
- Serialize link writes with other draft edits using each response's aggregate version. After an
  uncertain response, reuse the same request body and idempotency key, then inspect the draft.
- Verify the final aggregate has the intended active `tasks[].links` on the correct task rows.
  Report the staged sources and any gaps alongside the review link. Signed-in acceptance applies
  the associations with the task changes and time entries atomically; API keys cannot accept.

For regrouping alone, preserve existing links. If task reassignment is requested, moving all its
entries so the source row becomes orphaned carries its active links to the replacement; moving
only some entries leaves the links on the retained source. Re-read the resulting rows and stage
additional associations only when the evidence supports them. Removing a task or its last entry
excludes its links from acceptance. A plain link removal uses the draft link DELETE endpoint and
retains the removed row in history.

## Group into useful blocks

Group by **local date, task, and billable setting**. Start with one block per task per day. Split only when distinct sessions materially help review and every resulting block meets the minimum.

1. Sum fragments first, then apply the minimum once. Twelve one-minute fragments become one 15-minute block, not twelve 15-minute blocks. A 34-minute total can remain 34 minutes: a minimum does not mean rounding every duration to quarter hours.
2. Keep tasks and clients separate. Do not redistribute minutes between unrelated tasks to make blocks fit. Bring consolidated totals below the minimum up to that minimum and disclose the added time.
3. Place each block at its observed work, starting at the densest cluster of activity. Explain in the draft note that scattered activity is represented as an estimated block, rather than implying its interval was measured. Keep the entire interval within its local date.
4. Preserve user notes and useful source links in both fields. Grouping disclosure goes in the draft note, kept apart from the fragments' own descriptions, which stay in the work note.
5. Parallel work is normal. Blocks for different tasks may overlap each other and recorded time: never move a block away from its evidence to avoid overlap, and don't flag, report, or note such overlaps. Do not claim the timeline is exact or inflate duration to fill the whole evidence window.

Compute counts and totals from the actual plan. Report the before/after total and added minutes when the minimum changes the total; do not hand-calculate or hard-code them.

## Regroup an existing day

The offline helper [scripts/regroup.py](scripts/regroup.py) plans grouping from a complete current draft snapshot. It makes no API calls and needs no credentials:

```bash
python3 scripts/regroup.py /private/path/before.json \
  --date 2026-10-24 --out /private/path/plan.json
```

It groups active entries on the selected local date, retains one entry per group, plans soft removal of the redundant fragments, and computes totals and approximate placement. The retained entry's work note joins the fragments' own notes; the grouping disclosure (fragment count, minimum applied, approximate placement) and the fragments' previous draft notes go in its draft note. An operation with `needsWorkNote: true` has no work note to keep: write a client-facing one before applying. Review its intervals before applying. It does not estimate missing work.

Apply through Kernel's live public API:

- Recheck the snapshot before the first write; regenerate the plan if state changed.
- Patch each retained entry before removing its siblings so its task remains referenced. Keep the existing draft and review link.
- Mutate sequentially using the aggregate version returned by the previous operation. Persist each exact request body and unique Idempotency-Key before sending; reuse them only for an identical uncertain retry. On conflict, reread and reconcile.
- Save progress. If interrupted, reconcile current entries with the plan before resuming; never assume earlier writes failed. Stop on persistent errors and report what landed and what remains. Do not discard the draft as recovery.

Read the final aggregate, then verify against the original snapshot and the exact applied plan:

```bash
python3 scripts/regroup.py /private/path/before.json \
  --date 2026-10-24 --verify /private/path/after.json --plan /private/path/plan.json
```

The check covers untouched dates, task definitions (including their staged link snapshots), retained entry identity and billing, planned removals, minimum duration, and computed totals. Return the [review link](#review-link) built from the API's actual `reviewUrl`, with a short account of the affected dates, block count, minimum, total changes, staged sources, and association gaps. Acceptance stays with the user.

Keep private snapshots, source history, credentials, and client-specific examples outside this skill folder.
