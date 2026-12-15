### 6. Audit task lifecycles and tracks

Do this on **every run**, even with no new messages or cards. The source window limits the
search for news. Review the current work across the organization using
[the Kernel inventory](sources.md#kernel) and the proposed task and card decisions.

**Lifecycle.** For every open task (including tasks outside tracks), recent closure and affected
track member, compare the live state and full scope with the latest evidence. Who has the next
action? What still has to happen? Check again downstream when a prerequisite changes.
Record the result in the ledger as unchanged, an **L** move with evidence or an unresolved
question. When evidence is missing or conflicts, say what would settle it and keep the state.

- Compare Backlog and Ready with actual commitments. Distinguish deferred work from work
  someone can pick up now. Flag mismatches without offering transitions Kernel reserves for
  a direct request.
- Only mark Done when the entire task is satisfied, including any required rollout or sign-off.
  A merged PR can leave work outstanding. Count a `completeTask` card once, under its S ID.
- Check Blocked tasks against replies across sources. Name any remaining wait. If it cleared,
  use the Kernel skill's return rule or catch-up exception. Reserve Blocked for an actual
  external stop. A later place in the graph alone says nothing about lifecycle.
- Check Active and In review against activity, PR status and feedback. If the next step is
  the user's again, consider Ready under the catch-up exception. Finding an open PR alone
  does not satisfy Kernel's separate `in_review` preset. Never infer a move from age, silence
  or track placement.
- Check recent closures against later evidence. Distinguish a new follow-up from unfinished
  scope and a mistaken automatic completion. Only the last qualifies for the undo exception.

**Tracks.** Review [segmentation, order and dependencies](tracks.md) for every
relevant track and check where existing and new tasks belong. Show what can run together,
what each later step actually needs and any external waits. Propose one **T** item per
changed track. Keep lifecycle decisions separately approvable. Record coverage and gaps
even when no changes are needed.
