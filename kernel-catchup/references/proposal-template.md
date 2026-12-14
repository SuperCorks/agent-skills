# Proposal template

Render the proposal from `changes.json` after the validator passes. Write it for someone who has
not read the sources: each line says what changes, where, and why, with its evidence link. Lead
with the counts and anything that limits confidence. Leave out empty sections.

```markdown
**Catch-up: <Organization> since <weekday Mon D>** · <n> sources read, <n> partial, <n> failed, <n> not applicable
<n> new tasks · <n> updates · <n> lifecycle moves · <n> track edits · <n> cards · <n> page edits · <n> drafts

Failed sources: Gmail (<error>: email not read). <What that could hide.>
→ <The fix, offered as a handoff: "I can open the Google sign-in for <account> for you now" or "open Spark Desktop", then which items get re-shown.>

Sources: [<recap>](link) · [<meeting>](link) · <channels> · <date range>
Reviewed <n> task states and <n> tracks. <Missing reads, unresolved waits or mixed tracks left unchanged.>

### Where the recap and the call differ
- <Recap says X; at mm:ss the call says Y.>

### New tasks
- **N1** <Title> (<lifecycle>; <target if the user named one>) — <why>, from [source](link).
  Accepts card S2.

### Task updates
- **U1** [KEY-12](https://app.krnl.work/t/KEY-12): <what gets added: comment, notes, work note, link>.

### Lifecycle moves
- **L1** [KEY-12](https://app.krnl.work/t/KEY-12): In review → Ready. <Who answered what, link.>

### Tracks
- **T1** [Order emails](https://app.krnl.work/tasks?track=<trackId>) gains N1 after KEY-12
  and before KEY-15. [QA scope](link) requires N1 deployed before KEY-15. Keep the inherited
  build requirement from KEY-12 to KEY-15. Depends on S2 creating N1.
  KEY-12 and N1 can start together if L1 is approved. Otherwise KEY-12 stays in review.

### Inbox cards
Accept: **S2** "<card title>" as N1 (card's draft: due <date or none>, priority <P or none>,
Duration <n min or Kernel's estimate>; written as drafted unless you name a change).
Attach: **S3** "<card title>" → [KEY-9](…) (comment: "<your summary>").
Merge: **S1** "<a>" + "<b>".
Discard: **S4** "<title>" — valid, not planned now.
Reject: **S5** "<title>" — `already_done`: <evidence>.
Left pending: **S6** event "<title>", <when>, guests <every name and email>, <recurrence, conference, visibility, guest permissions when set>. Google sends every guest this description: "<exact description, or (none)>". To send the invites, reply "accept S6 with <the guests>".
Left pending: **S8** change to "<meeting>" (<when it is now>, guests <names>, <your event | someone else's invite>): <move to <time> | put on hold | cancel it>. Accepting <deletes the meeting from the calendar | moves it | marks it tentative | only records the change, since the invite is someone else's>; nobody is notified. To apply it, reply "accept S8, <cancel | move | hold> it".
Left pending: **S9** Linear "<issue>" — accepting can post the Kernel task link on the issue. To accept anyway, reply "accept S9, the backlink is fine".
**S7** reply draft to <recipient> ([open in Kernel](link)) — not sent.

### Organization page and people
- **O1** Dates: <exact change>. **O3** Meeting note on <event>: <links>.
- **O2** People: add <name> (<email>) as <role> on <organization or project>, from [source](link).
  Or: <name>'s role on <page> becomes <role>; <name> left <page> on <date>; <name>'s <field>
  becomes <value>. One line per person.

### Drafts for you to send
- **D1** Slack, thread reply in [#channel thread](permalink), to <name>:
  > <body in the user's voice>

### Other people's actions (no task)
- **X1** <Person>: <action>, from [source](link).

### Questions
1. <Only what the sources cannot answer, with a recommendation.>

Reply `all`, `all except S4`, per-item changes, or comments on any item.
```

Rules:

- Every failed source says what fixes it and offers to hand that step to the user (a sign-in,
  opening an app, a missing key scope). Asking the user to paste the data instead is the last
  resort, not the first offer.
- Every item keeps its ID across re-shows so the user's references stay valid.
- Name people by name and tasks by key. Never paste private message text; summarize it.
- Show each draft's full body and destination, and say whether it goes in a thread or as a new
  message. If the link is missing, name the exact place and say the link is missing.
- State the default action for every card, including cards left pending and why.
- Say what Kernel will do on its own after an accept: equivalent pending cards resolve as
  duplicates; tasks linked to Asana or Linear sync their lifecycle out.
- Repeat each validator warning on its item's line: a move out of Active stops the running timer,
  a lifecycle move that syncs to Asana or Linear, a Linear backlink.
- A "Mark done?" attach is listed under Lifecycle moves as well as under its card.
- For each changed track show the old and proposed membership or order where it changes,
  which arrows change and why, and what can proceed together or must wait. Identify the
  proposed name for a new track. Use keys or N IDs in place of raw UUIDs. Show any decisions
  the item relies on, including the destination of a move.
- An accept and the new task it creates are one item for approval: "all except N1" also leaves
  out its card, and the re-show says so.
- With nothing to change, keep the coverage line, sources read and any questions.

## Example run

A short example for an invented client

> **Catch-up: Northwind since Mon Nov 30** · 4 sources read, 1 failed (Gmail: sign-in declined), 2 not applicable
>
> Reviewed 8 task states and 2 tracks. Email decisions remain unverified.
>
> **New tasks.** N1 *Rebuild the order confirmation emails* — accepts card S2, from the Dec 7 call at 25:17.
> **Updates.** U1 [NW-41](https://app.krnl.work/t/NW-41) gets Dana's decision on columns from the [Dec 3 thread](https://example.slack.com/archives/C0/p1).
> **Lifecycle.** L1 moves NW-41 from In review to Ready. Dana answered the last question.
> **Tracks.** T1 adds N1 to Order emails. N1 and NW-41 can run in parallel. NW-52 needs N1 deployed and NW-41 built before QA (Dec 7 call at 26:10). T1 depends on S2 creating N1.
> **Cards.** S2 accept as N1 · S3 attach to NW-38 · S4 reject `already_done` (release verified Dec 4) · S5 event card "Design review", guests dana@…, left pending.
> **Drafts.** D1 reply to Dana in [#northwind thread](https://example.slack.com/archives/C0/p1) confirming the columns.
>
> Reply `all`, `all except S4`, or comment on any item.
