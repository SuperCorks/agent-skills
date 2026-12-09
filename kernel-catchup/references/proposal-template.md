# Proposal template

Render the proposal from `changes.json` after the validator passes. Write it for someone who has
not read the sources: each line says what changes, where, and why, with its evidence link. Lead
with the counts and anything that limits confidence. Leave out empty sections.

```markdown
**Catch-up: <Organization> since <weekday Mon D>** · <n> sources read, <n> partial, <n> failed, <n> not applicable
<n> new tasks · <n> updates · <n> lifecycle moves · <n> cards · <n> page edits · <n> drafts

Failed sources: Gmail (<error>: email not read). <What that could hide.>
→ <The fix, offered as a handoff: "I can open the Google sign-in for <account> for you now" or "open Spark Desktop", then which items get re-shown.>

Sources: [<recap>](link) · [<meeting>](link) · <channels> · <date range>

### Where the recap and the call differ
- <Recap says X; at mm:ss the call says Y.>

### New tasks
- **N1** <Title> (<lifecycle>; <target if the user named one>) — <why>, from [source](link).
  Accepts card S2.

### Task updates
- **U1** [KEY-12](https://app.krnl.work/t/KEY-12): <what gets added: comment, notes, work note, link>.

### Lifecycle moves
- **L1** [KEY-12](https://app.krnl.work/t/KEY-12): In review → Ready. <Who answered what, link.>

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
- An accept and the new task it creates are one item for approval: "all except N1" also leaves
  out its card, and the re-show says so.
- With nothing to change, show only the first lines, the sources read, and any questions.
