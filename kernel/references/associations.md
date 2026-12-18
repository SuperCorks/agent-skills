## Attach the current thread

Apply `thread_attachment` before initiating or offering a link. A direct request to attach the
current thread overrides `off`; identifying a task to work on triggers the configured preset,
not an implicit override. In `ask`, show the thread title/link and target task keys before linking;
approval may cover several named targets together. In `yolo`, proceed for confirmed work targets,
including tasks discovered during the assignment. Skip an association that already exists.

In T3 Code, when `t3_thread_kernel` is available, set the task with it instead of steps 2–4: it also
links the thread. Use those steps only for additional tasks, or when the tool reports that the link
failed.

1. Establish the current thread's integration, exact thread ID/deep link, and host/environment from
   trusted runtime metadata or a thread tool. In T3 Code, use the T3 thread and environment, even
   when the provider is Codex: a native `CODEX_THREAD_ID` may identify its underlying session,
   not the T3 thread. When available, `agent-thread-reader` can resolve that session's local T3
   mapping. Do not infer identity from a matching title, the newest thread, or the first machine.
2. Read the target task to confirm its UUID/key and scope. Read both
   `GET /integrations/codex/tasks/{taskId}` and `GET /integrations/t3code/tasks/{taskId}` to find
   an existing association. Match the exact integration, machine, and thread. Keep its handoff ID
   for subsequent work notes; do not create another link for the same association.
3. For a missing association, read `GET /integrations/{integration}/settings` (`codex` or `t3code`)
   to resolve the matching reachable machine. Use the live contract and integration guide for
   its machine/environment metadata. Submit `POST /integrations/{integration}/thread-lookups`
   with `protocolVersion: 1`, a stable `requestId`, the target `taskId`, verified `machineId`,
   `kind: "link"`, and the current thread's exact `url`. Bound submission, polling, and response
   reads to one 30-second deadline. Poll `GET /integrations/{integration}/thread-lookups/{lookupId}`
   until ready; select only the verified current thread. Ready results expire after two minutes.
4. Submit `POST /integrations/{integration}/links` with `protocolVersion: 1`, a new stable
   `requestId`, the same `taskId` and `machineId`, `lookupId`, and the verified result's `threadId`.
   Each task needs its own fresh lookup. Preserve request bodies and Idempotency-Keys on uncertain
   retries; read the task's associations to confirm success and reconcile an uncertain write.

Linking an existing thread starts no execution and does not change task lifecycle. This preset
does not launch a thread, send a message, unlink an association, or link a different thread.
If exact identity, host access, permission, or lookup validation is unavailable, leave links
unchanged and report the limitation; continue the authorized work unless attachment is required
for it. In `ask`, clarify an ambiguous identity or target before linking. In `yolo`, do not guess
or introduce an approval step. Cancel a timed-out pending lookup through the documented
integration cancellation endpoint; a new attempt requires a fresh lookup.

## Work summaries and notes

- Apply `work_summaries` before preparing or offering a summary. Resolve its destination and prepare its content according to that preset; write only after `ask` approval, under `yolo`, or when directly requested.
- Resolve the current task's confirmed association through both `GET /integrations/codex/tasks/{taskId}` and `GET /integrations/t3code/tasks/{taskId}`; a task can be handed off to either agent, so checking only one endpoint does not prove there is no association. Verify that the supplied `codexHandoffId` or `t3codeHandoffId` belongs to the current thread and the exact Kernel task. For a thread linked to several tasks, use `workNoteTargets`: prefer an active work session, then the closest past time entry. Past recorded work takes precedence over future blocks. Honor an explicit user-selected destination and use that task's matching confirmed handoff.
- In `ask`, resolve ties, missing work evidence, or pending associations with the user before posting. In `yolo`, if the destination or association cannot be verified, leave data unchanged and report the unresolved association without guessing or introducing an approval step. Do not omit an existing but unresolved Codex or T3 Code association to bypass validation.
- A completion summary comes with the task's review pack: submit the pack first, as [Review packs](review-packs.md) describes, or say "No review pack: <reason>" in the summary. This holds however the work ended, merged and shipped included.
- `POST /tasks/{taskId}/work-notes` with `{body, codexHandoffId}` or `{body, t3codeHandoffId}` for the selected task and matching handoff; set at most one. For work with no Codex or T3 Code association on either endpoint, omit both. Post once to one task; do not append the summary to its description. Reuse the same Idempotency-Key after an uncertain response and check existing notes when resuming to avoid duplicate summaries. Return the saved summary link.
- In work summaries and notes that record findings, label each finding `observed` or `executed` (with how), or `inferred` (with from what), as `claim-audit` does. Never record an inferred account or configuration state as fact while the system is reachable.
- Notes support Markdown up to 50,000 characters. Kernel supplies the original date and author and adds a compact activity link. Read with `GET /tasks/{taskId}/work-notes`, following `meta.nextCursor`; `codexHandoffId` or `t3codeHandoffId` filters one association.
- Edit or delete through `/tasks/{taskId}/work-notes/{noteId}` using the current `version`. API keys can change only their own notes. A deleted note keeps a tombstone without readable content, including on idempotent replay.
- Link to a specific summary with `/tasks?panel=task&id={taskId}&panelSection=details&workNote=task:{noteId}`. This source-qualified note URL is distinct from the [short task links](../SKILL.md#linking-to-tasks); keep its note selection intact.
- Time notes stay on their original time entries or drafts. Use their existing APIs for edits, respecting billing and draft restrictions. Kernel’s combined work-note history is signed-in only and must not be accessed with an API key.
