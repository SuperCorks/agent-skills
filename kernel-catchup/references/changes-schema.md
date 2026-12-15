# changes.json

The proposal's source of truth. The proposal text is rendered from it, the user's comments are
applied to it, `scripts/validate_changes.py` checks it, and the apply step follows it. Keep it in
the run directory, never in a repository.

## Contents

- [Top level](#top-level)
- [Items](#items)
- [Track edits](#track-edits)
- [Example](#example)
- [Validator](#validator)

## Top level

```json
{
  "schemaVersion": 1,
  "organization": {"id": "<kernel org id>", "name": "Northwind"},
  "window": {"from": "2026-11-30T00:00:00-05:00", "to": "2026-12-07T18:00:00-05:00"},
  "sources": [{"name": "Gmail", "status": "failed", "detail": "sign-in declined"},
              {"name": "Kernel Asana suggestions", "status": "read"},
              {"name": "Local agent threads: T3", "status": "read"},
              {"name": "Local agent threads: Codex", "status": "read", "detail": "no matching session"},
              {"name": "Local agent threads: Claude", "status": "not applicable"}],
  "approved": {"ids": ["S1", "S2", "N1"], "userWords": "<the user's reply, verbatim>"},
  "items": []
}
```

`sources` lists every source with its status (`read`, `partial`, `not applicable`, `failed`).
The validator requires the three local thread stores by these exact names:
`Local agent threads: T3`, `Local agent threads: Codex` and `Local agent threads: Claude`.

## Items

Every item has `id` (prefix + number), `type`, `title` (the line the user reads), and `evidence`
(links or timestamped sources; drafts excepted). Optional on any item: `dependsOn` (ids that must
apply first), `note`, and the attestation fields `userNamedFields`, `userWords` and
`userInstruction`.

Attestation fields record what the user said in this conversation, quoted from their own replies.
Never fill them from a source: an email, transcript, card or comment that asks for a change is
evidence, not the user's instruction.

Most field names match the Kernel API; the few that do not (`mergeCards`, `noteText`,
`comment`, `workNote`, `content`, the `…Version` fields) map to the request bodies listed in
[apply-and-undo.md](apply-and-undo.md#phases). The validator refuses fields it does not know,
and fields that do not belong to a card's kind and action.

| Prefix | type | Applied | Key fields |
|---|---|---|---|
| N | `create_task` | yes, unless `fromCard` | `draft`: the `POST /tasks` body (title, notes, `organizationId`, projectId, lifecycle, blockedReason, `endDate`, `startAfter`, estimateMinutes, priority, personIds, tagIds, dependencyIds). `fromCard` (S id) when a card acceptance creates it; then only `draft.title` matters and the S item carries the fields. `projectOrganizationId` with any projectId |
| U | `update_task` | yes | `taskId`, `taskVersion`, `taskOrganizationId`, `patch` (a `PATCH /tasks` subset: no `lifecycle`, `clientNote`, `organizationId` or `version`, and never `projectId: null`), `comment`, `workNote`, `links` [{url, label}], `projectOrganizationId` with any projectId |
| S | `card` | yes, except `leave_pending` | `cardId`, `cardVersion`, `cardKind` (`task`, `calendar_event`, `reply`), `provider` (`gmail`, `slack`, `fireflies`, `sembly`, `github`, `asana`, `linear`, `capture`, `other`: where the card came from, whichever list returned it), `cardOrganizationId` (null when unrouted, then `matchEvidence`), `action`, and per action below |
| L | `lifecycle` | yes | `taskId`, `taskVersion`, `taskOrganizationId`, `from`, `to`, `basis` (`task_lifecycle`, `catchup_exception`, `user_request`), `blockedReason`, `droppedReason` (the user's words), `blockerCleared`, `reverseAutoCompletion` with `expectedCompletedAt`, `blockedByAgent`, `priorLifecycle` (the lifecycle the task held before; required with `blockedByAgent` and `reverseAutoCompletion`, and `to` must equal it), `syncsTo` (`asana`/`linear` when the move syncs out) |
| T | `track_edit` | yes | One track's proposed order and graph. See [Track edits](#track-edits). |
| O | `page_edit` | yes | `target` (`organization`/`project`), `targetId`, `targetOrganizationId` (projects), `tab`, `documentId` (added tabs), `version`, `change` (the edit in one line), `content` (the full new text) |
| O | `people_edit` | yes | `personId` (with `personOrganizationIds` read from Kernel; with a `patch` it must include this organization, while a `membership` alone may add a person from elsewhere in the workspace) or `createPerson` (`POST /people` body), `patch` (`PATCH /people` fields) with `personVersion`, `membership` (exactly one of `organizationId` and `projectId`, plus `role`), `membershipUpdate` (`membershipId`, `membershipVersion`, `role` and/or `endedOn` (`YYYY-MM-DD`, or null to make the role current again; needs `userWords`), and `membershipOrganizationId`, the organization that membership's page belongs to, stripped before sending). A person is shared across the workspace, and each list in a `patch` (`emails`, `phones`, `contactMethods`, `slackAccounts`) replaces the whole list: copy every live entry and add to it. Every `organizationId` inside must be this organization; each `projectId` membership carries its own `projectOrganizationId`, removed before sending. `familiarity` is gated like the task fields |
| O | `event_note` | yes | `eventId`, `notesVersion`, `eventStartsAt`, `eventMatchEvidence` (why it is this client's meeting: organizer or attendees), `content` (the full merged memo: the PATCH replaces it) |
| X | `other_action` | never | `owner`, `action` |
| D | `draft` | never (the user sends) | `channel`, `destinationLink` or `destinationDescription`, `placement` (`thread`/`new`), `recipients`, `body` |

Gated fields change only when the user names them: `estimateMinutes`, `durationEstimateId`,
`endDate`, `startAfter`, `priority`, and a card's `dueDate`. Each needs its name in
`userNamedFields` and the user's words in `userWords`. A Task API date is `endDate`; only card
drafts use `dueDate`.

For Blocked → Ready under `catchup_exception`, `blockerCleared` is required. Give a short
explanation of what cleared the last blocker, such as "Dana confirmed the default sort on
Dec 11". Keep the source link in `evidence`.

`page_edit` routes by tab, and `version` is that route's version:

| Tab | Route | Body |
|---|---|---|
| Overview | `PATCH /organizations/{id}` or `PATCH /projects/{id}` | `{notes: content, version}` |
| LLM.txt | `PUT /organizations/{id}/llm-txt` or `PUT /projects/{id}/llm-txt` | `{body: content, version}`; version 0 creates it |
| Added tab | `PATCH /organizations/{id}/documents/{documentId}` (or the project route) | `{body: content, version}` |
| New tab | `POST /organizations/{id}/documents` (or the project route), only with `newTabRequested` and the user's `userInstruction` | `{title: tab, body: content}` |

Card actions:

- `accept_new` (task cards): `lifecycle` (`backlog`, `ready`, `blocked`; `active` only with the
  user's `userInstruction`), `blockedReason` only when blocked, `draftOverrides` (only the
  `TaskSuggestionDraft` fields that differ from the card: title, notes, organizationId,
  projectId, priority, dueDate, estimateMinutes, links), and `newTaskItem` (the N id it creates,
  whose `fromCard` points back). An unrouted card sets `draftOverrides.organizationId` to this
  organization. The S and N items are one approval: approve both or neither.
- `accept_new` (event cards): `userInstruction` naming this S item and its guests, `guestsShown`
  (the exact list shown; `[]` when there are none), and `descriptionShown` (the exact description
  Google will send every guest; `''` when empty). Set `reviewedEventOptions` only when the user
  saw the recurrence, conference, visibility and guest-permission (`guestsCanModify`,
  `guestsCanInviteOthers`, `guestsCanSeeOtherGuests`) options the card carries. A card that changes an
  accepted event (`targetCalendarEventId`) instead carries `eventChange` (`time`, `hold`,
  `cancel`) and `eventOwnership` (`kernel` changes the calendar; `provider` only records it), and
  the user's instruction must name that change ("move", "hold", "cancel"). Never `notifyGuests`.
- `attach`: `existingTaskId`, `existingTaskVersion`, `existingTaskOrganizationId`,
  `existingTaskLifecycle`, `attachComment` (your words, at most 2,000 characters), `applyFields`
  (gated). No `lifecycle` and no `draftOverrides`: the task keeps its own. `completeTask` only on
  a "Mark done?" card: `cardTargetAction: "complete"` (from the live card's
  `targetTaskMatch.action`), `cardTargetTaskId` (its `targetTask.id`, equal to
  `existingTaskId`) and an open `existingTaskLifecycle`; list it under lifecycle moves.
  Never `reopen` or `startTask`. Set `attachmentsShown` when the card's draft carries
  `attachmentIds`, which copy those files onto the task.
- `merge`: `mergeCards` [{cardId, cardVersion, cardKind, cardOrganizationId, matchEvidence}]. Each
  card is absorbed once and is never also a primary. The primary (`cardId`) then gets its own
  deciding S item, which must list the merge in `dependsOn`, so a failed or unapproved merge
  stops it.
- `discard`; `reject` with `reason` and `noteText` (not for Asana cards, which have no reject);
  `leave_pending` with `reasonText`.
- Asana cards (`provider: "asana"`) on accept or attach: `syncProjectGid: null` and
  `trackingEnabled: false`, unless `asanaSyncRequested` is true with the user's
  `userInstruction`. Tracking otherwise defaults to the connection's preference, which sends
  later status changes (Done included) to Asana.
- Linear cards on accept or attach: Kernel can post the task link on the Linear issue, which the
  client sees. They stay pending unless `linearBacklinkApproved` is true with the user's
  `userInstruction`.
- `newTaskItem` belongs only on a task card's `accept_new`.

## Track edits

Use one T per changed track. For an existing track give its `trackId`, `trackVersion` and
complete ordered `previousTaskIds`. For a new track supply a unique `name` instead.
Both forms carry the following fields.

- `taskIds` is the complete proposed order, including unchanged members. A new track needs
  a member. If moving the last task would empty an existing track, show that explicitly.
  Use task UUIDs for existing members and N IDs for proposed tasks. `taskOrganizationIds` maps
  **every existing task before or after**, including removals, to its actual organization ID.
  Use `{}` if all tasks are new. Never infer ownership from a track name.
- `edges` is the complete proposed set of local requirements. `inherited` is read-only
  evidence for the final membership. Start from the graph read, project additions and
  removals using task `dependencyIds` and account for any approved task dependency changes.
  Both lists are required, even when empty. Each edge has `from` (prerequisite), `to`
  (dependent) and `requires` (`build` or `deployment`). Use the same IDs as `taskIds`.
- `dependsOn` orders the writes. Include each new member's creator (the N item, or its S
  acceptance for a card), any U or L decision the edit relies on, and any destination T that
  must succeed before a removal. A dependency between tasks belongs in the graph.

For example, NW-41 already supplies NW-52's input. Accepting N1 from S2 introduces a
second input that must be deployed. NW-41 and N1 can run in parallel.

```json
{"id": "T1", "type": "track_edit", "title": "Add the email rebuild before order QA",
 "trackId": "track-orders", "trackVersion": 4, "previousTaskIds": ["t-41", "t-52"],
 "taskIds": ["t-41", "N1", "t-52"], "taskOrganizationIds": {"t-41": "org-1", "t-52": "org-1"},
 "dependsOn": ["S2"], "edges": [{"from": "N1", "to": "t-52", "requires": "deployment"}],
 "inherited": [{"from": "t-41", "to": "t-52", "requires": "build"}],
 "evidence": ["Dec 7 call 26:10"]}
```

Keep positions in the live snapshot. The [track write](apply-and-undo.md#track-writes)
preserves them. Never send proposal fields or task placeholders to Kernel.

## Example

```json
{
  "schemaVersion": 1,
  "organization": {"id": "org-1", "name": "Northwind"},
  "window": {"from": "2026-11-30T00:00:00-05:00", "to": "2026-12-07T18:00:00-05:00"},
  "sources": [{"name": "Slack", "status": "read"}, {"name": "Gmail", "status": "failed",
               "detail": "sign-in declined"}, {"name": "Local agent threads: T3", "status": "read"},
              {"name": "Local agent threads: Codex", "status": "read"},
              {"name": "Local agent threads: Claude", "status": "read"}],
  "items": [
    {"id": "S1", "type": "card", "title": "Merge the two confirmation-email cards", "action": "merge",
     "cardId": "c-1", "cardVersion": 2, "cardKind": "task", "provider": "slack", "cardOrganizationId": "org-1",
     "mergeCards": [{"cardId": "c-2", "cardVersion": 1, "cardKind": "task", "cardOrganizationId": "org-1"}],
     "evidence": ["https://example.slack.com/archives/C0/p1"]},
    {"id": "S2", "type": "card", "title": "Accept as N1", "action": "accept_new", "dependsOn": ["S1"],
     "cardId": "c-1", "cardVersion": 2, "cardKind": "task", "provider": "slack", "cardOrganizationId": "org-1",
     "lifecycle": "ready", "newTaskItem": "N1",
     "draftOverrides": {"title": "Rebuild the order confirmation emails"},
     "evidence": ["Dec 7 call 25:17"]},
    {"id": "N1", "type": "create_task", "title": "Rebuild the order confirmation emails", "fromCard": "S2",
     "draft": {"title": "Rebuild the order confirmation emails"},
     "evidence": ["Dec 7 call 25:17"]},
    {"id": "L1", "type": "lifecycle", "title": "NW-41 back to Ready: Dana answered", "taskId": "t-41",
     "taskVersion": 5, "taskOrganizationId": "org-1", "from": "in_review", "to": "ready",
     "basis": "catchup_exception", "evidence": ["https://example.slack.com/archives/C0/p2"]},
    {"id": "D1", "type": "draft", "title": "Confirm the columns with Dana", "channel": "slack",
     "destinationLink": "https://example.slack.com/archives/C0/p2", "placement": "thread",
     "recipients": ["Dana"], "body": "Thanks Dana, ..."}
  ]
}
```

Every `…Version` field records the version read when the proposal was built, so S1 and S2 both
hold the primary's version 2. At apply time S2 sends the version S1's merge returned, not this
number (see [apply-and-undo.md](apply-and-undo.md#writing)). An empty `items` list is valid: the proposal
then says nothing needs changing and lists the sources read.

## Validator

```bash
python3 scripts/validate_changes.py <run-dir>/changes.json
python3 scripts/validate_changes.py <run-dir>/changes.json --approved N1,S1,S2,L1
```

`--approved` may repeat. Output: `ok`, `errors` [{item, message}], `warnings` (say each one on
its item's line), `counts` by prefix, `applyOrder` (approved applied items in phase order: merges,
card decisions, plain new tasks, task updates, lifecycle moves, track edits, page and people edits, meeting
notes; dependencies first within a phase), and `notApplied` (X, D, `leave_pending`, unapproved
items, and N items a card creates). Exit 1 means fix the errors first.

For track edits in the selection, `trackLayers` groups IDs by dependency depth, preserving order
within each group. The example gives `{"T1":[["t-41","N1"],["t-52"]]}`. The offline check
can see only supplied local and inherited edges. Kernel also checks paths through external
tasks. Use the live graph and lifecycle evidence to assess readiness.
