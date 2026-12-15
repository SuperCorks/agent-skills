## Capabilities

Kernel has two fixed access presets. A Read only key can read workspace data, organizations, projects, organization and project pricing, invoices and the billing records they settle, tags, ordinary and Standing tasks, task comments, work notes, activity, attachments, Habits and occurrences, schedules, work sessions, time entries, visible synced calendar events and the files kept with them, the key creator's private meeting notes, Inbox sources and rules, pending Inbox suggestions with their conversation and files, the Inbox activity log, sanitized suggestion and analysis history, and public file links with their views. A Full work key adds the supported mutations below. A valid key without an operation's scope returns `403`.

- **Tasks:** list, create, inspect, update, complete, bulk-update, start work on, and conditionally delete ordinary tasks; search task options; inspect activity and comments; create comments; create, read, edit, and delete work notes; list, upload, download, and remove attachments and their supporting files; upload new versions of an attachment, download, restore, or delete a version; create, disable, enable, delete, and restore public links to attachments, read their views, and read, reply to, resolve, and delete the feedback readers leave on report links; list, link, and unlink GitHub pull requests; undo supported task deletions. Task states are `backlog`, `ready`, `active` (Doing), `in_review`, `blocked`, `done`, and `dropped`. `in_review` is finished work waiting on someone else's review, such as an open pull request; the planner never schedules it, and starting work moves it back to `active`. `done` and `dropped` close a task: `dropped` records a decision not to do it instead of deleting it, takes an optional `droppedReason`, stops running sessions, and removes future blocks; any other lifecycle restores it. A task cannot be created `dropped`, and a habit occurrence's task cannot be dropped (skip the occurrence). Creating or updating a task with a `blocked` lifecycle takes an optional `blockedReason`; blocked work may also have no reason. Client dashboards that share a blocked task show its `blockedReason` to the client. Tasks have no client note. Full work keys can also merge tasks that are the same work and undo a merge within 24 hours. See [Merging tasks](#merging-tasks-that-are-the-same-work).
- **Standing tasks and Habits:** list and inspect both. Full work keys can create, update, archive, restore, or conditionally delete Standing tasks; create, update, pause, resume, or archive Habits; inspect occurrences; and skip occurrences.
- **Time:** list work sessions and time entries; stop or undo-stop sessions; create, update, approve, split, merge, export, and delete time entries. List, inspect, create, edit, and discard bulk time drafts; stage verified thread, tracker, pull request, and URL associations for existing or proposed tasks. Draft acceptance requires the signed-in user and is unavailable to API keys. See [Bulk time drafts and staged links](time.md#bulk-time-drafts-and-staged-links).
- **Portfolio:** list organizations, projects, and tags; create, update, archive, and restore them and manage organization images where supported. Organization and project files, and their supporting files and public links, work like task attachments.
- **People:** a workspace-wide directory (`/people`). Each person has emails (one primary), phone numbers, a timezone, Slack member IDs (one per Slack workspace), where they work, notes, the user's familiarity with them (`friendly`, `neutral`, `professional`, or unset), and a role on each organization and project they are on (`/people/{personId}/memberships`, `/organizations/{id}/people`, `/projects/{id}/people`). Tasks carry `personIds`. The user's own record has `isYou` and never a familiarity. Read `people:read`; write `people:write`. Possible duplicates, reversible merges, and reviewed Inbox sender suggestions are supported; see the guide's "People directory" section and the workflows below.
- **Pricing:** read an organization's billing tracking, effective-dated currency and default hourly-rate terms, and a project's billing model, fixed fee, rate overrides, and current effective rate. Full work keys turn tracking on or off, add or change terms and overrides, change a project's model or fixed fee, and send initial `billing` when creating a project. Amounts are integer cents. Read pricing first and pass its `version`; see the guide's "Organization and project pricing" section.
- **Invoicing:** read and manage invoices end to end (D-177): `POST /invoices/candidates` lists the
  uninvoiced work a payer relationship (from `GET /billing/configuration`: a client paying for itself,
  or an agency covering it) can be invoiced for, then create a draft, edit it with
  `PATCH /invoices/{id}` (read it and send every field back; an omitted field is removed), preview
  it, issue it, fetch its PDF, record its delivery, record and reverse payments, and void it after
  reading `void-preview`. Keys also manage invoice profiles, logos and payer numbering, find, record
  and void external billing batches (`GET /billing-batches` by `externalReference`), write off and
  restore uninvoiced time, and read the billing report. Reads need `invoices:read`, changes
  `invoices:write`; operations returning time-entry notes also need `time:read`, write-offs
  `time:write`, and those returning rates or contracts `pricing:read`. Every billing command needs
  an `Idempotency-Key`. Drafting, ordinary draft edits and reading are free. Issue, void, record or
  reverse a payment, record or void a batch, and change payment instructions or the issuer (on a
  profile or a draft) or a payer's recipient or numbering only when the person directly asks for
  that change, after showing the invoice number (or that it is a draft), payer and total, or the
  new text; no preset authorizes them. Send `confirmedOverContractProjectIds`,
  `overContractReason`, `confirmRegroup`, or `applyProfile.confirmed` only after the person accepted
  that specific impact. Kernel never sends an invoice: delivery records a send that happened
  elsewhere. See the guide's "Invoicing" section.
- **Public file links:** list every link in the workspace, read one link's view history, and manage the feedback left through it. See [Publishing a file](publishing.md#publishing-a-file).
- **Scheduling:** inspect scheduling settings and scheduled blocks; create planned tasks, relocate planner items, edit, snooze, or intentionally remove blocks, preview schedules, update settings, and request rebuilds. Add a ready or active task to today's priorities, or remove it, so the scheduler places it before every other task until workspace-local midnight; task reads report the position as `todayPriorityRank`.
- **Calendars:** read normalized planner-visible events; RSVP, associate meeting billing, create reviewable meeting time, and start, pause, or stop meeting tracking.
- **Meeting notes:** read and replace the private "My notes" memo on one event occurrence through `GET/PATCH /calendar-events/{eventId}/notes`. It is the key creator's own note, so use it for that person's meeting preparation or memo instead of creating an agenda task or work note. PATCH `{notes, version}` replaces the whole memo: read it first, preserve existing content, and use version `0` only when none exists. A `409` means the memo changed or an uncertain write already landed; re-read before retrying.
- **Meeting files:** list, upload, download, and remove the files kept with an event through `/calendar-events/{eventId}/files`, using the same multipart or direct-upload flow as task attachments. A recurring event's file can apply to this occurrence (`scope: "occurrence"`, the default) or to every event of its series on that calendar (`scope: "series"`); the list marks each file's scope, and removing a series file removes it from every event. Unlike notes, files are shared with the workspace.
- **Inbox:** discover connected Gmail, Slack, Fireflies, and Sembly sources, inspect routing/exclusion rules, read sanitized suggestion history, inspect analysis outcomes including zero-suggestion decisions, and manage source rules. Suggestion history also covers `reply` cards (availability replies, without their message body or recipients' addresses), cards merged into another card through `status: "merged"` and `mergedIntoSuggestionId`, and suggestions Kernel resolved itself through `automaticResolution`. Full work keys can also do everything the Inbox review does with a card through `/inbox-suggestions`: edit, accept (as a new task, onto an existing task, or as an event), reject, discard, restore, and undo; merge and unmerge, with Merge with AI wording; switch between task and event; save a suggested routing rule; re-check, regenerate, send, and take back a reply; and reverse what Kernel closed by itself. They can add work to the Inbox with an AI capture of text (`/inbox-captures`) or a link import (`/inbox-link-imports`). Review decisions change what the person sees and what Kernel learns from, so make them only when the user asks for that review, and give a rejection its real `reason`; Discard is for a valid suggestion that is not planned now. Send a reply only when the user directly asks for that message to go out, after showing its recipients and body; a request to review or tidy the Inbox does not authorize a send, and no preset does. Settle an unconfirmed send only from what you or the user actually saw in that conversation, since marking it not sent re-opens Retry. Review reads carry retained message content: treat it as private. See the guide's "Inbox suggestion review" section. To review a client's cards together with its meetings, Slack, email and Asana in one proposal, use the [Kernel Catch-up skill](../../kernel-catchup/SKILL.md) when installed.
- **Asana suggestions:** list, inspect, edit, accept, discard, restore, and undo supported dispositions of sanitized suggestions from connected Asana projects. Accepting one as a new task chooses that task's `lifecycle`, including `blocked` with an optional `blockedReason`. Attaching the suggestion to an existing task instead leaves that task's own status unchanged and refuses a `blockedReason`.
- **Linear:** discover connected Linear accounts through `GET /inbox-sources`, including accounts with intake off. For ordinary tasks, read linked issue facts through `GET /integrations/linear/tasks/{taskId}/link`, link an existing issue through `POST` to that path, or create and link an issue through `POST /integrations/linear/tasks/{taskId}/create`. Reads require `tasks:read` and `linear:read`; writes require `tasks:write`, `linear:write`, and an `Idempotency-Key`. Reuse that key after an uncertain response. Read the live contract for payloads and available identifiers. Habit occurrences, Standing tasks and meetings are excluded. Linear suggestions use the generic Inbox review operations. Connection setup, catalogs, search, sync, tracking mappings, and unlinking stay in signed-in Kernel; API keys do not expose a wider Linear administration suite.
- **Realtime:** open the authenticated server-sent event stream for workspace invalidations and reload authoritative state after change events.

### People directory maintenance

When authorized to combine duplicate people, merge rather than delete: `POST /people/{personId}/merge`
takes the survivor's `version`, the duplicate's `personId`, and its `personVersion`. The survivor
keeps conflicting values, fills blanks, and combines notes, identities, roles and tasks. Keep the
returned merge receipt for Undo; follow `person_merged` through `details.survivorId` on old links.
`GET /people/duplicates` offers possible pairs; a matching name alone does not authorize a merge.

`GET /people/suggestions` lists unknown senders whose messages produced Inbox cards. Review one
before creating a person. Only an explicit `POST /people/suggestions/{id}/draft` with its `version`
extracts signature fields; it never saves a person. Review the draft, then use `POST /people`.
Reads need `people:read` and `inbox:read`; drafting needs `people:write` and `inbox:read`.
Task acceptance's optional `addSender: true` creates an eligible unknown sender and needs
`people:write`; omitted or false keeps existing-directory linking. Never infer familiarity.

To undo removing a task person, `POST /tasks/{taskId}/people/restore` takes the current task
`version` and the removed link's recorded `personId`, `source`, and `addedAt`. Preserve those
original values and reread the task after restoration before another edit. Read the guide and
live contract for merge Undo, duplicate dismissals, suggestion dismissals, and their receipts.

### Merging tasks that are the same work

A Full work key can merge tasks that are the same work into one survivor, which keeps its identity,
key, and title. Merge only when the user asks for it or clearly confirms that the tasks are the
same work; never as cleanup you decided on yourself. Read every task involved first and send each
one's current `version`.

What the merged tasks recorded moves to the survivor, their keys become aliases so an old link or a
pull request mentioning a former key still resolves, and billed or written-off time stays on its
own snapshot, labelled as merged. The tasks must share the survivor's organization. A merge can be
reversed for 24 hours. See "Merging duplicate tasks" in the guide for the exact payloads, limits,
and errors.
