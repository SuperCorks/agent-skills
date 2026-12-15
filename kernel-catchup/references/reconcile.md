### 4. Reconcile

Merge the rows into one ledger in the run directory. Read sources in full before concluding:

- A meeting's AI summary can invent scope; use the transcript with timestamps.
- A Slack answer often sits in a thread reply, or in an older thread the client returned to.
- A client may answer by email what a task waits on in Slack, or the reverse.

Then decide each item: **U** update to an existing task (notes, comment, work note, link),
**N** new task, **O** organization page or people directory change, **X** someone else's
action (listed, no task), or nothing. Check open tasks first so updates are not proposed as new
tasks, and check tasks done recently so finished work is not reopened by accident.

**People.** Check the organization's people against everyone in the ledger, and propose an **O**
people item for each difference:

- Someone from the client side who is not in the directory (a meeting attendee, email sender,
  Slack member or Asana commenter who works with this client): search the whole workspace first
  (`GET /people?query=`, `GET /people/suggestions`). Someone found elsewhere gets a membership
  here; only someone found nowhere is created, with the membership in the same call.
- Someone who works on one project only: a project membership rather than the organization's.
- A new role, title, email, phone, Slack account or timezone: a patch on the person, or a
  `membershipUpdate` for the role on this organization or project.
- Someone who left the client or a project: a `membershipUpdate` with `endedOn`, which keeps the
  role as history. Only when a source says so plainly, and never by deleting or archiving.
- Notes about how a person works (preferences, who decides what) go in the person's `notes` (added to
  the live notes, which a patch replaces whole), not the organization page.

Every person item names its source. Familiarity changes only when the user names it.

Compare a written recap with the meeting transcript and list where they differ.
