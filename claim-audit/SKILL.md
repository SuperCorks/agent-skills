---
name: claim-audit
description: Check every factual claim in a deliverable before it leaves the agent, such as reports, briefs, decks, client drafts, marketing copy, video scripts, and investigation notes. Verifies each claim against a source opened in this session, re-derives numbers, separates what was seen from what was inferred, keeps corrected wording from coming back, and runs an independent fact-check before the first share of a report, brief, deck, copy, or script. Use before sending, sharing, attaching, or saving anything other people will read, or when asked to fact-check a document; not for plans (use plan-review) or reviewing code (use pre-pr-review), though user-facing text a diff adds is in scope.
---

# Claim Audit

A deliverable that states a guess as a fact costs more than one that is late. The reader acts on it, repeats it to others, or presents it, and the correction comes back weeks later. This audit separates what you saw from what you think before anything leaves the agent.

## When to run it

- A report, brief, deck, client draft, Slack or email reply, marketing copy, or video script is about to be shared, sent, attached, or published.
- A finding is about to be written into a task note, ticket field, or record that other people will rely on.
- A revision of a deliverable is about to go out. Audit the claims that changed and check the locked wording (step 5).
- The user asks to fact-check, verify, or "ground" a document.

Skip it for the agent's own progress updates and for plans (`plan-review` checks those).

## 1. List the claims

Read the deliverable and list every statement a reader could act on or repeat:

- numbers, dates, counts, prices, rates, and comparisons;
- how a system, account, or integration behaves or is configured right now;
- what a product, platform, or vendor can or cannot do;
- what someone said, decided, asked for, or prefers;
- history and causes ("this broke because", "the client already uses");
- consequences the reader will assume: when the deliverable reports a change or a current state, what that change starts or stops for the people and systems affected (an email flow that no longer sends, a page that moved, a sync that now skips records). An omitted consequence the reader would act on is a claim by silence.

List positioning and opinion lines ("the simplest way to", "built for busy teams") separately. They are not facts to verify; the user confirms them.

## 2. Verify each claim against a source opened in this session

Use the source that settles the claim, not the nearest one:

- **Product behavior:** the code on a freshly fetched branch, or the running product. When repo docs and live configuration disagree, live configuration wins.
- **Account and configuration state:** the live account, dashboard, or API. A doc saying "support must enable X" does not show whether X is enabled.
- **Numbers:** re-derive each one. Write down the exact query, filter, date range, and denominator next to it. A number you cannot reproduce is not verified.
- **Vendor capabilities:** the vendor's documentation page, opened and read, for the version or plan in use. A search snippet, a memory, or an old repo note is not a source.
- **What people said or decided:** their own message, transcript, or task record. Quote it; do not paraphrase a decision into something stronger. Facts the user gave you in the request count as sourced from the user: keep them, and flag one only when a source you opened contradicts it.

Memory, earlier summaries, and sub-agent reports are leads, not sources. Re-check what they claim before relying on it.

## 3. Label each claim and act on the label

Use the evidence labels `html-report-builder` uses for its pills:

| Label | Meaning | Action |
| --- | --- | --- |
| `observed` | Seen directly in code, data, a live account, a document page, or a message during this work | Keep |
| `executed` | Confirmed by running a query, command, or test during this work | Keep |
| `inferred` | Reasoned from evidence, not seen directly | Reword as a hypothesis ("likely", "we think, because…"), or move to the to-confirm list |
| `unknown` | Not established | Remove it, or move it to the to-confirm list with what would settle it |

A reachable source turns `inferred` into `observed` or `executed`: check it instead of hedging. Never state an `inferred` or `unknown` claim as fact. Fix the deliverable itself: a caveat in your message to the user does not correct a claim that still stands in the text that goes out.

## 4. Answer before asking

For every question the deliverable asks its reader, search the sources first, following the [context sweep](../requirements-interview/references/context-sweep.md) when it is installed: the request and every message it links (whole threads, not single messages), the task record and its notes, call transcripts, and the live account. Remove questions the sources already answer, and use the answer instead.

## 5. Keep corrected wording from coming back

When the user corrects the wording of a deliverable, record the correction in `locked-wording.md` in the deliverable's notes folder (see Output), as the old wording, the new wording, and the date. For a narrated script, keep it in its own file, never as narration lines. Before every later version goes out, check it against `locked-wording.md`, including versions written in another thread.

## 6. Independent check before a first share

Run an independent check before the first share of a report, brief, deck, marketing copy, or video script, and for client drafts that state numbers. The first share is the first time it goes to anyone other than the user: a task attachment, a shared or public link, a shared Doc, a sent message, or a publish. Handing a draft back to the user is not a share. Skip it for task work summaries, PR bot replies, and short drafts without numbers. For a deliverable the user will send or publish themselves (copy they paste, a draft they send), run it before handing over the version meant to go out.

Give a fresh sub-agent on the thread's model only the deliverable and a list of the sources (paths, URLs, and the exact queries behind each number), without your labels, actions, or this conversation. Ask it to list the claims it cannot confirm from those sources. Resolve each one before sharing: fix the claim, add the missing source, or reword it. Then add a line to the ledger, `Independent check: <date>, <open items or none>`, so a later thread can see it ran.

## Output

Keep a claims ledger (`claims.md`) in the deliverable's notes folder (see below), never inside a client copy:

| Claim | Label | Source (path, URL, query, or quote) | Action |
| --- | --- | --- | --- |

**Notes folder.** `claims.md` and `locked-wording.md` live together, where a later thread will look for them: beside the deliverable's working files when those are yours (a report folder, a video project outside a client repository), otherwise in `~/.claim-audit/<project>/<deliverable>/`. That covers deliverables inside a client repository and those without a folder (a Slack reply, an email, a task note). Never put them in a client repository's tracked files or a shared task record.

Report to the user, in a line or two, how many claims you checked, what you changed, and anything left on the to-confirm list. Put the to-confirm list below a draft, outside the text to be sent.

## Halt conditions

- Do not share, send, or attach while a claim the deliverable depends on is `unknown` and its source is reachable. Check it first.
- Do not make a client deliverable stronger than the internal evidence. If your own notes describe a failing path, the client message cannot say "everything checked".
- Preparing or auditing a draft is not permission to send it.
