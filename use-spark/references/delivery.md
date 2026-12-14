#### Sending and scheduling

`--send` sends an existing draft (created with `spark draft` or in Spark Desktop) through the owning account's outbound mail pipeline. Same validation as the desktop composer: the draft must live on an account whose access level is **send** (Settings -> AI Agents), have at least one recipient, a non-empty subject, all attachments uploaded, and no unresolved manual template placeholders.

**Sending waits for the user.** So the user can stop it, every `--send` is held for 60 seconds before it runs: the command answers right away with `Queued: …` and nothing has been sent yet. The user can undo it in Spark Desktop during that time. Check the outcome afterwards with `spark history` (see [history](actions.md#history)): `ok` means it went out, `error` that it failed, and `blocked` that the user stopped it. The entry appears once the 60 seconds are over; `spark emails Outbox` is a second check. The other verbs below run at once.

```bash
spark draft --send 1234
```

When it runs, the result reports the original draft ID and the ID of the sent message: `Draft 1234 sent. Sent message ID: 5678.`

Typical flow: `spark draft ...` to compose, review the draft, then `spark draft --send <pk>` to send it. Splitting the two operations means you (or the user) can edit the draft before any external mail is emitted - creating or editing a draft never sends.

**Scheduled send ("Send Later"):** add `--date` to schedule the draft instead of sending it now. The date must be in the future (formats: `yyyy-MM-dd`, `dd/MM/yyyy`, `yyyy-MM-ddTHH:mm`); a past or malformed date is rejected before anything is sent.

```bash
spark draft --send 1234 --date 2026-04-10T09:00
```

Result: `Draft 1234 scheduled to send on 2026-04-10 09:00. Message ID: 5678.` The message moves to the Outbox (`spark emails Outbox`) under that new ID and goes out at that time.

**Manage an already-scheduled message** by its Outbox ID:

- **Reschedule:** `--send` with a new `--date` updates the schedule; the ID stays the same.

```bash
spark draft --send 5678 --date 2026-04-12T15:00
```

- **Send now:** `--send` with no `--date` drops the schedule and sends it immediately.

```bash
spark draft --send 5678
```

- **Unschedule:** `--unschedule` cancels the schedule and returns the message to Drafts, so you can edit it or send it later. It needs only triage access and runs at once.

```bash
spark draft --unschedule 5678
```

Output: `Message 5678 unscheduled - returned to drafts. Find it in the Drafts folder.` Unscheduling creates a fresh draft, so the old ID (5678) no longer resolves - list `emails Drafts` (or `thread` on the conversation) to get the new draft ID before editing or sending it. Run `spark emails Outbox` afterwards to confirm nothing you unscheduled is still queued.

**Follow-up reminder on a draft:** `--change-reminder <pk> --date <date>` sets a reminder on a draft or a scheduled message; if nobody has replied by then, the thread comes back to the user's Inbox. The reminder stays with the message when it is sent. `--clear-reminder <pk>` removes it.

```bash
spark draft --change-reminder 1234 --date 2026-04-15
spark draft --clear-reminder 1234
```

**Several messages at once:** `--send`, `--unschedule`, `--change-reminder` and `--clear-reminder` each take several IDs (`--send 1234 2345`), with one verb per command. If any ID fails, the command exits non-zero; the first line names the failed IDs, and the rest of the output shows which ones went through. Act on what the output says, not on the command alone.
