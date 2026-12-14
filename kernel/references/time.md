## Bulk time drafts and staged links

Use a bulk time draft when the user wants reconstructed time and task changes to review before
they affect live work. For reconstruction and grouping, use the sibling
[Kernel Time Drafts skill](../../kernel-time-drafts/SKILL.md) when installed. Read the guide's
"Bulk time drafts" and "Stage integration links with reconstructed work" sections for current
payloads and limits.

Create the draft with its task definitions and entries through `POST /bulk-time-drafts`. Reuse
existing tasks by explicit `existingTaskId`; proposed tasks remain inside the draft. Unused task
definitions are not retained, so save an entry using a task before preparing its associations.
Staging supporting associations is part of preparing the requested draft; it does not authorize
live-task attachment, task creation outside the draft, or execution in an external service.

For each supporting association:

1. Find the saved task row in the latest draft response. Its `ref` belongs in draft endpoint paths;
   its `id` is the draft row UUID. Neither is the existing or eventually created live task's UUID.
2. For Codex or T3 Code, resolve the exact thread and machine/environment as described under
   [Attach the current thread](associations.md#attach-the-current-thread), using the relevant history reader for
   a past thread. Use the T3 integration for a T3 thread, including one powered by Codex. Submit
   the normal `/integrations/{provider}/thread-lookups` request with `kind: "link"` and **the saved
   draft task row's `id` as `taskId`**, even when that row reuses an existing live task. Bound the
   lookup to 30 seconds, select the verified result, and stage it before its two-minute expiry:
   `{provider: "t3code" | "codex", machineId, lookupId, threadId}`. Each draft row needs its own
   lookup. Do not consume it through the ordinary live-task `/integrations/{provider}/links` route.
   Once staged, the receipt survives lookup expiry, an offline companion, and normal reconnects.
3. For other providers, prepare identities, letting Kernel verify access and resolve display facts:

   ```json
   {"provider":"asana","sourceId":"<connection UUID>","asanaTaskGid":"123456789"}
   {"provider":"linear","sourceId":"<connection UUID>","issueReference":"ENG-42"}
   {"provider":"github_issue","url":"https://github.com/owner/repo/issues/42"}
   {"provider":"github_pull_request","url":"https://github.com/owner/repo/pull/43"}
   {"provider":"url","url":"https://example.com/notes","label":"Work notes"}
   ```

   Resolve connection IDs through the documented integration/source reads. Asana defaults to
   tracking enabled; use `trackingEnabled:false` for provenance without column updates. Read the
   contract for `syncProjectGid` and other optional fields. Use native associations for supported
   entities; ordinary URL attachments accept safe HTTP(S) URLs, not native thread deep links.
4. Call `POST /bulk-time-drafts/{draftId}/tasks/{taskRef}/links` with `{version, link}` and a stable
   `Idempotency-Key`. This requires `time:write` and `tasks:write`. Stage links incrementally here,
   rather than putting a `links` array in a task creation or patch body. Each response returns the
   complete draft; use its aggregate `version` for the next mutation.

Read the final draft to confirm each intended task has its active `links` (`removedAt: null`).
Remove a staged link through `DELETE .../tasks/{taskRef}/links/{linkId}` with `{version}` and an
`Idempotency-Key`; removal retains its history. Keep existing staged links when editing time.
If identity or access cannot be verified, leave that association unstaged, retain useful source
references in notes, and report the gap instead of substituting a guessed entity.

Return the API's private `reviewUrl`. Signed-in acceptance attaches all active associations with
the task changes and time entries in one transaction; a conflict rolls back the entire acceptance.
`links[].resultId` identifies the created or reused live association afterward. API keys cannot
accept a draft, and discarding it attaches nothing.
