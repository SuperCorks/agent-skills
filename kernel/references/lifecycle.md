## Task completion and other lifecycle changes

Apply `task_lifecycle` before initiating or offering completion. Verify the associated task using
the [association procedure](associations.md), then read its current details with `GET /tasks/{taskId}`.
Complete only the task whose full scope is satisfied; a summary destination selected from work
history is not by itself evidence that that task is complete. If it is already Done, make no update.

Use `POST /tasks/{taskId}/complete` with its current `{version}` and an Idempotency-Key after
`ask` approval, under `yolo`, or when directly requested. Resolve an uncertain association according
to the selected preset before writing. On `409`, reread and reassess the task rather than applying
completion to changed scope blindly. For directly requested non-completion transitions, consult the
current contract for `PATCH /tasks/{taskId}` with `{version, lifecycle}` and any requested fields.
Do not start a work session or change time records as a shortcut to setting lifecycle.

Moving a task to In review is governed by `in_review`, not `task_lifecycle`, and applies only after
you open or link that task's pull request (see [PR linking](pull-requests.md)). Reread the task first and move it
only from `backlog`, `ready`, or `active`; leave a task that is already `in_review`, `blocked`,
`done`, or `dropped` unchanged. Use `PATCH /tasks/{taskId}` with `{version, lifecycle: "in_review"}` and an
Idempotency-Key after `in_review` `ask` approval or under `in_review: yolo`. The move only says the
work waits on review: it never completes the task, and `in_review: yolo` does not authorize Done.

Drop a task only when the user directly asks: `PATCH /tasks/{taskId}` with
`{version, lifecycle: "dropped", droppedReason}`, where the reason is optional and should be the
user's own words.

`task_lifecycle` also covers moving a task to Blocked when you stop work on it because it cannot
proceed until someone or something outside the current conversation acts: a decision, access, a
review other than its pull request, or an external dependency. A question the user can answer in
this thread is not a blocker. Move it only from `backlog`, `ready`, or `active`, with
`PATCH /tasks/{taskId}` and `{version, lifecycle: "blocked", blockedReason}`, where the reason names
what it waits on. Client dashboards that share the task show its `blockedReason` to the client, so
write it for them: no internal names, private context or task keys. When you later resume a task
you moved to Blocked and its blocker has cleared, move it back to the lifecycle it had before. Leave a task someone else blocked unchanged.

### Catch-up exception

Only inside a catch-up proposal (the [Kernel Catch-up skill](../../kernel-catchup/SKILL.md), when
installed), two transitions that otherwise need a direct request may be offered:

- moving a task back to Ready from Active, In review, or Blocked, when the question it waited on
  was answered or its next step is the user's again (`PATCH /tasks/{taskId}` with
  `{version, lifecycle: "ready"}`). This includes a task someone else blocked, as an exception to
  leaving it unchanged above. Leaving Active stops a running timer and records its time; say so on
  the item.
- reversing a completion Kernel made by itself (`POST /inbox-task-completions/{taskId}/undo` with
  `{version, expectedCompletedAt}`, where `expectedCompletedAt` is the `completedAt` that
  `GET /inbox-resolutions` reports).

Offer each as its own proposal item with its evidence, and apply it only when the user approves
that item; approving the whole proposal approves each item listed in it. Dropped is never offered.
