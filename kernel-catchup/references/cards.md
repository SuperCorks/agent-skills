### 5. Card decisions

List pending cards with `GET /inbox-suggestions`: one response, no filter, no paging, Asana cards
included. Whether Asana is connected comes from `GET /integrations/asana/connections`
(`GET /inbox-sources` never lists Asana). When it is, also page the Asana suggestion list to mark which cards came
from Asana: nothing on the generic card says so. Keep task cards whose `effectiveDraft.organizationId` is this organization. Event and
reply cards carry no organization; keep them, and **unrouted** task cards, only on a positive
match to step 2: a sender email or domain, a person in the directory, a channel ID, a guest. Put
that evidence on the card's line. Flag ambiguous cards; do not decide them.
[references/sources.md](sources.md#kernel) has the fields to match on.

Read each kept card (`GET /inbox-suggestions/{id}`) before deciding. Each card gets one **S**
item:

| Card | Default |
|---|---|
| Task card matching an **N** item | Accept it **as** that task instead of `POST /tasks`. Put what the proposal changes (title, notes, project) in `draftOverrides` and the lifecycle and `blockedReason` on the item, so no follow-up edit is needed and Undo stays clean. The N item points at the card, and the two are approved together. |
| Task card matching an existing task | Attach: `existingTaskId` + `existingTaskVersion`, and an `attachComment` that summarizes in your words. `applyFields` includes `estimateMinutes`, `dueDate` or `priority` only when the user named them. Never set `reopen`. Say when the card's attachments will be copied onto the task. |
| Several pending task cards about one piece of work | Merge them, then decide the result. |
| Valid work not planned now | Discard. |
| Wrong, done, someone else's, a duplicate, noise | Reject with the real `reason` (`already_done`, `not_mine`, `duplicate`, `no_longer_needed`, `not_actionable`, `noise`, `other`) and a short note. Kernel learns from it. |
| "Mark done?" card (`targetTaskMatch.action: "complete"`) | Propose as a Done move under `task_lifecycle`, listed with the lifecycle moves: attach to the card's own `targetTask` with `completeTask: true` once that task's full scope is verified done. |
| Calendar-event card | **Leave pending.** List it with every guest (`effectiveDraft.guestEmails`, or `targetCalendarEvent.guests` for an update) and its recurrence, conference, visibility and guest-permission options. Accept only when the user names that card and its guests in their reply. |
| Event-change card (`targetCalendarEventId` set) | **Leave pending.** It moves, holds or cancels a meeting already on the calendar. Show the meeting as it stands, the change (`eventChange`: `time`, `hold` or `cancel`) and its effect. Accept only when the user names the card and that change. |
| Reply card | **Never send.** List it as a draft with its Kernel link and recipients. |
| Asana card | As a task card, with `syncProjectGid: null` and `trackingEnabled: false` unless the user asked for Asana sync. Discard instead of reject: Asana cards have no reject. |
| Linear card | **Leave pending** unless the user approves it by name: accepting or attaching can post the Kernel task link on the Linear issue, which the client's team sees. |
| Card marked likely for someone else (`ownershipReview`) | Reject as `not_mine`, or keep pending if it is the user's. |
| Unclear | Leave pending and say why. |

Choose the initial lifecycle on the creating N or S item. Use `backlog` for deferred work,
`ready` for planned work, or `blocked` with a concrete external `blockedReason`.
`active` requires the user's own instruction.

Cards Kernel resolved by itself in the window (`GET /inbox-resolutions`) are listed for
information. Offering to reverse one is a lifecycle item under the catch-up exception.
