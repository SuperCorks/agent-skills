## Stage the supporting entities

When reconstructing work, stage the actual supporting Codex/T3 Code threads, Asana tasks, Linear
issues, GitHub issues and pull requests, and relevant HTTP(S) resources on each draft task. A
source merely mentioned in a conversation is not necessarily work for that task. Confirm the
relationship from the evidence and preserve unresolved attribution as a gap.

Follow the Kernel staging workflow linked from the entry file and the current API guide.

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
