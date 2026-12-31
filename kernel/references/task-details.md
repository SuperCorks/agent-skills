## Task attachments, metadata, and follow-ups

Resolve the destination task with the [association procedure](associations.md) before any of these writes.

**`task_attachments`** covers files you produced or used for the task, such as reports, plans,
screenshots, exports, and designs, and links to its working material, such as specifications,
documents, dashboards, and designs (`POST /tasks/{taskId}/link-attachments` with `{url, label}`).
Add a web address to a task as a link attachment with a descriptive `label`, not in its
description. This matters most for the results of work done after the task started, such as a page
you created, a document you wrote, a deployed preview, or the source of a finding.
For HTML reports, follow the [publishing guidance](publishing.md) before uploading the file or a new version so the title and description are available in link previews.
For videos, send the `title` and `description` described there with every upload, whether or not a link is planned.
List the task's attachments and links first. Revise a file you already attached by uploading a new
version, never a second attachment, and skip a link the task already has. Never attach credentials,
secrets, `.env` files, or raw private data the user did not ask to keep. Pull requests use
`github_prs`, not links. Publishing a public link, removing an attachment or link, and deleting or
restoring a version require a direct request under every preset.

**`task_metadata`** covers the task's `title`, its description (`notes`), and its `tagIds`, through
`PATCH /tasks/{taskId}` with the current `version`. Apply it when the work shows the record is
wrong or stale: a title that no longer describes the work, a description missing the agreed scope,
decisions, or acceptance criteria, or an existing tag that clearly applies. The description holds
what someone needs before starting: context, scope, constraints, and acceptance criteria. Results
of the work belong elsewhere: links to new pages or findings as link attachments, files as
attachments, and progress or outcomes in work notes. Read the task first and
keep what the user wrote: revise or append the relevant part of the description rather than
replacing it, and never move a summary or progress log into it (that is a work note). Use only
existing tags; creating a tag needs a direct request. Dates, priority, Duration, project or
organization, billable, dependencies, and lifecycle are outside this preset; change them only on a
direct request, and never re-estimate a Duration the user set.

**`follow_up_tasks`** covers concrete, actionable work you discover outside the current assignment,
such as a bug spotted elsewhere or a deferred part of the scope. Do not create one for work you will
finish in this assignment, for a vague idea, or for something the user already declined. Search the
existing tasks first and skip one that already covers it. Create it with `POST /tasks` in `backlog`,
in the current task's organization and project, with a title and `notes` explaining what was found,
why it matters, and a link to the originating task. Do not set dates, priority, Duration,
dependencies, or tags. List each created task's link in your reply and in the work summary.
