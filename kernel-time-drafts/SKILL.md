---
name: kernel-time-drafts
description: Reconstruct past work into Kernel bulk time drafts with verified thread and tracker associations, or consolidate fragmented draft entries into reviewable blocks while preserving reviewed dates and staged links. Use for catching up time entries and their links and for regrouping drafts, not invoices, task effort estimates, accepting drafts, or catching up a client's tasks and Inbox (kernel-catchup).
---

# Kernel Time Drafts

Produce a private Kernel review link with useful work blocks and the supporting entities staged on the right tasks. Default to a **15-minute minimum per consolidated block**, unless the user or their [agent time policy](#agent-time-share) specifies otherwise. Minute-by-minute activity is evidence for grouping, not a useful final draft.

Use the sibling [Kernel skill](../kernel/SKILL.md) for authentication, current API documentation, versions, and idempotency. This skill adds reconstruction and grouping decisions, without replacing the live API contract.

## Scope and current state

- Resolve dates in the user's timezone, including different ranges per client. Determine each entry's date after timezone conversion; UTC date prefixes are insufficient.
- Read the current draft, including removed entries and task links, and save a private before snapshot. The user may have edited it since creation. If asked to adjust one date, preserve all other dates exactly, including removed entries. Preserve task definitions, staged changes, task assignments, integration links (including removed history), and billing flags unless explicitly asked to change them.
- A request to prepare or adjust a draft authorizes that draft work. It does not authorize acceptance, changes to recorded time, task completion, or changing task Duration estimates. Do not add an approval step to work already authorized.

## Billing for new draft work

Use the client's billing settings for new draft entries and proposed tasks unless the user
explicitly directs an exception. Read `GET /billing/configuration` and the assigned project's
`billableDefault` from `GET /projects`. Use the client assigned to the work, even when a
master payer covers that client.

- With no client, billing tracking off, or a `non_billable` project, use `false`. Otherwise use
  the project's `billableDefault`, or `true` for client work without a project. If the settings
  cannot be read, flag the uncertainty instead of guessing.
- Set both `create.billable` and each new entry's `billable` explicitly. Apply any user exception
  only to the work they named. An invoice review, meeting, or administrative task follows the
  same default as other work. A prior draft's guess is not a user instruction.
- When reusing a task whose flag differs, point out the difference for future timers. Leave the
  live task and existing entries unchanged unless the user asks to change them.

## Review link

Build the link you report from the API's actual `reviewUrl`, never from a path you assemble. When the draft covers a single local date (`startsOn` equals `endsOn`), add `view=day`, `date=<that date>` and `planner=1`, for example `https://app.krnl.work/time/drafts/<draftId>?view=day&date=2026-11-09&planner=1`. If `reviewUrl` already has a query string, append them with `&`. Report a multi-day draft's `reviewUrl` unchanged.

## Reconstruct work when needed

Before estimating time, follow [work reconstruction](references/reconstruction.md) to combine
T3 and Kernel attention logs, deduplicate work and report coverage gaps. Keep evidence private.
Agent runtime and background waits do not establish attended time.

## Agent time share

Some users bill a share of agent run time on top of their attention. When reconstructing a day,
check for their private `billing.local.json` policy and, if there is one, follow
[agent time](references/agent-time.md) to calculate each block. Its rounding replaces the 15-minute
minimum everywhere in this skill. Without a policy, never add agent run time to a block.

## Work note and draft note

Every draft entry has two text fields, and acceptance treats them differently:

- **`note` (work note)** becomes the time entry's note, so it may reach a client. Write only what
  changed, what was decided, and what remains. Keep out how long the block really took, that it
  was estimated or raised to a minimum, which evidence it came from, agent or tool names used as
  evidence, run time or waiting, and overlaps with other time. References a client would
  recognize, such as a pull request or a shared document, can stay.
- **`draftNote`** stays in the draft and its history; acceptance never copies it. Put the estimate
  basis here: the original minutes and the minimum applied, the evidence window and sources
  (agent threads, Slack, commits, with their links), any agent time share, what was excluded
  (other agent run time, waiting), and placement caveats.

Send `draftNote` on entry creation (`entry.draftNote`, including the atomic `assignment` form) and
on `PATCH`. Reads return it for every entry. Before reporting the review link, read the final
aggregate and check that no entry's `note` carries estimate rationale, and that each estimated or
minimum-raised block has its basis in `draftNote`.

Existing drafts keep any estimate text already in a work note: do not move or rewrite it unless
the user asks, and preserve both fields exactly on dates you are not asked to change.

## Stage the supporting entities

When reconstructing work, follow [staging](references/staging.md) to verify and stage supporting
threads, trackers and links on draft tasks. Read it also for reassignment or link removal.
Use Kernel's [Bulk time drafts and staged links](../kernel/SKILL.md#bulk-time-drafts-and-staged-links)
and the current API guide. Regrouping alone preserves existing links. Leave acceptance to the signed-in user.

## Group into useful blocks

Group by **local date, task, and billable setting**. Start with one block per task per day. Split only when distinct sessions materially help review and every resulting block meets the minimum.

1. Sum fragments first, then apply the minimum, or the agent time policy's rounding, once. Twelve one-minute fragments become one 15-minute block, not twelve 15-minute blocks. A 34-minute total can remain 34 minutes: a minimum does not mean rounding every duration to quarter hours.
2. Keep tasks and clients separate. Do not redistribute minutes between unrelated tasks to make blocks fit. Bring consolidated totals below the minimum up to that minimum and disclose the added time.
3. Place each block at its observed work, starting at the densest cluster of activity. Explain in the draft note that scattered activity is represented as an estimated block, rather than implying its interval was measured. Keep the entire interval within its local date.
4. Preserve user notes and useful source links in both fields. Grouping disclosure goes in the draft note, kept apart from the fragments' own descriptions, which stay in the work note.
5. Parallel work is normal. Blocks for different tasks may overlap each other and recorded time: never move a block away from its evidence to avoid overlap, and don't flag, report, or note such overlaps. Do not claim the timeline is exact or inflate duration to fill the whole evidence window.

Compute counts and totals from the actual plan. Report the before/after total and added minutes when the minimum changes the total; do not hand-calculate or hard-code them.

## Regroup an existing day

For an existing draft, follow [regrouping](references/regroup.md) to plan, apply and verify
the selected dates against the original snapshot. Keep the existing draft and review link.

Keep private snapshots, source history, credentials, and client-specific examples outside this skill folder. The gitignored `billing.local.json` is the one exception.
