# Apply and undo

Apply only after the user approves, and only the approved items.

## Contents

- [Before the first write](#before-the-first-write)
- [Writing](#writing)
- [Phases](#phases), [track writes](#track-writes) and [accept bodies](#accept-bodies)
- [Undo](#undo)
- [Verification and coverage](#after-the-last-write)

## Before the first write

1. Record the approval in `changes.json` (`approved` ids and the user's words), then run
   `python3 scripts/validate_changes.py <run-dir>/changes.json --approved <ids>` and use its
   `applyOrder`. Stop on any error.
2. Re-read every target: each card (`GET /inbox-suggestions/{id}`; read and decide every card,
   Asana cards included, through this generic route so its `effectiveDraft` matches the accept
   body), task, track and graph, page tab and event note. For tracks compare membership,
   version, edges, positions, inherited and external requirements with the saved snapshot.
   Task changes can alter the graph without changing the track version. Recheck the evidence for
   each lifecycle decision and the resulting sequence under the approved subset.
   If something changed since the proposal (a card accepted elsewhere, a
   task moved, a new comment), show those items again with what changed and get a fresh answer for
   them. Hold dependent items too. Revalidate the remaining selection before writing.
3. Open the journal: `<run-dir>/journal.jsonl`, one JSON line per write.

## Writing

- One Idempotency-Key per API call, not per item: a U item can make a PATCH, a comment and a
  link, and each gets its own key. Mint each key as a UUIDv7 (not `uuidgen`, which makes a
  random UUIDv4) just before its first send, and
  write the journal line with the key **before** sending, so an uncertain response is retried
  with the same key, never a new one. Never reuse a key with a different body.
- Kernel refuses a UUIDv7 key more than 23 hours old (`409 command_expired`, or
  `command_outcome_unknown` past a day). On a rerun, check the live record (the task, comment,
  card or link the call would have made) for any call that old, journal what you find, and send a
  still-missing write with a new key. A `409 command_outcome_unknown` inside the day
  (`details.reason: "attempted"`, from a command that touches a provider) means the same: check
  the live record, then send any missing write under a new key.
- LLM.txt, added-tab (`PATCH …/documents/{documentId}`) and meeting-note writes are not
  replayed: their bodies never enter Kernel's idempotency record, so a retry after a lost response returns `409`. Read the live content and version first;
  if it already holds what you sent, journal it as done.
- Send the version the proposal was built on, then carry forward the `version` each response
  returns. Before a lifecycle move (an L item, or an attach with `completeTask`), also check
  that the live lifecycle is still the item's `from` (or `existingTaskLifecycle`); if not, show it
  again. Before a later write to the same record (an attach, then that task's U or L item),
  read it again: if its version is not the one the previous approved write returned, someone else
  changed it, so show that item again with the change instead of sending it.
- After every card accept or merge, list pending cards again: Kernel resolves equivalent cards as
  duplicates. A card already resolved as a duplicate of the task just accepted counts as done.
- On `409`, another error, or an unexpected response: record it, skip that item and every item
  that `dependsOn` it, and continue with the independent ones. Do not adapt the payload silently
  and do not undo earlier writes.
- On interruption, start a rerun by reading the journal and the live records. Calls with a
  success line are done. Calls with a key and no result are retried with the same key, inside
  the 23-hour limit above.

Journal line (the exact body is kept, because a retry under the same key must send it
unchanged even if the card has moved on since):

```json
{"item": "S2", "op": "POST /inbox-suggestions/c-1/accept", "key": "...", "at": "<ISO>",
 "body": {"version": 3, "lifecycle": "ready", "draft": {"...": "..."}},
 "status": "ok", "ids": {"task": "t-77", "taskKey": "NW-77"}, "version": 1,
 "undo": {"op": "POST /inbox-suggestions/c-1/undo", "until": "while task version is 1"}}
```

## Phases

| Order | Items | Call |
|---|---|---|
| 1 | S merge | `POST /inbox-suggestions/merge` `{primaryId: cardId, primaryVersion: cardVersion, others: [{id: cardId, version: cardVersion}, …]}` from `mergeCards` |
| 2 | S accept, attach | `POST /inbox-suggestions/{id}/accept`; see "Accept bodies" below |
| 2 | S discard, reject | `POST /inbox-suggestions/{id}/discard` `{version}`; `POST /inbox-suggestions/{id}/reject` `{version, reason, note: noteText}`. Asana cards are discarded, never rejected |
| 3 | N without a card | `POST /tasks` with `draft` as the body; leave Duration unset |
| 4 | U | `PATCH /tasks/{id}` `{version: taskVersion, …patch}`; `POST /tasks/{id}/comments` `{body: comment}`; `POST /tasks/{id}/work-notes` `{body: workNote}`; `POST /tasks/{id}/link-attachments` `{url, label}` per link |
| 5 | L | Done: `POST /tasks/{id}/complete` `{version}`. Other moves: `PATCH /tasks/{id}` `{version, lifecycle: to}`, plus `blockedReason` into Blocked or `droppedReason` into Dropped. Reversal: `POST /inbox-task-completions/{taskId}/undo` `{version, expectedCompletedAt}`, with `expectedCompletedAt` the `completedAt` from `GET /inbox-resolutions` |
| 5a | T | After task and lifecycle writes, apply [track writes](#track-writes) in dependency order. |
| 6 | O page | by tab, per the routing table in [changes-schema.md](changes-schema.md): Overview `PATCH /organizations/{id}` `{notes: content, version}`, LLM.txt `PUT …/llm-txt` `{body: content, version}`, an added tab `PATCH …/documents/{documentId}` `{body: content, version}`, a requested new tab `POST …/documents` `{title: tab, body: content}` |
| 6 | O people | `PATCH /people/{personId}` `{version: personVersion, …patch}`; `POST /people` with `createPerson`; `POST /people/{personId}/memberships` with `membership`; `PATCH /person-memberships/{membershipId}` `{version: membershipVersion, role?, endedOn?}` with `membershipUpdate` (ending the person's membership on the organization they work at also clears `worksAt`; the response says so in `worksAtCleared`). Each list in a patch replaces the whole
list on a workspace-wide person, so send the live entries plus the addition. Remove each membership's `projectOrganizationId` first: it is evidence, not part of the body |
| 7 | O meeting note | `PATCH /calendar-events/{eventId}/notes` `{notes: content, version: notesVersion}`, after checking that the live event still starts at `eventStartsAt` with the organizer or attendees in `eventMatchEvidence` |

X and D items are never applied. Drafts stay with the user.

### Track writes

1. Resolve N references throughout `taskIds`, `edges` and `inherited` from the journal's N or S
   result. Recheck actual task IDs, organization, eligibility and dependencies. Hold the edit
   if any member is unresolved or the approved plan no longer fits. Only ordinary, unarchived
   tasks are eligible. Compare existing tracks again immediately before writing. Account only
   for changes from earlier approved writes.
2. For a new track use `POST /task-tracks` with `{name, taskIds}`. Record the returned ID.
   For a changed list use `PUT /task-tracks/{trackId}/items` with `{version, taskIds}`.
   Send the whole approved list. Skip unchanged lists. Keep the previous order and graph
   for undo. Removing a member can remove its edges and position.
3. Read `GET /task-tracks/{trackId}` and its `/graph` again. Check the expected version, order,
   inherited edges and external waits. Compare local edges and positions with the expected
   surviving snapshot. Reconcile unexpected differences with the user. For a local edge
   change only, `PUT /task-tracks/{trackId}/graph` with `{version, edges, positions}` using the
   current matched version, **all** approved local edges and the live positions for retained
   members. Leave new nodes to automatic layout. Never send `inherited`, `external`, `cycle`
   or task `dependencyIds` to this endpoint.
4. Read back both resources. Verify order, local and inherited requirements, preserved
   positions, external waits and an empty `cycle`. A track edit succeeds only after verification.
   On a stale version, `422`, unexpected change or partial success, journal what landed,
   hold dependents and show the outstanding difference. Resume with the saved track ID
   and only the missing calls. Never recreate a track or overwrite a concurrent edit.

### Accept bodies

`AcceptTaskSuggestion` needs `version`, `lifecycle` and a full `draft` even on an attach:

- `draft` is the card's live `effectiveDraft` with the item's `draftOverrides` laid over it.
  Never blank a field to dodge the gate: a missing estimate falls back to a default instead of
  Kernel's estimator.
- New task: the item's `lifecycle` and `blockedReason`.
- Attach: `existingTaskId`, `existingTaskVersion`, `attachComment`, `applyFields`, and
  `completeTask` when approved. Send `lifecycle: "ready"` because the schema requires one; the
  task keeps its own status.
- Asana cards: `syncProjectGid: null` and `trackingEnabled: false` unless the user asked for
  Asana sync.
- Never `reopen`, `startTask` or `addSender`.
- Event cards: `{version, draft}`, with no `lifecycle`; the draft is the live `effectiveDraft`
  unchanged. Add `reviewedEventOptions: true` when the item carries it (a new event with
  recurrence, conference, visibility or guest permissions fails without it).
- Event cards, before sending: the guests and description shown must still match the live card
  (`effectiveDraft.guestEmails` and `effectiveDraft.description`, or `targetCalendarEvent.guests`
  for an update), and so must the change (`targetCalendarEventUpdate`) and `ownership` on an
  event-change card. Any difference goes back to the user first. Never send `notifyGuests`.
- "Mark done?" attaches: the live card's `targetTask.id` must still be `existingTaskId`.

## Undo

Undo only when the user asks. What each write can undo, and until when:

| Write | Undo | Works while |
|---|---|---|
| Card accepted as a new task | `POST /inbox-suggestions/{id}/undo` `{version: <card version after the accept>, disposition: "accepted", artifact: {kind: "task", id, version}}` | the new task's `version` is unchanged (any later edit means deleting the task by hand) |
| Card attached to a task | the same undo | Kernel restores what it can and lists `unrevertedFields` |
| Card accepted as a new event | the same undo with `artifact: {kind: "calendar_event", id, etag}`. Google emails every guest a cancellation, and a cancelled event cannot be recreated: ask first | the event is unchanged |
| Card discarded | `POST /inbox-suggestions/{id}/undo-discard` `{version}` | the card is unchanged |
| Card rejected | `POST /inbox-suggestions/{id}/undo` `{version, disposition: "rejected"}` | the card is unchanged |
| Cards merged | `POST /inbox-suggestions/{primaryId}/unmerge` with `{mergeId, version}` | the primary is still pending and unedited, with no later merge |
| Completion Kernel made | `POST /inbox-task-completions/{taskId}/undo` `{version, expectedCompletedAt}` | the completion is unchanged; see the Kernel guide |
| Track edit | Restore the previous list with a versioned `PUT …/items`, then verify and restore the saved local graph and positions with `PUT …/graph` if needed. Removing a newly created track needs its own explicit request. | Check for intervening edits and new requirements first |
| Membership ended | `PATCH /person-memberships/{membershipId}` `{version, endedOn: null}`, plus `restoreWorksAt: true` when the end cleared `worksAt` | the membership is unchanged since |
| Membership added | `DELETE /person-memberships/{membershipId}?version=` (erases the role) | the membership is unchanged since |
| Task, page or note edit | another versioned edit back to the previous value (kept in the journal) | always, by hand |

Read the current version before any undo. The final report lists the undo handles that still
apply.

## After the last write

Re-read changed tasks, including creations and card completions. Check lifecycle, blocker and
remaining scope against what was approved. Revisit affected downstream tracks and verify what
can start together or still waits. Report mismatches separately from confirmed changes.
Keep an uncertain write in the journal for reconciliation before any retry.

Update `~/.agents/state/kernel-catchup/<org-slug>/coverage.json`, the file the next run's window
starts from. Entries are keyed by source and scope (`slack:<channel id>`, `asana:<project gid>`,
`gmail:<alias>`, `github:<owner/repo>`). A mailbox entry also keeps the addresses and domains
it searched (`terms`); a term added later has no history yet, so the next run searches it from
the fallback window. For each scope this run read in full, set its
`readThrough` to this run's window end. A source that is partial by nature (Sembly, read only
through Kernel cards) counts as read in full for this: it never reads more. Leave failed, partial
and skipped scopes at their old value, so the next run reads them from there; a scope with no value yet gets this run's window
start. Write it only after the
apply finishes, or after the user answers the proposal with nothing to apply; an abandoned run
leaves it untouched.

Approved items that failed or were skipped (a `409`, a re-show the user has not answered) go in
the file's `carryOver` list with their item, evidence, and the path of this run's journal. The
next run reads that journal first and shows again only the calls that never succeeded: a U item
whose comment landed but whose link failed comes back as the link alone. Rewrite `carryOver` on
every run: keep only entries still unapplied that the user has not declined. An entry applied or
declined this run leaves the list, and a declined one is not raised again.

```json
{"organizationId": "org-1", "updatedAt": "<ISO>", "run": "2026-12-07-1800",
 "sources": {"slack:C0NW": {"readThrough": "2026-12-07T18:00:00-05:00"},
             "gmail:work": {"readThrough": "2026-11-30T00:00:00-05:00", "lastError": "sign-in declined",
                            "terms": ["@northwind.example"]}},
 "carryOver": [{"run": "2026-12-07-1800", "item": "U3", "title": "Note Dana's answer on NW-41",
                "reason": "409: task changed", "journal": "2026-12-07-1800/journal.jsonl",
                "evidence": ["https://example.slack.com/archives/C0/p2"]}]}
```
