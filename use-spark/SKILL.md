---
name: use-spark
description: >-
  Use the spark CLI to access the user's Spark email data - list emails,
  search by topic, read threads, check calendar events, find availability,
  look up contacts, and view team info. Use when the user asks about their
  emails, calendar, contacts, meetings, or scheduling, or shares a Spark link
  (readdle-spark://, readdlespark://, or https://sparkmailapp.com/dpl/...).
metadata:
  version: 1.4.4
  requires:
    bins:
      - spark
---

# Using spark

`spark` is a CLI for the Spark email client. Use it to query the user's mailbox, calendar, contacts, meetings, and team data.

## Running spark

```bash
spark <command> [options]
```

**Environment:** `spark` is a thin client that talks over IPC to the user's running Spark Desktop app - it does not ship its own mailbox, network stack, or credentials. Run it directly on the user's computer against the live Spark Desktop process. Do not try to execute it inside a sandbox, container, CI runner, or any environment isolated from the user's desktop session - it will fail to connect. If Spark Desktop is not running, ask the user to launch it instead of retrying.

<!-- local-addition:start - keep this section when refreshing the skill -->
## Opening Spark links

When the user shares a Spark link, read it with `spark thread`. It accepts all of these forms:

- `readdle-spark://bl=<token>`
- `readdlespark://bl=<token>`
- `https://sparkmailapp.com/dpl/bl?token=<token>`

Pass the URL exactly as given, in quotes. Do not URL-decode it or strip the `%0D%0A` / `%3D` sequences in the token; the CLI handles them.

```bash
spark thread "readdle-spark://bl=QTpzaW1vbkBob3B0ZWNoLmNh...%0D%0A...%3D%3D"
```

If the link points to a meeting, or the user wants the transcript, use `spark meeting "<url>"` instead. If the user wants the message shown in the Spark app itself, run `open "<url>"`.
<!-- local-addition:end -->

**JSON output:** add `--json` to any command to get its result as JSON instead of text - the same data, with full (untruncated) values, snake_case keys, and ISO 8601 dates. A failure prints `{"error": {"message": "…"}}` on stdout and exits non-zero. Prefer the default text when you only need to read the result; use `--json` when you need to process it (e.g. `spark emails --json | jq '.emails[].id'`). Fields are only ever added, never renamed or removed.

## Commands

| Command | Description |
|---------|-------------|
| `accounts` | List accounts, calendars, teams, shared inboxes, and access levels |
| `folders` | List folders/labels with message counts |
| `emails` | List emails with filters and pagination |
| `search` | Hybrid keyword + semantic search with full bodies |
| `thread` | Read full thread - headers, bodies, attachments |
| `attachment` | Read a single email attachment by its ID (auto-downloads) |
| `draft` | Create, edit, send, schedule, or delete email drafts (new, reply, forward, from template), or list account signatures or the drafting context (Spark Profile and Custom Instructions) |
| `templates` | List saved message templates (personal and team) |
| `template` | Show a single template by ID or name with its placeholders |
| `comment` | Post a team comment on a thread |
| `events` | List calendar events for a time range |
| `event` | Create, update, delete, or RSVP to a calendar event, including managing attendees / invitations |
| `availability` | Find free time slots, optionally with attendees |
| `contacts` | Search contacts by name or email, or list the most-used ones |
| `contact` | Show one contact's details and settings |
| `team` | Show team info, members, shared inboxes, assignments |
| `meetings` | List meeting transcripts |
| `meeting` | Read a single meeting transcript |
| `action` | Perform actions on emails (archive, pin, snooze, assign, etc.) |
| `contact-action` | Perform actions on contacts (block, accept, categorize, etc.) |
| `history` | Review what `spark` has done and how each command ended, and undo an entry |

## Workflow references

Read the relevant references before using a command. Check [access levels](references/mail.md#accounts) for the specific account or shared inbox.

- [Mail](references/mail.md) for accounts, folders, email lists, search and filters.
- [Threads and attachments](references/threads.md) for full conversations, Reply-To headers and downloads.
- [Drafts](references/drafts.md) for drafting context, signatures, replies, editing, sharing and deletion.
- [Delivery](references/delivery.md) for sending, scheduling, cancelling schedules, reminders and the undo window. For queued mail, check [history](references/actions.md#history).
- [Collaboration](references/collaboration.md) for templates, placeholders and team comments.
- [Calendar](references/calendar.md) for events, invitations, RSVP and availability.
- [Directory and meetings](references/directory.md) for contacts, teams, notes and transcripts.
- [Actions and history](references/actions.md) for message and contact actions, assignments, history and undo.
- [Smart categories and workflows](references/workflows.md) for classification and multi-command examples.

## Keeping this skill up to date

The CLI and this skill share a single version (`metadata.version` in the front-matter above). New features in newer Spark Desktop releases ship with an updated embedded skill. Backward compatibility is guaranteed within a major version, so the commands and flags documented here keep working - but newly added features won't appear in this file until it is reinstalled.

Check for an update when - and only when - you hit one of these signals:

- The user asks about a Spark feature, command, or flag that isn't documented here.
- A `spark` command fails with an "unknown command" or "unknown option" error you didn't expect.
- The user explicitly says they upgraded Spark or that the skill is out of date.

In those cases:

```bash
spark --version
```

If the CLI is newer than `metadata.version`, consult `spark skill` for the current command syntax before answering. Its output is a single file. Redirecting it into this entry file would remove the local link guidance and disconnect the references. For a permanent update, follow [the catalog refresh procedure](UPSTREAM.md).

Do not check on every session or before every command - this skill is the source of truth unless one of the signals above tells you otherwise.

## Tips

- Always quote multi-word arguments: `spark search "project update"`
- Combine filter operators in a single `--filter` string: `--filter "from:alice@co.com is:unread newer_than:7d"`
- Use `folders` to discover exact folder identifiers before passing them to `emails` or `search --in`
- Use `accounts` to discover calendar names before passing them to `events --in`
- The `search` command is best for topic-based queries; `emails` is best for browsing/filtering by metadata
- `thread` returns the full conversation - use it when you need the complete email text, not just metadata
- Use `draft` to compose emails - it supports new drafts, replies, forwards, and editing existing drafts
- Before writing any draft body, run `draft context` and write in line with the Spark Profile and Custom Instructions it shows; the user's own instructions in the conversation take priority
- After creating a draft, always share its `Link:` deep link with the user as a clickable markdown link instead of asking them to open Spark
- `draft --delete <pk>` discards a draft permanently - there is no Trash and no undo, so use it only when the user asked for it; it takes several IDs at once
- Send or schedule a draft with `draft --send <pk> [--date <date>]`; sending waits 60 seconds for the user to undo it, so confirm the outcome with `history` after that, and `emails Outbox` as a second check
- Scheduled and unsent mail is in `emails Outbox`, not in any mail folder - check it before and after scheduling or unscheduling
- Never end a draft body with a sign-off: Spark appends the account's signature itself (`draft signatures` shows it)
- Use `comment` to post team chat messages on threads - it auto-shares the thread if needed
- Use `action` to perform email actions like pin, archive, snooze, move to folder, and more
- Use `contact-action` to manage contacts - block, accept, change category, toggle auto-summary, and more
- Use `history` to check what a command did and how it ended; `history undo <id>` reverts an action, contact action, or new draft
